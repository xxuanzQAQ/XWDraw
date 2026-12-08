"""绘图统计与排行命令。"""

from datetime import datetime

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.ai_core.trigger_bridge import ai_return

from ..xw_core.cards import render_stats_card, render_ranking_card
from ..xw_database.models import XWDrawStat

sv_stats = SV("小岸绘图统计", pm=6, area="ALL")


def _start_of_today() -> datetime:
    now = datetime.now()
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


@sv_stats.on_command(
    "xw绘图统计",
    block=True,
    to_ai="""查看小岸 SD 绘图统计

当用户问画了多少张、今日绘图、个人绘图统计时调用。

Args:
    text: 无需参数，留空即可。""",
)
async def xw_stats_command(bot: Bot, ev: Event) -> None:
    total = await XWDrawStat.count_success()
    today = await XWDrawStat.count_success(since=_start_of_today())
    current_bot = await XWDrawStat.count_success(bot_id=ev.bot_id)
    mine = await XWDrawStat.count_success(user_id=ev.user_id)
    rows = [
        ("全局生成", "全部机器人累计", total),
        ("今日生成", "今天完成的张数", today),
        ("当前机器人", "本平台账号完成", current_bot),
        ("你的生成", "当前用户累计", mine),
    ]
    ai_return("\n".join(f"{label}：{value}" for label, _, value in rows))
    await bot.send(await render_stats_card(rows, "发送 xw绘图排行 查看 Top 10"))


@sv_stats.on_command(
    "xw绘图排行",
    block=True,
    to_ai="""查看小岸 SD 绘图排行

当用户问绘图 Top 10、谁画得多时调用。

Args:
    text: 无需参数，留空即可。""",
)
async def ranking_command(bot: Bot, ev: Event) -> None:
    rows = await XWDrawStat.top_users(limit=10)
    rank = await XWDrawStat.user_rank(user_id=ev.user_id)
    await bot.send(await render_ranking_card(rows, rank))


__all__ = ["ranking_command", "xw_stats_command", "sv_stats"]
