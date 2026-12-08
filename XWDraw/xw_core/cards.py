"""绘图统计与排行卡片（PIL 直绘）。"""

from __future__ import annotations

from typing import Sequence

from PIL import Image, ImageDraw, ImageFont

from gsuid_core.utils.fonts.fonts import core_font
from gsuid_core.utils.image.convert import convert_img

CARD_WIDTH = 640
BACKGROUND = (233, 237, 242)
PANEL = (248, 250, 252)
BORDER = (216, 222, 232)
TEXT = (20, 24, 33)
MUTED = (95, 107, 124)
ACCENT = (16, 42, 44)
BOX = (255, 255, 255)
BADGE = (237, 241, 245)


def _font(size: int) -> ImageFont.FreeTypeFont:
    return core_font(size)


def _fit(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: float) -> str:
    value = text.strip()
    if not value or draw.textlength(value, font=font) <= max_width:
        return value
    suffix = "…"
    while value and draw.textlength(value + suffix, font=font) > max_width:
        value = value[:-1]
    return f"{value}{suffix}" if value else suffix


def _base(height: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (CARD_WIDTH, height), BACKGROUND)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (16, 16, CARD_WIDTH - 16, height - 16),
        radius=16,
        fill=PANEL,
        outline=BORDER,
        width=2,
    )
    return image, draw


def _title(draw: ImageDraw.ImageDraw, kicker: str, title: str, note: str) -> None:
    draw.text((44, 40), kicker, font=_font(15), fill=MUTED)
    draw.text((44, 64), title, font=_font(34), fill=TEXT)
    draw.text((CARD_WIDTH - 44, 80), note, font=_font(16), fill=MUTED, anchor="rt")
    draw.line((44, 126, CARD_WIDTH - 44, 126), fill=BORDER, width=2)


async def render_stats_card(rows: Sequence[tuple[str, str, int]], footer: str) -> bytes:
    height = 210 + len(rows) * 92 + 54
    image, draw = _base(height)
    _title(draw, "DRAWING STATS", "绘图统计", "按已完成生成计数")

    y = 158
    for label, note, value in rows:
        draw.rounded_rectangle((44, y, CARD_WIDTH - 44, y + 78), radius=10, fill=BOX, outline=BORDER, width=1)
        draw.text((64, y + 14), label, font=_font(22), fill=TEXT)
        draw.text((64, y + 45), note, font=_font(15), fill=MUTED)
        draw.text((CARD_WIDTH - 64, y + 18), str(value), font=_font(38), fill=ACCENT, anchor="rt")
        y += 92

    draw.line((44, height - 72, CARD_WIDTH - 44, height - 72), fill=BORDER, width=2)
    draw.text((44, height - 56), footer, font=_font(16), fill=MUTED)
    return await convert_img(image)


async def render_ranking_card(rows: Sequence[tuple[str, str, int]], my_rank: int) -> bytes:
    height = 200 + max(1, len(rows)) * 58 + 64
    image, draw = _base(height)
    _title(draw, "TOP 10", "绘图排行", "按生成次数降序")

    if not rows:
        draw.text(
            (CARD_WIDTH // 2, 260),
            "还没有人画过图，快来抢第一！",
            font=_font(22),
            fill=MUTED,
            anchor="mt",
        )
    y = 152
    for index, (user_id, nickname, count) in enumerate(rows, start=1):
        draw.rounded_rectangle((44, y, CARD_WIDTH - 44, y + 46), radius=9, fill=BOX, outline=BORDER, width=1)
        if index == 1:
            badge_fill, badge_text = ACCENT, (255, 255, 255)
        elif index <= 3:
            badge_fill, badge_text = (220, 230, 229), ACCENT
        else:
            badge_fill, badge_text = BADGE, (67, 80, 100)
        draw.rounded_rectangle((58, y + 8, 88, y + 38), radius=7, fill=badge_fill)
        draw.text((73, y + 23), str(index), font=_font(16), fill=badge_text, anchor="mm")

        name = _fit(draw, nickname or user_id, _font(20), 280)
        draw.text((102, y + 6), name, font=_font(20), fill=TEXT)
        draw.text((102, y + 30), f"ID {user_id}", font=_font(13), fill=MUTED)
        draw.text((CARD_WIDTH - 62, y + 12), f"{count} 次", font=_font(20), fill=ACCENT, anchor="rt")
        y += 58

    draw.line((44, height - 72, CARD_WIDTH - 44, height - 72), fill=BORDER, width=2)
    rank_text = f"你的当前排名：{my_rank}" if my_rank > 0 else "你的当前排名：未上榜"
    draw.text((44, height - 56), rank_text, font=_font(16), fill=ACCENT)
    return await convert_img(image)


__all__ = ["render_ranking_card", "render_stats_card"]
