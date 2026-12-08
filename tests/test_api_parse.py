"""接口响应的纯解析函数定向单测。"""

from XWDraw.xw_core.api import (
    image_path,
    parse_presets,
    parse_metadata,
    parse_user_presets,
    parse_recent_images,
    parse_generation_config,
    parse_generation_result,
)


def test_generation_config_from_models_list() -> None:
    config = parse_generation_config(
        {
            "models": [
                {"id": 0, "display_name": "动漫·默认", "cfg_scale": 4, "default": True},
                {"id": 10, "display_name": "Anima", "cfg_scale": 6, "default": False},
            ],
            "default_model_index": 0,
            "default_steps": 30,
            "steps_range": [10, 50],
            "cfg_range": [3, 20],
            "width_range": [768, 2048],
            "height_range": [768, 2048],
            "denoising_range": [0.0, 1.0],
        }
    )
    assert config.model_count == 2
    assert config.default_model_index == 0
    assert config.default_steps == 30
    assert config.default_cfg_scales == "4"
    assert config.steps_range == (10.0, 50.0)
    assert config.cfg_range == (3.0, 20.0)


def test_generation_config_legacy_shape() -> None:
    config = parse_generation_config(
        {
            "model_count": 3,
            "default_model_index": 1,
            "default_steps": 28,
            "default_cfg_scales": 7.5,
            "width_range": [512, 1536],
        }
    )
    assert config.model_count == 3
    assert config.default_cfg_scales == "7.5"
    assert config.steps_range is None
    assert config.width_range == (512.0, 1536.0)


def test_generation_result_reads_actual_size() -> None:
    result = parse_generation_result(
        {
            "status": "success",
            "filename": "20261123/194323_测试_ok.png",
            "prompt": "animalization, paw-pose, :3, 800x800",
            "params": {"width": 800, "height": 800, "steps": 30},
        }
    )
    assert result.filename == "20261123/194323_测试_ok.png"
    assert (result.width, result.height) == (800, 800)


def test_recent_images_keeps_date_folder() -> None:
    assert parse_recent_images(
        {
            "images": [
                {"filename": "022605_x.png", "date_folder": "20261027"},
                "20261026/full_path.png",
                {"path": "20261025/direct.png"},
                {"filename": ""},
                {"unknown": 1},
            ]
        }
    ) == (
        "20261027/022605_x.png",
        "20261026/full_path.png",
        "20261025/direct.png",
    )


def test_metadata_is_narrowed() -> None:
    metadata = parse_metadata(
        {
            "status": "success",
            "metadata": {
                "prompt": "masterpiece, 1girl",
                "original_input": "雨夜少女",
                "character": ["千咲"],
                "style": ["真实场景"],
                "costume": [],
                "nsfw_score": 0.126,
                "is_r18": True,
                "generation_params": {
                    "model_index": 2,
                    "steps": 40,
                    "cfg_scale": 7.0,
                    "width": 1024,
                    "height": 1536,
                },
            },
        }
    )
    assert metadata.nsfw_score == 0.126
    assert metadata.is_r18 is True
    assert metadata.is_r18g is False
    assert (metadata.width, metadata.height) == (1024, 1536)
    assert metadata.model_index == 2
    assert metadata.characters == ("千咲",)
    assert metadata.styles == ("真实场景",)
    assert metadata.costumes == ()


def test_presets_use_canonical_names() -> None:
    presets = parse_presets(
        {
            "character_lora": {"prompt1": ["角色1", "别名"]},
            "style": {"key": ["赛博朋克", "cyberpunk"]},
            "costume": {"女仆装": "maid outfit"},
            "user_presets": {"我的": {"content": "beautiful"}},
        }
    )
    assert presets.styles == ("赛博朋克",)
    assert presets.characters == ("角色1",)
    assert presets.costumes == ("女仆装",)
    assert presets.users == ("我的",)


def test_user_presets_accepts_nested_and_flat() -> None:
    nested = parse_user_presets({"user_presets": {"我的": {"content": "x", "added_at": "2024"}}})
    assert nested[0].name == "我的"
    assert nested[0].content == "x"
    assert nested[0].added_at == "2024"

    flat = parse_user_presets({"我的": "beautiful"})
    assert flat[0].name == "我的"
    assert flat[0].content == "beautiful"


def test_image_path_quotes_segments() -> None:
    assert image_path("20261027/a b.png") == "/api/image/20261027/a%20b.png"
    assert image_path("文件夹/图片.png").startswith("/api/image/%E6%96%87%E4%BB%B6%E5%A4%B9/")
