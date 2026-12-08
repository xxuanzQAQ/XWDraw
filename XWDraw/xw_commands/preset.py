"""云端预设与用户预设命令。"""

import asyncio

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event, Message
from gsuid_core.segment import MessageSegment
from gsuid_core.ai_core.trigger_bridge import ai_return

from ..xw_core.api import (
    XwApiError,
    download_image,
    add_user_preset,
    delete_user_preset,
    fetch_user_presets,
    fetch_preset_detail,
)
from ..xw_core.settings import api_settings
from ..xw_core.preset_text import chunk_text, fetch_preset_list_text

sv_preset = SV("小岸绘图预设", pm=6, area="ALL")


def _truncate(text: str, limit: int) -> str:
    value = text.strip()
    if len(value) <= limit:
        return value
    return f"{value[:limit]}…"


@sv_preset.on_command(
    "xw查看预设",
    block=True,
    to_ai="""查看小岸 SD 云端预设

当用户问有哪些绘图预设、查看某个预设详情时调用。

Args:
    text: 预设名称；留空列出全部预设。""",
)
async def get_preset_detail(bot: Bot, ev: Event) -> None:
    settings = api_settings()
    name = ev.text.strip()
    if not name:
        for chunk in chunk_text(await fetch_preset_list_text(settings)):
            await bot.send(chunk)
        return

    try:
        detail = await fetch_preset_detail(settings, name)
    except XwApiError as exc:
        await bot.send(f"❌ 获取预设详情失败：{exc}")
        return
    if detail is None:
        await bot.send(f"❌ 找不到名为「{name}」的预设")
        return

    lines = [f"📦 预设：{detail.name}"]
    if detail.prompt:
        lines.append(f"📝 提示词：{_truncate(detail.prompt, 500)}")
    if detail.full_prompt:
        lines.append(f"🧩 完整提示词：{_truncate(detail.full_prompt, 700)}")
    parts: list[Message] = [MessageSegment.text("\n".join(lines))]
    ai_return("\n".join(lines))
    if detail.images:
        downloads = await asyncio.gather(
            *(download_image(settings, path) for path in detail.images[:6]),
            return_exceptions=True,
        )
        for item in downloads:
            if isinstance(item, bytes):
                parts.append(MessageSegment.image(item))
    await bot.send(parts)


@sv_preset.on_command(
    "xw我的预设",
    block=True,
    to_ai="""查看我的小岸 SD 云端预设

当用户问自己保存的绘图预设时调用。

Args:
    text: 无需参数，留空即可。""",
)
async def list_user_presets(bot: Bot, ev: Event) -> None:
    try:
        presets = await fetch_user_presets(api_settings())
    except XwApiError as exc:
        await bot.send(f"❌ 获取云端用户预设失败：{exc}")
        return
    if not presets:
        await bot.send("☁️ 云端还没有你的预设，用「xw添加预设 <名称> <内容>」来添加吧~")
        return

    lines = ["☁️ 你的云端用户预设", "━━━━━━━━━━━━━━"]
    for preset in presets:
        content = preset.content[:60] + ("..." if len(preset.content) > 60 else "")
        line = f"📌 {preset.name}: {content}"
        if preset.added_at:
            line += f"\n   🕒 {preset.added_at}"
        lines.append(line)
    for chunk in chunk_text("\n".join(lines)):
        await bot.send(chunk)


@sv_preset.on_command("xw添加预设", block=True)
async def add_preset(bot: Bot, ev: Event) -> None:
    args = ev.text.strip()
    if not args:
        await bot.send(
            "格式：xw添加预设 <名称> <内容>\n"
            "示例：xw添加预设 我的风格 beautiful anime girl, detailed eyes, soft lighting"
        )
        return

    parts = args.split(None, 1)
    if len(parts) < 2:
        await bot.send("❌ 请同时提供名称和内容哦~\n格式：xw添加预设 <名称> <内容>")
        return

    name, content = parts[0].strip(), parts[1].strip()
    if len(name) > 50:
        await bot.send("❌ 预设名称不能超过 50 个字符")
        return
    if len(content) > 5000:
        await bot.send("❌ 预设内容不能超过 5000 个字符")
        return

    try:
        message = await add_user_preset(api_settings(), name, content)
    except XwApiError as exc:
        await bot.send(f"❌ 添加失败：{exc}")
        return
    await bot.send(f"✅ {message}：{name}")


@sv_preset.on_command("xw删除预设", block=True)
async def remove_preset(bot: Bot, ev: Event) -> None:
    name = ev.text.strip()
    if not name:
        await bot.send("格式：xw删除预设 <名称>\n示例：xw删除预设 我的风格")
        return
    try:
        await delete_user_preset(api_settings(), name)
    except XwApiError as exc:
        await bot.send(f"❌ 删除失败：{exc}")
        return
    await bot.send(f"✅ 已删除预设：{name}")


__all__ = [
    "add_preset",
    "get_preset_detail",
    "list_user_presets",
    "remove_preset",
    "sv_preset",
]
