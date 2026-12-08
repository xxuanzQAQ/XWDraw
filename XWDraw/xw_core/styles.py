"""预设风格补全：提示词没写「风格0xx」时随机补一个。"""

from __future__ import annotations

import re
import time
import random
from dataclasses import replace

from gsuid_core.logger import logger

from .api import XwApiError, ApiSettings, fetch_presets

STYLE_NAME_PATTERN = re.compile(r"^风格\d{3}$")
_PROMPT_STYLE_PATTERN = re.compile(r"风格\d{3}")
_PLACEHOLDER_STYLES = frozenset({"风格000"})
_CACHE_TTL_SECONDS = 300.0
# 预设列表只是锦上添花，别让它按绘图超时（默认 180s）把用户卡在状态消息之前。
_PRESET_TIMEOUT_SECONDS = 15.0

_cache: tuple[float, tuple[str, ...]] | None = None


def prompt_uses_style(prompt: str) -> bool:
    """提示词里已经写了「风格0xx」就不再补，避免叠加两个风格。"""
    return _PROMPT_STYLE_PATTERN.search(prompt) is not None


def style_candidates(names: tuple[str, ...]) -> tuple[str, ...]:
    """只从真正的编号风格预设里抽；风格000 是占位条目，不能发给服务端。"""
    return tuple(name for name in names if STYLE_NAME_PATTERN.fullmatch(name) and name not in _PLACEHOLDER_STYLES)


async def _load_style_names(settings: ApiSettings) -> tuple[str, ...]:
    global _cache
    now = time.monotonic()
    if _cache is not None and now - _cache[0] < _CACHE_TTL_SECONDS:
        return _cache[1]
    try:
        presets = await fetch_presets(replace(settings, timeout=min(settings.timeout, _PRESET_TIMEOUT_SECONDS)))
    except XwApiError as exc:
        # 取不到预设时宁可不加风格，也不能让整次绘图失败。
        logger.warning(f"[XWDraw] 获取预设风格失败，本次不追加随机风格：{exc}")
        _cache = (now, ())
        return ()
    _cache = (now, style_candidates(presets.styles))
    return _cache[1]


async def apply_random_style(settings: ApiSettings, prompt: str) -> tuple[str, str]:
    """返回 ``(新提示词, 本次补上的风格)``；没补时风格为空串。"""
    if not prompt or prompt_uses_style(prompt):
        return prompt, ""
    names = await _load_style_names(settings)
    if not names:
        return prompt, ""
    style = random.choice(names)
    return f"{prompt}, {style}", style


__all__ = [
    "STYLE_NAME_PATTERN",
    "apply_random_style",
    "prompt_uses_style",
    "style_candidates",
]
