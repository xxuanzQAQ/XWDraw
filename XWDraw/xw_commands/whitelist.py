"""白名单查看与管理员维护命令。"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event

from ..xw_config.xw_config import CONFIG, config_list

sv_whitelist = SV("小岸绘图白名单", pm=0, area="ALL")


def _add_item(key: str, value: str) -> bool:
    current = config_list(key)
    if value in current:
        return False
    CONFIG.set_config(key, [*current, value])
    return True


def _format_ids(values: list[str], limit: int = 20) -> list[str]:
    lines = ["、".join(values[:limit])]
    if len(values) > limit:
        lines.append(f"还有 {len(values) - limit} 个未显示")
    return lines


@sv_whitelist.on_command(("xw白名单", "xw白名单列表"), block=True)
async def whitelist_status(bot: Bot, ev: Event) -> None:
    bots = config_list("whitelist_bots")
    groups = config_list("whitelist_groups")
    lines = [
        "小岸绘图白名单",
        f"Bot白名单：{len(bots)} 个",
        f"群白名单：{len(groups)} 个",
    ]
    if bots:
        lines.append("Bot：")
        lines.extend(_format_ids(bots))
    if groups:
        lines.append("群：")
        lines.extend(_format_ids(groups))
    lines.append("用法：xw添加群白名单 [群号] 或 xw添加Bot白名单 [Bot ID]")
    lines.append("不填参数时使用当前群或当前 Bot。")
    await bot.send("\n".join(lines))


@sv_whitelist.on_command(("xw添加群白名单", "xw添加白名单"), block=True)
async def add_group_whitelist(bot: Bot, ev: Event) -> None:
    target = ev.text.strip() or (ev.group_id.strip() if ev.group_id else "")
    if not target:
        await bot.send("请提供群号，或在群聊中发送：xw添加群白名单")
        return
    if _add_item("whitelist_groups", target):
        await bot.send(f"已将群 {target} 加入小岸绘图白名单，当前实例已生效。")
    else:
        await bot.send(f"群 {target} 已在小岸绘图白名单中。")


@sv_whitelist.on_command(("xw添加Bot白名单", "xw添加机器人白名单"), block=True)
async def add_bot_whitelist(bot: Bot, ev: Event) -> None:
    target = ev.text.strip() or ev.bot_self_id.strip()
    if not target:
        await bot.send("请提供 Bot ID，或直接发送：xw添加Bot白名单")
        return
    if _add_item("whitelist_bots", target):
        await bot.send(f"已将 Bot {target} 加入小岸绘图白名单，当前实例已生效。")
    else:
        await bot.send(f"Bot {target} 已在小岸绘图白名单中。")


__all__ = [
    "add_bot_whitelist",
    "add_group_whitelist",
    "sv_whitelist",
    "whitelist_status",
]
