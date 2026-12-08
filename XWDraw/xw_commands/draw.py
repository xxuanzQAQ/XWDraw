"""xw来点 绘图命令。"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event

from ..xw_core.service import handle_draw
from ..xw_core.image_input import read_image_ref, collect_image_refs

sv_draw = SV("小岸绘图", pm=6, area="ALL")


@sv_draw.on_command(
    "xw来点",
    block=True,
    to_ai="""用小岸 SD 生成图片（用户命令形如「xw来点 <提示词>」）

当用户要求小岸画图、SD 绘图、来点图时调用。

Args:
    text: 提示词与参数，例如 "1girl, solo, smile -横"、"雨夜霓虹街头的少女 -w 1024 -h 1536 -s 40 -c 8"。
          可用 -横/-竖/-方、[宽x高]、### 负面、-w/-h/-s/-c 等；当前消息带图时可作参考图。""",
)
async def xiaoweidraw(bot: Bot, ev: Event) -> None:
    refs = collect_image_refs(ev)
    reference: bytes | None = None
    if refs:
        try:
            reference = await read_image_ref(refs[0])
        except ValueError as exc:
            await bot.send(f"这张图小岸看不懂... ({exc})")
            return
    await handle_draw(bot, ev, ev.text, reference)


__all__ = ["sv_draw", "xiaoweidraw"]
