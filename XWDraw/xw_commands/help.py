"""绘图帮助命令与全局帮助入口。"""

from PIL import Image

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.help.utils import register_help, clean_plugin_help
from gsuid_core.status.plugin_status import register_status

from ..version import XWDraw_version
from ..xw_paths import PLUGIN_DIR
from ..xw_core.settings import api_settings
from ..xw_database.models import XWDrawStat
from ..xw_core.preset_text import fetch_preset_summary_text

sv_help = SV("小岸绘图帮助", pm=6, area="ALL")

HELP_TEXT = f"""🎨 小岸绘图 v{XWDraw_version} 使用说明

所有命令都要加 xw 前缀，群聊和私聊一样：
  xw来点 <提示词>

🔹 基础绘图：
  xw来点 <提示词>
  示例：xw来点 1girl, solo, smile -横
  先发送/引用一张图再发「xw来点 <提示词>」，小岸会按参考图重绘。

🔹 尺寸快捷参数：
  -横 / 横图 / [横]      768×512
  -竖 / 竖图 / [竖]      512×768
  -方 / 方图 / [方]      640×640
  [宽x高]                自定义尺寸，例如 [1024x1536]
  不写尺寸时自动跟随预设尺寸（如「刨手手」800×800）或服务端默认。

🔹 高级参数（写在提示词后面）：
  ### 内容        ### 之后的内容作为负面提示词
  -n 内容         追加额外负面提示词
  -w <数字>       宽度
  -h <数字>       高度
  -s <数字>       步数
  -c <数字>       CFG Scale
  -m <数字>       模型索引，等同于 模型<数字>
  -d <数字>       参考图去噪强度（0.0-1.0，默认0.7）
  -e <数字>       参考图迭代次数
  -S <数字>       固定随机种子（-sd / -seed 同义）
  -r18 / -r18g    启用 R18 / R18G（仅白名单）

🔹 预设：
  xw查看预设             列出云端预设
  xw查看预设 <名称>      查看某个预设的提示词和预览图
  xw我的预设             查看自己的云端用户预设
  xw添加预设 <名称> <内容>
  xw删除预设 <名称>

  提示词没写「风格0xx」时会随机补一个编号风格（控制台「随机补全风格」可关）。

🔹 其他：
  xw推荐提示词           服务器推荐的热门提示词
  xw生成配置             查看服务器模型、步数、尺寸范围
  xw最近生成 [n]         查看最近生成的图（默认12，最多20）
  xw看魔法               带图片或「日期/文件名」，读取生成参数
  xw绘图统计             查看全局/今日/个人绘图次数
  xw绘图排行             查看绘图次数 Top 10
  xw绘图帮助             本帮助

🔹 管理员（仅主人）：
  xw白名单                    查看当前 Bot/群白名单
  xw添加群白名单 [群号]       添加群白名单，不填使用当前群
  xw添加Bot白名单 [BotID]     添加 Bot 白名单，不填使用当前 Bot
  xw重载                      热重载本插件（等同 core重载插件XWDraw）"""


def _plugin_icon() -> Image.Image:
    path = PLUGIN_DIR / "ICON.png"
    if path.is_file():
        return Image.open(path)
    return Image.new("RGBA", (64, 64), (16, 42, 44, 255))


@sv_help.on_command("xw绘图帮助", block=True)
async def help_command(bot: Bot, ev: Event) -> None:
    await bot.send(HELP_TEXT)
    await bot.send(await fetch_preset_summary_text(api_settings()))


async def _draw_total() -> int:
    return await XWDrawStat.count_success()


def register_plugin_help() -> None:
    icon = _plugin_icon()
    clean_plugin_help("XWDraw")
    register_help("XWDraw", "xw绘图帮助", icon)
    register_status(icon, "XWDraw", {"绘图总数": _draw_total})


__all__ = ["HELP_TEXT", "help_command", "register_plugin_help", "sv_help"]
