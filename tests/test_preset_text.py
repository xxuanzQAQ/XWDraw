"""预设文本切分的定向单测。"""

from XWDraw.xw_core.api import PresetLists
from XWDraw.xw_core.preset_text import chunk_text, format_preset_list, format_preset_summary


def test_chunk_text_keeps_short_text_whole() -> None:
    assert chunk_text("abc") == ["abc"]
    assert chunk_text("") == []


def test_chunk_text_never_exceeds_size() -> None:
    text = "\n".join(["名字" * 20, "短行", "长行" * 500])
    chunks = chunk_text(text, 100)
    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)
    assert "短行" in "\n".join(chunks)


def test_chunk_text_preserves_all_content() -> None:
    text = "\n".join(f"第{index}行" for index in range(100))
    chunks = chunk_text(text, 50)
    assert "\n".join(chunks) == text


def test_preset_summary_and_list() -> None:
    presets = PresetLists(
        styles=("风格1", "风格2"),
        characters=("角色1",),
        costumes=(),
        users=(),
    )
    summary = format_preset_summary(presets)
    assert "风格 2 个" in summary
    assert "角色 1 个" in summary
    listing = format_preset_list(presets)
    assert "🎨 风格" in listing
    assert "风格1, 风格2" in listing
    assert "服装" not in listing


def test_preset_texts_handle_empty() -> None:
    empty = PresetLists(styles=(), characters=(), costumes=(), users=())
    assert "暂无可用预设" in format_preset_summary(empty)
    assert "暂无可用预设" in format_preset_list(empty)
