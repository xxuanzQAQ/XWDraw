"""命令注册入口。"""

from . import draw, help, meta, stats, preset, reload, whitelist
from ..xw_core.command_prefix import COMMAND_PREFIX  # noqa: F401  导入即注册 AI 静默守卫

__all__ = ["draw", "help", "meta", "preset", "reload", "stats", "whitelist"]
