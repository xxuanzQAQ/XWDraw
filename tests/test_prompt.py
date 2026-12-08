"""小岸绘图提示词解析的定向单测。"""

import sys
import importlib.util
from pathlib import Path

PROMPT_PATH = Path(__file__).resolve().parents[1] / "XWDraw" / "xw_core" / "prompt.py"


def _load_prompt_module():
    spec = importlib.util.spec_from_file_location("xwdraw_prompt_under_test", PROMPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


prompt = _load_prompt_module()


def test_default_params() -> None:
    text, params = prompt.parse_prompt("1girl, solo", prompt.DrawDefaults())
    assert text == "1girl, solo"
    assert params.steps == 30
    assert params.cfg == 4.0
    assert params.width is None
    assert params.height is None
    assert params.seed == -1
    assert params.model is None


def test_size_flag_is_removed_from_prompt() -> None:
    text, params = prompt.parse_prompt("landscape, -横", prompt.DrawDefaults())
    assert text == "landscape,"
    assert (params.width, params.height) == (768, 512)


def test_custom_size_and_round8() -> None:
    text, params = prompt.parse_prompt("scene [1001x1001]", prompt.DrawDefaults())
    assert text == "scene"
    assert (params.width, params.height) == (1000, 1000)


def test_width_height_flags_override_size_flag() -> None:
    _, params = prompt.parse_prompt("scene -横 -w 800 -h 1200", prompt.DrawDefaults())
    assert (params.width, params.height) == (800, 1200)


def test_negative_prompts_are_merged() -> None:
    text, params = prompt.parse_prompt("1girl -n lowres, blurry ### bad hands, ugly", prompt.DrawDefaults())
    assert text == "1girl"
    assert params.negative == "bad hands, ugly, lowres, blurry"


def test_advanced_params_and_clamp() -> None:
    _, params = prompt.parse_prompt(
        "1girl -s 40 -c 8.5 -S 12345 -m 2 -d 1.7 -e 3",
        prompt.DrawDefaults(),
    )
    assert params.steps == 40
    assert params.cfg == 8.5
    assert params.seed == 12345
    assert params.model == 2
    assert params.denoising == 1.0
    assert params.iter == 3


def test_chinese_model_flag() -> None:
    text, params = prompt.parse_prompt("1girl 模型3", prompt.DrawDefaults())
    assert text == "1girl"
    assert params.model == 3


def test_r18_flags() -> None:
    _, params = prompt.parse_prompt("1girl -r18g", prompt.DrawDefaults())
    assert params.is_r18 is True
    assert params.is_r18g is True

    _, params = prompt.parse_prompt("1girl -r18", prompt.DrawDefaults())
    assert params.is_r18 is True
    assert params.is_r18g is False


def test_build_api_prompt() -> None:
    _, params = prompt.parse_prompt("1girl -w 768 -h 512 -s 30 -c 7 -S 42 -m 1 ### bad", prompt.DrawDefaults())
    api = prompt.build_api_prompt("1girl", params, has_image=False)
    assert api.startswith("1girl")
    assert "-w 768" in api
    assert "-h 512" in api
    assert "-S 42" in api
    assert "-m 1" in api
    assert "--n bad" in api
    assert "-d" not in api

    reference_api = prompt.build_api_prompt("1girl", params, has_image=True)
    assert "-d 0.7" in reference_api


def test_api_prompt_omits_size_when_unspecified() -> None:
    text, params = prompt.parse_prompt("清霄，刨手手", prompt.DrawDefaults())
    api = prompt.build_api_prompt(text, params, has_image=False)
    assert "-w" not in api
    assert "-h" not in api
    assert "-s 30" in api
    assert "-c 4" in api
