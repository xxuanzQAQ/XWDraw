"""固定 ``xw`` 命令前缀。

所有命令统一写成 ``xw<命令>``，群聊、私聊一致，例如 ``xw来点 1girl``、
``xw查看预设``。模块负责前缀剥离，并让 AI 对已由插件处理的命令保持静默。
"""

from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING, Optional

from gsuid_core.sv import SL
from gsuid_core.models import Event

if TYPE_CHECKING:
    from gsuid_core.sv import SV
    from gsuid_core.trigger import Trigger

PLUGIN_NAME = "XWDraw"
COMMAND_PREFIX = "xw"

_GAP = " \t\u3000\u00a0"


def strip_command_prefix(raw_text: str) -> Optional[str]:
    """去掉开头的 ``xw``，返回其后的正文；不是前缀时返回 None。"""
    text = raw_text.lstrip(_GAP)
    if not text.startswith(COMMAND_PREFIX):
        return None
    return text[len(COMMAND_PREFIX) :].lstrip(_GAP)


def _plugin_commands() -> list[tuple["SV", "Trigger"]]:
    pairs: list[tuple["SV", "Trigger"]] = []
    for sv in SL.lst.values():
        if sv.self_plugin_name != PLUGIN_NAME:
            continue
        for trigger in sv.TL.get("command", {}).values():
            pairs.append((sv, trigger))
    pairs.sort(key=lambda item: len(item[1].keyword), reverse=True)
    return pairs


def _match_command(ev: Event) -> bool:
    """按普通命令路径的鉴权与匹配规则，判断这条消息命中的是不是本插件命令。"""
    from gsuid_core.handler import _sv_authorized

    probe = deepcopy(ev)
    probe.text = ""
    probe.command = ""
    for sv, trigger in _plugin_commands():
        if not _sv_authorized(sv, ev, ev.user_pm):
            continue
        if trigger.check_command(probe):
            return True
    return False


async def is_prefixed_command(ev: Event) -> bool:
    """这条消息是否是 ``xw`` 开头的插件命令（供 AI 侧静默判断）。"""
    if strip_command_prefix(ev.raw_text) is None:
        return False
    return _match_command(ev)


def register_ai_guard() -> None:
    """``xw`` 前缀命令已经由插件处理，AI 本轮别再回一遍。"""
    from gsuid_core.ai_core.configs.ai_config import ai_config

    if not ai_config.get_config("enable").data:
        return

    from gsuid_core.ai_core.hooks import (
        AgentHookPoint,
        AgentHookResult,
        AgentHookContext,
        on_agent_hook,
        drop_hooks_for_kit,
    )

    drop_hooks_for_kit(PLUGIN_NAME)

    @on_agent_hook(AgentHookPoint.BEFORE_AI_CHAT, priority=410, kit_id=PLUGIN_NAME)
    async def _abort_for_prefixed_command(ctx: AgentHookContext) -> Optional[AgentHookResult]:
        if ctx.create_by != "Chat" or ctx.ev is None:
            return None
        if not await is_prefixed_command(ctx.ev):
            return None
        return ctx.abort("绘图命令由插件处理")


register_ai_guard()


__all__ = [
    "COMMAND_PREFIX",
    "is_prefixed_command",
    "register_ai_guard",
    "strip_command_prefix",
]
