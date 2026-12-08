"""小岸绘图插件的持久化模型。"""

from __future__ import annotations

import time
from typing import Optional
from datetime import datetime

from sqlmodel import Field, col, func, select
from sqlalchemy import UniqueConstraint
from sqlalchemy.ext.asyncio import AsyncSession

from gsuid_core.webconsole.mount_app import PageSchema, GsAdminModel, site
from gsuid_core.utils.database.base_models import BaseModel, with_session, with_read_session

# 热重载时旧 admin 类还留在 site.plugins_page 里；不清会每次重载多出一套管理页。
site.plugins_page.pop("XWDraw", None)


def _now() -> datetime:
    return datetime.now()


class XWDrawStat(BaseModel, table=True):
    """每次绘图尝试的记录。"""

    __table_args__ = {"extend_existing": True}

    group_id: Optional[str] = Field(title="群号", default=None, max_length=64, index=True)
    nickname: str = Field(title="昵称", default="", max_length=128)
    model_index: int = Field(title="模型索引", default=0)
    width: int = Field(title="宽", default=0)
    height: int = Field(title="高", default=0)
    steps: int = Field(title="步数", default=0)
    seed: int = Field(title="种子", default=-1)
    is_r18: bool = Field(title="R18", default=False)
    success: bool = Field(title="成功", default=True, index=True)
    error: str = Field(title="错误", default="", max_length=500)
    duration_ms: int = Field(title="耗时毫秒", default=0)
    created_at: datetime = Field(title="时间", default_factory=_now, index=True)

    @classmethod
    @with_session
    async def add_stat(
        cls,
        session: AsyncSession,
        *,
        bot_id: str,
        user_id: str,
        group_id: str | None,
        nickname: str,
        model_index: int,
        width: int,
        height: int,
        steps: int,
        seed: int,
        is_r18: bool,
        success: bool,
        error: str,
        duration_ms: int,
    ) -> None:
        session.add(
            cls(
                bot_id=bot_id,
                user_id=user_id,
                group_id=group_id,
                nickname=nickname[:128],
                model_index=model_index,
                width=width,
                height=height,
                steps=steps,
                seed=seed,
                is_r18=is_r18,
                success=success,
                error=error[:500],
                duration_ms=duration_ms,
            )
        )

    @classmethod
    @with_read_session
    async def count_success(
        cls,
        session: AsyncSession,
        *,
        bot_id: str | None = None,
        user_id: str | None = None,
        since: datetime | None = None,
    ) -> int:
        statement = select(func.count(col(cls.id))).where(col(cls.success).is_(True))
        if bot_id is not None:
            statement = statement.where(col(cls.bot_id) == bot_id)
        if user_id is not None:
            statement = statement.where(col(cls.user_id) == user_id)
        if since is not None:
            statement = statement.where(col(cls.created_at) >= since)
        result = await session.execute(statement)
        return int(result.scalar_one() or 0)

    @classmethod
    @with_read_session
    async def top_users(
        cls,
        session: AsyncSession,
        *,
        bot_id: str | None = None,
        limit: int = 10,
        since: datetime | None = None,
    ) -> list[tuple[str, str, int]]:
        statement = (
            select(col(cls.user_id), func.max(col(cls.nickname)), func.count(col(cls.id)))
            .where(col(cls.success).is_(True))
            .group_by(col(cls.user_id))
            .order_by(func.count(col(cls.id)).desc())
            .limit(limit)
        )
        if bot_id is not None:
            statement = statement.where(col(cls.bot_id) == bot_id)
        if since is not None:
            statement = statement.where(col(cls.created_at) >= since)
        result = await session.execute(statement)
        return [(str(user_id), str(nickname or ""), int(total)) for user_id, nickname, total in result.all()]

    @classmethod
    @with_read_session
    async def user_rank(cls, session: AsyncSession, *, user_id: str, bot_id: str | None = None) -> int:
        own_statement = select(func.count(col(cls.id))).where(
            col(cls.user_id) == user_id,
            col(cls.success).is_(True),
        )
        if bot_id is not None:
            own_statement = own_statement.where(col(cls.bot_id) == bot_id)
        own_result = await session.execute(own_statement)
        own = int(own_result.scalar_one() or 0)
        if own <= 0:
            return 0
        grouped = select(col(cls.user_id).label("uid"), func.count(col(cls.id)).label("total")).where(
            col(cls.success).is_(True)
        )
        if bot_id is not None:
            grouped = grouped.where(col(cls.bot_id) == bot_id)
        counted = grouped.group_by(col(cls.user_id)).having(func.count(col(cls.id)) > own).subquery()
        statement = select(func.count()).select_from(counted)
        result = await session.execute(statement)
        return int(result.scalar_one() or 0) + 1


class XWDrawCooldown(BaseModel, table=True):
    """每位用户在当前 Bot 下的冷却到期时间。"""

    __table_args__ = (
        UniqueConstraint("bot_id", "user_id", name="ux_xwdraw_cooldown_user"),
        {"extend_existing": True},
    )

    expire_at: float = Field(title="到期时间戳", default=0.0)

    @classmethod
    @with_session
    async def claim(cls, session: AsyncSession, *, bot_id: str, user_id: str, cooldown: int) -> int:
        now = time.time()
        statement = select(cls).where(col(cls.bot_id) == bot_id, col(cls.user_id) == user_id)
        result = await session.execute(statement)
        existing = result.scalars().first()
        if existing is not None and existing.expire_at > now:
            return int(existing.expire_at - now) + 1
        expire_at = now + max(0, cooldown)
        if existing is None:
            session.add(cls(bot_id=bot_id, user_id=user_id, expire_at=expire_at))
        else:
            existing.expire_at = expire_at
            session.add(existing)
        return 0

    @classmethod
    @with_session
    async def clear(cls, session: AsyncSession, *, bot_id: str, user_id: str) -> None:
        statement = select(cls).where(col(cls.bot_id) == bot_id, col(cls.user_id) == user_id)
        result = await session.execute(statement)
        existing = result.scalars().first()
        if existing is not None:
            await session.delete(existing)


@site.register_admin
class XWDrawStatAdmin(GsAdminModel):
    pk_name = "id"
    page_schema = PageSchema(label="小岸绘图记录", icon="fa fa-paint-brush")
    model = XWDrawStat


__all__ = [
    "XWDrawCooldown",
    "XWDrawStat",
    "XWDrawStatAdmin",
]
