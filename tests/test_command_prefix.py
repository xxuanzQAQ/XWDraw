"""``xw`` 命令前缀的定向单测。"""

import pytest

from XWDraw.xw_core import command_prefix
from gsuid_core.models import Event


def _event(raw_text: str, user_type: str = "group") -> Event:
    return Event(
        bot_id="onebot",
        bot_self_id="10000",
        user_type=user_type,
        user_pm=0,
        group_id="group_1" if user_type == "group" else None,
        user_id="100000001",
        raw_text=raw_text,
        sender={"nickname": "测试用户A"},
    )


def test_strip_command_prefix() -> None:
    assert command_prefix.strip_command_prefix("xw来点 1girl") == "来点 1girl"
    assert command_prefix.strip_command_prefix("XW来点") is None
    assert command_prefix.strip_command_prefix(" xw 查看预设") == "查看预设"
    assert command_prefix.strip_command_prefix("来点 1girl") is None
    assert command_prefix.strip_command_prefix("x") is None


@pytest.mark.asyncio
async def test_prefixed_command_detection() -> None:
    assert await command_prefix.is_prefixed_command(_event("xw来点 1girl")) is True
    assert await command_prefix.is_prefixed_command(_event("xw查看预设")) is True
    assert await command_prefix.is_prefixed_command(_event("xw今天天气")) is False
    assert await command_prefix.is_prefixed_command(_event("xw")) is False
    assert await command_prefix.is_prefixed_command(_event("来点 1girl")) is False


@pytest.mark.asyncio
async def test_wake_word_no_longer_needed_or_supported() -> None:
    # 群聊就算设过唤醒词，也只认 xw 前缀；旧写法不再命中
    assert await command_prefix.is_prefixed_command(_event("xw绘图统计")) is True
    assert await command_prefix.is_prefixed_command(_event("小岸来点 1girl")) is False
    assert await command_prefix.is_prefixed_command(_event("小岸xw来点 1girl")) is False


@pytest.mark.asyncio
async def test_direct_chat_needs_prefix_too() -> None:
    assert await command_prefix.is_prefixed_command(_event("xw来点 1girl", "direct")) is True
    assert await command_prefix.is_prefixed_command(_event("来点 1girl", "direct")) is False
