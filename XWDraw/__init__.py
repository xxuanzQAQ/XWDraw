# ruff: noqa: E402, F401, I001
"""小岸 SD 绘图插件的 GsCore 入口。

``Plugins(...)`` 必须先执行，之后的有序导入负责注册数据库模型、配置、命令与
全局帮助入口。``xw_database.models`` 需要早于 core 的 ``create_all`` 钩子，
因此这里显式导入，而不是只依赖嵌套扫描。
"""

from gsuid_core.config import plugin_config_store
from gsuid_core.sv import Plugins


def _sanitize_plugin_config() -> None:
    """把旧版的 ``sd`` 前缀配置迁移成裸命令。

    旧版本把 ``sd`` / ``SD`` 写进 plugins_configs，reload 后会继续给每条命令
    拼前缀；这里在插件注册前清空，避免旧配置覆盖默认的裸命令。
    """
    raw = plugin_config_store.get("XWDraw")
    if not raw:
        return

    data: dict[str, object] = {}
    for key, value in raw.items():
        if isinstance(key, str):
            data[key] = value

    changed = False
    prefixes_value = data["force_prefix"] if "force_prefix" in data else None
    prefixes = [item for item in prefixes_value if isinstance(item, str)] if isinstance(prefixes_value, list) else []
    if prefixes:
        data["force_prefix"] = []
        changed = True
    if "allow_empty_prefix" not in data or data["allow_empty_prefix"] is not False:
        data["allow_empty_prefix"] = False
        changed = True
    if "disable_force_prefix" not in data or data["disable_force_prefix"] is not False:
        data["disable_force_prefix"] = False
        changed = True
    if changed:
        plugin_config_store.set("XWDraw", data)
        plugin_config_store.save("XWDraw")


_sanitize_plugin_config()

Plugins(
    name="XWDraw",
    force_prefix=[],
    allow_empty_prefix=False,
    alias=["小岸绘图", "SD绘图", "xwdraw"],
)

from . import xw_paths  # noqa: E402,F401
from . import xw_config  # noqa: E402,F401
from . import xw_database  # noqa: E402,F401
from . import xw_core  # noqa: E402,F401
from . import xw_commands  # noqa: E402,F401
from .xw_commands.help import register_plugin_help  # noqa: E402

register_plugin_help()
