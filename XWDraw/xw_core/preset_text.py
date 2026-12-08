"""预设列表文本与长消息切分。"""

from __future__ import annotations

from .api import XwApiError, ApiSettings, PresetLists, fetch_presets

CHUNK_SIZE = 1200


def chunk_text(text: str, size: int = CHUNK_SIZE) -> list[str]:
    if not text:
        return []
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    current = ""
    for raw_line in text.splitlines():
        line = raw_line
        while len(line) > size:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(line[:size])
            line = line[size:]
        if current and len(current) + len(line) + 1 > size:
            chunks.append(current)
            current = line
        elif current:
            current = f"{current}\n{line}"
        else:
            current = line
    if current:
        chunks.append(current)
    return chunks


def format_preset_list(presets: PresetLists) -> str:
    lines = ["📦 小岸的百宝箱 (可用预设) 📦", "━━━━━━━━━━━━━━"]
    sections = (
        ("🎨 风格", presets.styles),
        ("👤 角色", presets.characters),
        ("👗 服装", presets.costumes),
        ("💾 用户", presets.users),
    )
    for label, names in sections:
        if not names:
            continue
        lines.append(f"【{label}】")
        for index in range(0, len(names), 50):
            chunk = ", ".join(name for name in names[index : index + 50] if name)
            if chunk:
                lines.append(chunk)
    if len(lines) == 2:
        lines.append("服务端暂无可用预设。")
    return "\n".join(lines)


def format_preset_summary(presets: PresetLists) -> str:
    total = len(presets.styles) + len(presets.characters) + len(presets.costumes) + len(presets.users)
    if total == 0:
        return "📦 服务端暂无可用预设。"
    return (
        "📦 当前可用预设：\n"
        f"🎨 风格 {len(presets.styles)} 个｜👤 角色 {len(presets.characters)} 个"
        f"｜👗 服装 {len(presets.costumes)} 个｜💾 用户 {len(presets.users)} 个\n"
        "发送「xw查看预设」查看完整列表，或「xw查看预设 <名称>」查看详情。"
    )


async def fetch_preset_list_text(settings: ApiSettings) -> str:
    try:
        presets = await fetch_presets(settings)
    except XwApiError as exc:
        return f"❌ 找不到预设列表了... ({str(exc)[:50]})"
    return format_preset_list(presets)


async def fetch_preset_summary_text(settings: ApiSettings) -> str:
    try:
        presets = await fetch_presets(settings)
    except XwApiError as exc:
        return f"❌ 找不到预设列表了... ({str(exc)[:50]})"
    return format_preset_summary(presets)


__all__ = [
    "chunk_text",
    "fetch_preset_list_text",
    "fetch_preset_summary_text",
    "format_preset_list",
    "format_preset_summary",
]
