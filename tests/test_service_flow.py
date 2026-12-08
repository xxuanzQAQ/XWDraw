"""绘图主流程的定向单测：发送、统计、冷却与失败回滚。"""

import io
import asyncio

import pytest
from PIL import Image
from sqlmodel import SQLModel
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import gsuid_core.utils.database.base_models as base_models
from XWDraw.xw_core import service
from gsuid_core.models import Event
from XWDraw.xw_core.api import XwApiError, ApiSettings, ImageMetadata, GenerationResult
from XWDraw.xw_core.prompt import DrawParams
from XWDraw.xw_database.models import XWDrawStat, XWDrawCooldown


class FakeBot:
    def __init__(self) -> None:
        self.messages: list[object] = []

    async def send(self, message: object) -> None:
        self.messages.append(message)


def _png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (255, 255, 255)).save(buffer, format="PNG")
    return buffer.getvalue()


def _event(user_id: str = "u1") -> Event:
    return Event(
        bot_id="onebot",
        bot_self_id="10000",
        user_type="group",
        group_id="g1",
        user_id=user_id,
        sender={"nickname": "甲"},
    )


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


def _patch_style(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_style(settings: ApiSettings, prompt: str) -> tuple[str, str]:
        return prompt, ""

    monkeypatch.setattr(service, "apply_random_style", fake_style)


def _patch_success(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_style(monkeypatch)

    async def fake_generate(
        settings: ApiSettings,
        params: DrawParams,
        prompt: str,
        reference: bytes | None,
    ) -> GenerationResult:
        return GenerationResult(filename="20261027/fake.png", width=800, height=800, prompt=prompt)

    async def fake_download(settings: ApiSettings, path: str) -> bytes:
        return _png_bytes()

    async def fake_metadata(settings: ApiSettings, filename: str) -> ImageMetadata:
        return ImageMetadata(
            nsfw_score=0.01,
            is_r18=False,
            is_r18g=False,
            width=768,
            height=768,
            model_index=0,
            steps=30,
            cfg_scale=7.0,
            original_input="",
            prompt="",
            characters=(),
            styles=(),
            costumes=(),
        )

    monkeypatch.setattr(service, "generate_image", fake_generate)
    monkeypatch.setattr(service, "download_image", fake_download)
    monkeypatch.setattr(service, "fetch_image_metadata", fake_metadata)


async def _success_scenario(engine) -> None:
    await _create_tables(engine)
    bot = FakeBot()
    await service.handle_draw(bot, _event(), "1girl -w 768 -h 768", None)
    assert len(bot.messages) == 2
    assert isinstance(bot.messages[0], str)
    assert "尺寸: 768x768" in bot.messages[0]
    assert "800x800" in str(bot.messages[1])
    assert await XWDrawStat.count_success(user_id="u1") == 1

    blocked = FakeBot()
    await service.handle_draw(blocked, _event(), "1girl", None)
    assert isinstance(blocked.messages[0], str)
    assert "冷却" in blocked.messages[0]


async def _failure_scenario(monkeypatch: pytest.MonkeyPatch, engine) -> None:
    await _create_tables(engine)

    async def fake_generate(
        settings: ApiSettings,
        params: DrawParams,
        prompt: str,
        reference: bytes | None,
    ) -> GenerationResult:
        raise XwApiError("上游炸了", 500)

    monkeypatch.setattr(service, "generate_image", fake_generate)
    bot = FakeBot()
    await service.handle_draw(bot, _event(), "1girl", None)

    assert len(bot.messages) == 2
    assert isinstance(bot.messages[1], str)
    assert "画笔断了" in bot.messages[1]
    assert await XWDrawCooldown.claim(bot_id="onebot", user_id="u1", cooldown=60) == 0
    assert await XWDrawStat.count_success(user_id="u1") == 0


def test_success_and_cooldown(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_success(monkeypatch)
    engine = _install_db(monkeypatch)
    asyncio.run(_success_scenario(engine))


def test_failure_clears_cooldown(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_style(monkeypatch)
    engine = _install_db(monkeypatch)
    asyncio.run(_failure_scenario(monkeypatch, engine))
