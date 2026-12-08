"""命令前缀与旧配置迁移的定向单测。"""

import pytest

import XWDraw  # noqa: F401  触发插件注册
from gsuid_core.sv import SL
from gsuid_core.models import Event


def test_no_force_prefix() -> None:
    plugin = SL.plugins["XWDraw"]
    assert plugin.force_prefix == []
    assert plugin.allow_empty_prefix is False
    assert plugin.disable_force_prefix is False


def test_only_prefixed_commands_are_registered() -> None:
    svs = [sv for sv in SL.lst.values() if getattr(sv, "self_plugin_name", "") == "XWDraw"]
    assert svs
    keys = [key for sv in svs for key in sv.TL.get("command", {})]
    assert keys
    assert "xw来点" in keys
    assert "xw查看预设" in keys
    assert all(key.startswith("xw") for key in keys)
    assert not any(key.startswith(("sd", "SD")) for key in keys)


@pytest.mark.asyncio
async def test_lai_dian_keeps_prompt_text() -> None:
    trigger = SL.lst["小岸绘图"].TL["command"]["xw来点"]
    ev = Event(
        bot_id="onebot",
        user_type="group",
        group_id="group_1",
        user_id="100000001",
        raw_text="xw来点大肥鱼",
    )
    assert trigger.check_command(ev)
    assert (await trigger.get_command(ev)).text == "大肥鱼"


def test_legacy_prefix_config_is_migrated(monkeypatch: pytest.MonkeyPatch) -> None:
    saved: dict[str, object] = {}
    legacy = {
        "force_prefix": ["sd", "SD"],
        "allow_empty_prefix": True,
        "disable_force_prefix": False,
    }
    monkeypatch.setattr(XWDraw.plugin_config_store, "get", lambda name: dict(legacy))
    monkeypatch.setattr(XWDraw.plugin_config_store, "set", lambda name, data: saved.update(data))
    monkeypatch.setattr(XWDraw.plugin_config_store, "save", lambda name: None)

    XWDraw._sanitize_plugin_config()

    assert saved["force_prefix"] == []
    assert saved["allow_empty_prefix"] is False
    assert saved["disable_force_prefix"] is False
