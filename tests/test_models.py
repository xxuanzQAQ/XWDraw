"""统计聚合与冷却表的定向单测。"""

import asyncio

import pytest
from sqlmodel import SQLModel
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import gsuid_core.utils.database.base_models as base_models
from XWDraw.xw_database.models import XWDrawStat, XWDrawCooldown


def _install_db(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(
        base_models,
        "async_maker",
        async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession),
    )
    monkeypatch.setattr(base_models, "sqlite_read_semaphore", None)
    monkeypatch.setattr(base_models, "sqlite_semaphore", None)
    monkeypatch.setattr(base_models, "_db_type", "sqlite")
    return engine


async def _create_tables(engine) -> None:
    tables = [
        SQLModel.metadata.tables["xwdrawstat"],
        SQLModel.metadata.tables["xwdrawcooldown"],
    ]
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all, tables=tables)


async def _add(
    *,
    user_id: str,
    nickname: str,
    success: bool = True,
    error: str = "",
) -> None:
    await XWDrawStat.add_stat(
        bot_id="onebot",
        user_id=user_id,
        group_id="g1",
        nickname=nickname,
        model_index=0,
        width=1024,
        height=1536,
        steps=30,
        seed=-1,
        is_r18=False,
        success=success,
        error=error,
        duration_ms=1000,
    )


async def _stats_scenario(engine) -> None:
    await _create_tables(engine)
    await _add(user_id="u1", nickname="甲")
    await _add(user_id="u1", nickname="甲", success=False, error="boom")
    await _add(user_id="u2", nickname="乙")
    await _add(user_id="u2", nickname="乙")

    assert await XWDrawStat.count_success() == 3
    assert await XWDrawStat.count_success(bot_id="onebot") == 3
    assert await XWDrawStat.count_success(user_id="u1") == 1
    assert await XWDrawStat.count_success(bot_id="other") == 0

    top = await XWDrawStat.top_users(limit=10)
    assert top[0][0] == "u2" and top[0][2] == 2
    assert top[1][0] == "u1" and top[1][2] == 1
    assert await XWDrawStat.user_rank(user_id="u2") == 1
    assert await XWDrawStat.user_rank(user_id="u1") == 2
    assert await XWDrawStat.user_rank(user_id="nobody") == 0


async def _cooldown_scenario(engine) -> None:
    await _create_tables(engine)
    assert await XWDrawCooldown.claim(bot_id="onebot", user_id="u1", cooldown=60) == 0
    assert await XWDrawCooldown.claim(bot_id="onebot", user_id="u1", cooldown=60) > 0
    await XWDrawCooldown.clear(bot_id="onebot", user_id="u1")
    assert await XWDrawCooldown.claim(bot_id="onebot", user_id="u1", cooldown=60) == 0


def test_stats_aggregation(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = _install_db(monkeypatch)
    asyncio.run(_stats_scenario(engine))


def test_cooldown_claim_and_clear(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = _install_db(monkeypatch)
    asyncio.run(_cooldown_scenario(engine))
