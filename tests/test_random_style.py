"""随机风格补全的定向单测。"""

import asyncio

import pytest

from XWDraw.xw_core import styles
from XWDraw.xw_core.api import XwApiError, ApiSettings, PresetLists


def _settings() -> ApiSettings:
    return ApiSettings(host="http://example.invalid", token="t", proxy="", timeout=1.0)


def test_prompt_style_detection() -> None:
    assert styles.prompt_uses_style("1girl, 风格026")
    assert styles.prompt_uses_style("来点 风格001，1girl")
    assert not styles.prompt_uses_style("1girl, solo")
    assert not styles.prompt_uses_style("场景001")


def test_candidates_exclude_placeholder_and_other_presets() -> None:
    names = ("风格001", "风格000", "场景001", "solo", "风格026")
    assert styles.style_candidates(names) == ("风格001", "风格026")


def test_apply_random_style_appends_candidate(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_fetch(settings: ApiSettings) -> PresetLists:
        return PresetLists(
            styles=("风格001", "风格002", "风格000", "场景001"),
            characters=(),
            costumes=(),
            users=(),
        )

    monkeypatch.setattr(styles, "fetch_presets", fake_fetch)
    monkeypatch.setattr(styles, "_cache", None)

    prompt, used = asyncio.run(styles.apply_random_style(_settings(), "1girl"))
    assert used in ("风格001", "风格002")
    assert prompt == f"1girl, {used}"


def test_used_or_empty_prompt_skips_fetch(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fail_fetch(settings: ApiSettings) -> PresetLists:
        raise AssertionError("已写风格或空提示词时不应请求预设")

    monkeypatch.setattr(styles, "fetch_presets", fail_fetch)
    monkeypatch.setattr(styles, "_cache", None)

    assert asyncio.run(styles.apply_random_style(_settings(), "1girl, 风格003")) == ("1girl, 风格003", "")
    assert asyncio.run(styles.apply_random_style(_settings(), "")) == ("", "")


def test_fetch_failure_keeps_prompt(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fail_fetch(settings: ApiSettings) -> PresetLists:
        raise XwApiError("上游炸了", 500)

    monkeypatch.setattr(styles, "fetch_presets", fail_fetch)
    monkeypatch.setattr(styles, "_cache", None)

    assert asyncio.run(styles.apply_random_style(_settings(), "1girl")) == ("1girl", "")
