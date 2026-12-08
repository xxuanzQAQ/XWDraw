"""小岸 SD 绘图插件的可配置项。"""

from gsuid_core.utils.plugins_config.models import (
    GSC,
    GsDivider,
    GsIntConfig,
    GsStrConfig,
    GsBoolConfig,
    GsFloatConfig,
    GsListStrConfig,
)

CONFIG_DEFAULT: dict[str, GSC] = {
    "api_divider": GsDivider("服务端接口", ""),
    "host": GsStrConfig(
        "SD API 地址",
        "Stable Diffusion WebUI API 根地址，末尾不要带 /。",
        "https://sd.loping151.com",
    ),
    "token": GsStrConfig(
        "访问令牌",
        "调用 SD API 所需的 Bearer Token。",
        "",
        secret=True,
    ),
    "proxy": GsStrConfig(
        "代理地址",
        "请求绘图服务时使用的 HTTP/HTTPS 代理，例如 http://127.0.0.1:7890；留空表示直连。",
        "",
    ),
    "request_timeout": GsIntConfig(
        "请求超时（秒）",
        "单次绘图、下载图片或读取数据的超时时间。出图慢的机器可以调大。",
        180,
        max_value=600,
    ),
    "max_concurrent": GsIntConfig(
        "最大并发生成数",
        "同时向 SD 服务提交的绘图请求上限。",
        2,
        max_value=10,
    ),
    "generate_divider": GsDivider("生成参数", ""),
    "cd": GsIntConfig(
        "冷却时间（秒）",
        "每位用户两次绘图之间的最小间隔。",
        15,
        max_value=600,
    ),
    "default_steps": GsIntConfig("默认步数", "用户没有写 -s 时使用的推理步数。", 30, max_value=100),
    "default_cfg_scale": GsFloatConfig(
        "默认 CFG Scale",
        "用户没有写 -c 时使用的提示词引导强度。",
        4.0,
        min_value=1.0,
        max_value=30.0,
    ),
    "random_style": GsBoolConfig(
        "随机补全风格",
        "提示词里没写「风格0xx」预设时，随机补一个编号风格；关闭后不再自动添加。",
        True,
    ),
    "nsfw_threshold": GsFloatConfig(
        "NSFW 拦截阈值",
        "非白名单环境下的 NSFW 评分上限，超过该值不发送图片。",
        0.4,
        min_value=0.0,
        max_value=1.0,
    ),
    "whitelist_divider": GsDivider("白名单", ""),
    "whitelist_bots": GsListStrConfig(
        "Bot 白名单",
        "名单内的 Bot 账号不做 NSFW 拦截，并允许 -r18 / -r18g。",
        [],
    ),
    "whitelist_groups": GsListStrConfig(
        "群白名单",
        "名单内的群不做 NSFW 拦截，并允许 -r18 / -r18g。",
        [],
    ),
    "stats_divider": GsDivider("统计", ""),
    "stats_enabled": GsBoolConfig(
        "记录绘图统计",
        "关闭后不再写入绘图记录，绘图统计与绘图排行停留在已有数据。",
        True,
    ),
}
