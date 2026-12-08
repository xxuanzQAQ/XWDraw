"""XWDraw 的 AI 知识库：插件加载时注册，供 RAG 检索。"""

from gsuid_core.ai_core.configs.ai_config import ai_config

if ai_config.get_config("enable").data:
    from gsuid_core.ai_core.models import KnowledgePoint
    from gsuid_core.ai_core.register import ai_entity

    _PLUGIN = "XWDraw"

    def _kp(kp_id: str, title: str, content: str, tags: list[str]) -> None:
        ai_entity(
            KnowledgePoint(
                id=kp_id,
                plugin=_PLUGIN,
                title=title,
                content=content,
                tags=tags,
            )
        )

    def register_knowledge() -> None:
        _kp(
            "xwdraw_overview",
            "XWDraw · 小岸 SD 绘图",
            """# XWDraw · 小岸 SD 绘图

XWDraw 是 GsCore 的 Stable Diffusion 绘图插件。所有命令统一带 `xw` 前缀，
群聊、私聊一致：`xw来点 <提示词>`、`xw查看预设`；不带前缀的裸命令不响应。
它调用配置的 SD API（默认 `https://sd.loping151.com`），需要部署者填好 host 与 token。

## 能力
- 文生图：`xw来点 <提示词>`。提示词没写「风格0xx」时会自动随机补一个编号风格（可在控制台关闭）。
- 参考图重绘：先发/引用一张图，再发 `xw来点 <提示词>`，第一张图作为参考图。
- 预设：查看服务端预设、查看自己的云端预设、添加/删除预设。
- 信息：推荐提示词、生成配置（模型数、步数/CFG/尺寸范围）、最近生成、图片元数据（看魔法）、绘图统计/排行、帮助。
- 白名单：群白名单与 Bot 白名单，只有主人能改；R18/R18G 仅白名单可用。
- 重载：主人可 `xw重载`，等价于 `core重载插件XWDraw`。

## 规则
- API 未配置或不可用时如实提示失败，不要编造图片或参数。
- 每位用户有冷却（默认 15 秒）和并发上限；频繁请求会被限流。
- `-r18` / `-r18g` 不是所有人都能用，非白名单会被拒绝。
- 最近生成/看魔法会受 NSFW 过滤和权限影响；非白名单看不到受限内容。
- 绘图结果是生成内容，不代表真实人物或事实。""",
            [
                "XWDraw",
                "小岸绘图",
                "SD绘图",
                "sd",
                "来点",
                "xw来点",
                "Stable Diffusion",
                "文生图",
                "参考图",
                "预设",
            ],
        )
        _kp(
            "xwdraw_commands",
            "XWDraw 命令速查与参数（xw 前缀）",
            """# XWDraw 命令速查（xw 前缀）

所有命令统一带 `xw` 前缀，群聊、私聊一致：`xw来点 <提示词>`、`xw查看预设`。
不带 `xw` 前缀的裸命令不响应。

## 绘图
`xw来点 <提示词>`：文生图；附一张图或引用一张图时作为参考图重绘。
没写「风格0xx」时会随机补一个编号风格，回执里会标出本张用的风格。

## 参数
`-横` / `横图` / `[横]`：768×512；`-竖` / `竖图` / `[竖]`：512×768；`-方` / `方图` / `[方]`：640×640
`[宽x高]`：自定义尺寸，自动取 8 的倍数
`### 内容`：之后作为负面提示词；`-n 内容`：追加负面
`-w` / `-h`：宽/高；`-s`：步数；`-c`：CFG Scale
不写尺寸时跟随预设自带尺寸（如「刨手手」是 800×800），没有命中预设则用服务端默认。
`-m <数字>` / `模型<数字>`：模型索引
`-d <数字>`：参考图去噪强度 0.0–1.0；`-e <数字>`：参考图迭代次数
`-S` / `-sd` / `-seed`：固定随机种子
`-r18` / `-r18g`：仅白名单

## 预设与信息
`xw查看预设`、`xw查看预设 <名称>`、`xw我的预设`、`xw添加预设 <名称> <内容>`、`xw删除预设 <名称>`
`xw推荐提示词`、`xw生成配置`、`xw最近生成 [n]`（默认 12，最多 20）、`xw看魔法`
`xw绘图统计`、`xw绘图排行`、`xw绘图帮助`

## 管理与重载
`xw白名单`、`xw添加群白名单 [群号]`、`xw添加Bot白名单 [BotID]`（主人）
`xw重载` / `xw重载绘图` / `xw重载本插件`（主人）

提示：示例 `xw来点 1girl, solo, smile -横`；自定义尺寸示例 `xw来点 雨夜霓虹街头的少女 -w 1024 -h 1536 -s 40 -c 8`。""",
            [
                "XWDraw",
                "命令",
                "来点",
                "xw来点",
                "查看预设",
                "绘图统计",
                "看魔法",
                "横图",
                "竖图",
                "负面提示词",
                "白名单",
            ],
        )

    register_knowledge()
