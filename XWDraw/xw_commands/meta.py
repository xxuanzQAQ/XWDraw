"""图片元数据、推荐提示词、生成配置与最近生成命令。"""

import asyncio

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event, Message
from gsuid_core.segment import MessageSegment

from ..xw_core.api import (
    XwApiError,
    image_path,
    download_image,
    fetch_recent_images,
    fetch_image_metadata,
    fetch_upload_metadata,
    image_bytes_to_base64,
    fetch_generation_config,
    fetch_recommended_prompts,
)
from ..xw_core.service import is_full_access
from ..xw_core.metadata import format_metadata
from ..xw_core.settings import api_settings
from ..xw_core.image_input import read_image_ref, collect_image_refs

sv_meta = SV("小岸绘图信息", pm=6, area="ALL")


def _bounded_int(text: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(text)
    except ValueError:
        value = default
    return min(max(minimum, value), maximum)


def _range_text(value: tuple[float, float] | None) -> str:
    if value is None:
        return "N/A"
    return f"{value[0]:g}-{value[1]:g}"


@sv_meta.on_command(
    "xw推荐提示词",
    block=True,
    to_ai="""查看小岸 SD 推荐提示词

当用户问热门咒语、推荐提示词、不知道画什么时调用。

Args:
    text: 无需参数，留空即可。""",
)
async def recommended_prompts(bot: Bot, ev: Event) -> None:
    try:
        prompts = await fetch_recommended_prompts(api_settings())
    except XwApiError as exc:
        await bot.send(f"❌ 获取推荐提示词失败：{exc}")
        return
    if not prompts:
        await bot.send("暂无推荐提示词")
        return
    selected = [prompt[:500] for prompt in prompts[:10] if prompt.strip()]
    await bot.send("🔥 热门咒语推荐 🔥\n━━━━━━━━━━━━━━\n\n" + "\n\n".join(selected))


@sv_meta.on_command("xw生成配置", block=True)
async def generation_config(bot: Bot, ev: Event) -> None:
    try:
        data = await fetch_generation_config(api_settings())
    except XwApiError as exc:
        await bot.send(f"❌ 获取生成配置失败：{exc}")
        return
    message = (
        "⚙️ 当前生成配置\n"
        "━━━━━━━━━━━━━━\n"
        f"🤖 模型数量: {data.model_count if data.model_count is not None else 'N/A'}\n"
        f"🎯 默认模型: {data.default_model_index if data.default_model_index is not None else 'N/A'}\n"
        f"🪜 默认步数: {data.default_steps if data.default_steps is not None else 'N/A'}"
        f"  范围: {_range_text(data.steps_range)}\n"
        f"📊 默认CFG: {data.default_cfg_scales}  范围: {_range_text(data.cfg_range)}\n"
        f"📐 宽度范围: {_range_text(data.width_range)}\n"
        f"📏 高度范围: {_range_text(data.height_range)}\n"
        f"🎛️ 去噪范围: {_range_text(data.denoising_range)}"
    )
    await bot.send(message)


@sv_meta.on_command("xw最近生成", block=True)
async def recent_images(bot: Bot, ev: Event) -> None:
    limit = _bounded_int(ev.text.strip(), 12, 1, 20)
    settings = api_settings()
    full_access = is_full_access(ev)
    await bot.send("⏳ 正在回忆最近画的图... 请稍等~")
    try:
        paths = await fetch_recent_images(
            settings,
            limit=limit,
            exclude_r18=not full_access,
            exclude_r18g=not full_access,
        )
    except XwApiError as exc:
        await bot.send(f"❌ 想不起来了... ({exc})")
        return
    if not paths:
        await bot.send("还没有最近的画作呢")
        return

    selected = paths[:10]
    downloads = await asyncio.gather(
        *(download_image(settings, image_path(path)) for path in selected),
        return_exceptions=True,
    )
    parts: list[Message] = []
    for path, item in zip(selected, downloads):
        if isinstance(item, bytes):
            parts.extend([MessageSegment.image(item), MessageSegment.text(f"📁 {path}\n")])
    if not parts:
        await bot.send("图片加载失败")
        return
    await bot.send(parts)


@sv_meta.on_command("xw看魔法", block=True)
async def image_metadata(bot: Bot, ev: Event) -> None:
    settings = api_settings()
    refs = collect_image_refs(ev)
    if refs:
        try:
            image = await read_image_ref(refs[0])
        except ValueError as exc:
            await bot.send(f"小岸没能看清这张图... ({exc})")
            return
        await bot.send("小岸正在看魔法...")
        try:
            metadata = await fetch_upload_metadata(settings, image_bytes_to_base64(image))
        except XwApiError as exc:
            if exc.status_code == 404:
                await bot.send("当前服务端不支持上传图片解析；请改用「xw看魔法 日期/文件名」。")
            else:
                await bot.send(f"小岸的放大镜坏了，看不到魔法内容... ({exc})")
            return
        await bot.send(format_metadata(metadata, "✨ 小岸看出了这些魔法 ✨"))
        return

    filepath = ev.text.strip()
    if not filepath:
        await bot.send("❌ 发送 xw看魔法 并带上图片，或使用图片路径")
        return
    folder, _, name = filepath.partition("/")
    if not folder or not name:
        await bot.send("❌ 格式不对哦，要是这样：日期/文件名")
        return
    try:
        metadata = await fetch_image_metadata(settings, f"{folder}/{name}")
    except XwApiError as exc:
        await bot.send(f"❌ 获取图片信息失败：{exc}")
        return
    await bot.send(format_metadata(metadata, f"📄 {name}"))


__all__ = [
    "generation_config",
    "image_metadata",
    "recent_images",
    "recommended_prompts",
    "sv_meta",
]
