"""绘图主流程：参数解析 → 冷却 → 生成 → 安全校验 → 发送与统计。"""

from __future__ import annotations

import time
import asyncio
from dataclasses import replace

from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.segment import MessageSegment

from .api import (
    XwApiError,
    ImageMetadata,
    image_path,
    download_image,
    generate_image,
    fetch_image_metadata,
)
from .prompt import DrawParams, DrawDefaults, parse_prompt
from .styles import apply_random_style
from .settings import api_settings
from .image_input import apply_reference_size
from ..xw_database.models import XWDrawStat, XWDrawCooldown
from ..xw_config.xw_config import config_int, config_bool, config_list, config_float

USAGE_TEXT = "要告诉小岸想画什么才行哦~\n比如：xw来点 1girl, solo -横\n（也可以直接带张参考图✨）"

_SEMAPHORE: asyncio.Semaphore | None = None
_SEMAPHORE_SIZE = 0


def _semaphore() -> asyncio.Semaphore:
    global _SEMAPHORE, _SEMAPHORE_SIZE
    size = max(1, config_int("max_concurrent", 2))
    if _SEMAPHORE is None or _SEMAPHORE_SIZE != size:
        _SEMAPHORE = asyncio.Semaphore(size)
        _SEMAPHORE_SIZE = size
    return _SEMAPHORE


def is_full_access(ev: Event) -> bool:
    bot_ids = set(config_list("whitelist_bots"))
    group_ids = set(config_list("whitelist_groups"))
    candidates = {ev.bot_self_id.strip(), ev.bot_id.strip()}
    if candidates & bot_ids:
        return True
    group_id = ev.group_id.strip() if ev.group_id else ""
    return bool(group_id) and group_id in group_ids


def _nickname(ev: Event) -> str:
    for key in ("nickname", "card"):
        value = ev.sender[key] if key in ev.sender else None
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ev.user_id


def _defaults() -> DrawDefaults:
    return DrawDefaults(
        steps=max(1, config_int("default_steps", 30)),
        cfg=config_float("default_cfg_scale", 4.0),
    )


def _status_text(params: DrawParams, style: str = "") -> str:
    size = f"{params.width}x{params.height}" if params.width and params.height else "默认（跟随预设/服务端）"
    lines = ["🎨 小岸正在绘图...", f"📐 尺寸: {size}"]
    if style:
        lines.append(f"🎲 随机风格: {style}")
    if params.seed != -1:
        lines.append(f"🌱 种子: {params.seed}")
    if params.is_r18:
        lines.append("🔞 R18: 开启")
    return "\n".join(lines)


def _caption(params: DrawParams, elapsed: float, style: str = "") -> str:
    size = f"{params.width}x{params.height}" if params.width and params.height else "默认"
    caption = f"🖼 {size}｜⏱ {elapsed:.1f}s"
    if params.seed != -1:
        caption = f"🖼 {size}｜🌱 {params.seed}｜⏱ {elapsed:.1f}s"
    if style:
        caption = f"{caption}｜🎲 {style}"
    return caption


async def _record_stat(
    ev: Event,
    params: DrawParams,
    *,
    success: bool,
    error: str,
    duration_ms: int,
) -> None:
    if not config_bool("stats_enabled", True):
        return
    await XWDrawStat.add_stat(
        bot_id=ev.bot_id,
        user_id=ev.user_id,
        group_id=ev.group_id,
        nickname=_nickname(ev),
        model_index=params.model or 0,
        width=params.width or 0,
        height=params.height or 0,
        steps=params.steps,
        seed=params.seed,
        is_r18=params.is_r18,
        success=success,
        error=error,
        duration_ms=duration_ms,
    )


async def handle_draw(bot: Bot, ev: Event, raw_prompt: str, reference: bytes | None) -> None:
    settings = api_settings()
    defaults = _defaults()
    prompt, params = parse_prompt(raw_prompt, defaults)
    has_prompt = bool(prompt)

    if not prompt and reference is None:
        await bot.send(USAGE_TEXT)
        return
    if not prompt:
        prompt = "best quality, masterpiece"

    cooldown = max(0, config_int("cd", 15))
    remaining = await XWDrawCooldown.claim(bot_id=ev.bot_id, user_id=ev.user_id, cooldown=cooldown)
    if remaining > 0:
        await bot.send(f"⏳ 歇一歇吧！画笔还在冷却中，请等待 {remaining} 秒...")
        return

    full_access = is_full_access(ev)
    r18_requested = params.is_r18
    if not full_access:
        params = replace(params, is_r18=False, is_r18g=False)
    if reference is not None:
        params = apply_reference_size(params, reference)

    style = ""
    if has_prompt and config_bool("random_style", True):
        prompt, style = await apply_random_style(settings, prompt)

    status = _status_text(params, style)
    if r18_requested and not params.is_r18:
        status += "\n⚠️ -r18 已被忽略：当前环境不在白名单"
    await bot.send(status)
    started = time.monotonic()
    try:
        async with _semaphore():
            result = await generate_image(settings, params, prompt, reference)
        if result.width is not None and result.height is not None:
            params = replace(params, width=result.width, height=result.height)
        security: ImageMetadata | None = None
        if not full_access:
            try:
                security = await fetch_image_metadata(settings, result.filename)
            except XwApiError as exc:
                if exc.status_code != 404:
                    raise
        if security is not None and params.width is None and security.width is not None:
            params = replace(params, width=security.width)
        if security is not None and params.height is None and security.height is not None:
            params = replace(params, height=security.height)
        threshold = config_float("nsfw_threshold", 0.4)
        if security is not None and security.nsfw_score is not None and security.nsfw_score > threshold:
            await bot.send(f"🙈 呀！这个不可以看！(敏感内容拦截 NSFW: {security.nsfw_score:.2f})")
            await _record_stat(
                ev,
                params,
                success=False,
                error="NSFW 拦截",
                duration_ms=int((time.monotonic() - started) * 1000),
            )
            return
        image = await download_image(settings, image_path(result.filename))
    except XwApiError as exc:
        await XWDrawCooldown.clear(bot_id=ev.bot_id, user_id=ev.user_id)
        await bot.send(f"🖍️ 呜呜，画笔断了... ({exc})")
        await _record_stat(
            ev,
            params,
            success=False,
            error=str(exc),
            duration_ms=int((time.monotonic() - started) * 1000),
        )
        return

    elapsed = time.monotonic() - started
    await bot.send([MessageSegment.image(image), MessageSegment.text(f"\n{_caption(params, elapsed, style)}")])
    await _record_stat(
        ev,
        params,
        success=True,
        error="",
        duration_ms=int(elapsed * 1000),
    )


__all__ = ["USAGE_TEXT", "handle_draw", "is_full_access"]
