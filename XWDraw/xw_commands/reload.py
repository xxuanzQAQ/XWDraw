"""插件热重载命令。"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event

PLUGIN_NAME = "XWDraw"

sv_reload = SV("小岸绘图重载", pm=0, area="ALL")


@sv_reload.on_command(("xw重载", "xw重载绘图", "xw重载本插件"), block=True)
async def reload_plugin_command(bot: Bot, ev: Event) -> None:
    """主人热重载本插件，等同 ``core重载插件XWDraw``。"""
    # reload_plugin 会清理并重新 import 本插件；必须在回执真正发出之后同步执行。
    # 不能丢进 to_thread：路由归位与 on_core_start 重跑都要求事件循环主线程。
    from gsuid_core.utils.plugins_update.reload_plugin import reload_plugin

    await bot.send("🔁 正在重载小岸绘图插件...")
    await bot.wait_sent()
    result = reload_plugin(PLUGIN_NAME)
    await bot.send(result)


__all__ = ["PLUGIN_NAME", "reload_plugin_command", "sv_reload"]
