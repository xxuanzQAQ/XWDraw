"""配置单例与类型安全的读取入口。"""

from gsuid_core.utils.plugins_config.gs_config import StringConfig

from ..xw_paths import CONFIG_PATH
from .config_default import CONFIG_DEFAULT

CONFIG = StringConfig("XWDraw", CONFIG_PATH, CONFIG_DEFAULT)


def config_str(key: str, default: str = "") -> str:
    value = CONFIG.get_config(key).data
    return value if isinstance(value, str) else default


def config_int(key: str, default: int = 0) -> int:
    value = CONFIG.get_config(key).data
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return int(value)


def config_float(key: str, default: float = 0.0) -> float:
    value = CONFIG.get_config(key).data
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return float(value)


def config_bool(key: str, default: bool = False) -> bool:
    value = CONFIG.get_config(key).data
    return value if isinstance(value, bool) else default


def config_list(key: str) -> list[str]:
    value = CONFIG.get_config(key).data
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


__all__ = [
    "CONFIG",
    "CONFIG_DEFAULT",
    "config_bool",
    "config_float",
    "config_int",
    "config_list",
    "config_str",
]
