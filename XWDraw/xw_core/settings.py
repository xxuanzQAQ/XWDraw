"""根据插件配置构造接口客户端参数。"""

from .api import ApiSettings
from ..xw_config.xw_config import config_int, config_str

DEFAULT_HOST = "https://sd.loping151.com"
MIN_TIMEOUT = 10


def api_settings() -> ApiSettings:
    host = config_str("host", DEFAULT_HOST).strip() or DEFAULT_HOST
    timeout = max(MIN_TIMEOUT, config_int("request_timeout", 180))
    return ApiSettings(
        host=host,
        token=config_str("token").strip(),
        proxy=config_str("proxy").strip(),
        timeout=float(timeout),
    )


__all__ = ["DEFAULT_HOST", "api_settings"]
