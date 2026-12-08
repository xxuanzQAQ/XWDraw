"""自热重载命令的接线单测。"""

import asyncio

import pytest

import gsuid_core.utils.plugins_update.reload_plugin as reload_impl
from gsuid_core.models import Event
from XWDraw.xw_commands import reload as reload_module


class FakeBot:
    def __init__(self) -> None:
        self.messages: list[object] = []
        self.waited = False

    async def send(self, message: object) -> None:
        self.messages.append(message)

    async def wait_sent(self) -> bool:
        self.waited = True
        return True


def test_reload_command_calls_reload_plugin(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def fake_reload(name: str) -> str:
        calls.append(name)
        return f"✨ 已重载插件 {name}!"

    monkeypatch.setattr(reload_impl, "reload_plugin", fake_reload)
    bot = FakeBot()
    event = Event(text="", raw_text="xw重载")
    asyncio.run(reload_module.reload_plugin_command(bot, event))

    assert calls == ["XWDraw"]
    assert bot.waited is True
    assert bot.messages == ["🔁 正在重载小岸绘图插件...", "✨ 已重载插件 XWDraw!"]
