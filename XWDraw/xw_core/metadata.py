"""图片元数据的用户可读格式。"""

from __future__ import annotations

from .api import ImageMetadata


def _number_text(value: float | int | None, fallback: str = "N/A") -> str:
    return f"{value:g}" if value is not None else fallback


def _size_text(metadata: ImageMetadata) -> str:
    width = metadata.width if metadata.width is not None else "?"
    height = metadata.height if metadata.height is not None else "?"
    return f"{width}x{height}"


def format_metadata(metadata: ImageMetadata, title: str) -> str:
    lines = [title, "━━━━━━━━━━━━━━"]
    if metadata.nsfw_score is not None:
        flag = "  (R18)" if metadata.is_r18 else ""
        lines.append(f"🔞 NSFW: {metadata.nsfw_score:.2f}{flag}")
    lines.append(f"📐 尺寸: {_size_text(metadata)}")
    lines.append(
        f"🤖 模型: {_number_text(metadata.model_index)}"
        f"  步数: {_number_text(metadata.steps)}"
        f"  CFG: {_number_text(metadata.cfg_scale)}"
    )
    if metadata.original_input:
        lines.append(f"✏️ 原始输入: {metadata.original_input[:100]}")
    if metadata.characters:
        lines.append(f"👤 角色: {', '.join(metadata.characters)}")
    if metadata.styles:
        lines.append(f"🎨 风格: {', '.join(metadata.styles)}")
    if metadata.costumes:
        lines.append(f"👗 服装: {', '.join(metadata.costumes)}")
    lines.append(f"📝 咒语: {metadata.prompt[:200] if metadata.prompt else 'N/A'}")
    return "\n".join(lines)


__all__ = ["format_metadata"]
