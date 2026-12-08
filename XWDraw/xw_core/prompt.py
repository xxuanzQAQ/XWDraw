"""提示词参数解析与小岸绘图接口的参数拼装。"""

from __future__ import annotations

import re
from typing import Optional
from dataclasses import replace, dataclass

SIZE_FLAGS: tuple[tuple[str, tuple[int, int]], ...] = (
    (r"-横|横图|-landscape|\[横\]|，横|,横", (768, 512)),
    (r"-竖|竖图|-portrait|\[竖\]|，竖|,竖", (512, 768)),
    (r"-方|方图|-square|\[方\]|，方|,方", (640, 640)),
)

PARAM_PATTERNS: dict[str, tuple[str, type[int] | type[float]]] = {
    "width": (r"-w\s*(\d+)", int),
    "height": (r"-h\s*(\d+)", int),
    "steps": (r"-s\s*(\d+)", int),
    "cfg": (r"-c\s*([0-9.]+)", float),
    "denoising": (r"-d\s*([0-9.]+)", float),
    "model": (r"-m\s*(\d+)", int),
    "seed": (r"-(?:seed|sd|S)\s*(\d+)", int),
    "iter": (r"-e\s*(\d+)", int),
}

_CUSTOM_SIZE_RE = re.compile(r"\[?\s*(\d+)\s*[xX*]\s*(\d+)\s*\]?")
_NEGATIVE_RE = re.compile(r"-n\s+([^-]+)")
_MODEL_CN_RE = re.compile(r"模型(\d+)")


@dataclass(frozen=True)
class DrawDefaults:
    steps: int = 30
    cfg: float = 4.0


@dataclass(frozen=True)
class DrawParams:
    width: Optional[int] = None
    height: Optional[int] = None
    steps: int = 30
    cfg: float = 4.0
    seed: int = -1
    negative: str = ""
    is_r18: bool = False
    is_r18g: bool = False
    denoising: float = 0.7
    model: Optional[int] = None
    iter: Optional[int] = None


def round8(value: int | float) -> int:
    return round(value / 8) * 8


def _append_negative(current: str, extra: str) -> str:
    extra = extra.strip()
    if not extra:
        return current
    return f"{current}, {extra}" if current else extra


def parse_prompt(raw_prompt: str, defaults: DrawDefaults | None = None) -> tuple[str, DrawParams]:
    """把「提示词 + 小岸参数」拆成纯提示词与结构化参数。"""
    defaults = defaults or DrawDefaults()
    prompt = raw_prompt
    negative = ""

    if "###" in prompt:
        positive, _, rest = prompt.partition("###")
        prompt = positive.strip()
        negative = rest.strip()

    width: Optional[int] = None
    height: Optional[int] = None
    for pattern, size in SIZE_FLAGS:
        if re.search(pattern, prompt):
            width, height = size
            prompt = re.sub(pattern, "", prompt)
            break

    is_r18 = False
    is_r18g = False
    if "-r18g" in prompt:
        is_r18 = is_r18g = True
        prompt = prompt.replace("-r18g", "")
    elif "-r18" in prompt:
        is_r18 = True
        prompt = prompt.replace("-r18", "")

    custom_size = _CUSTOM_SIZE_RE.search(prompt)
    if custom_size:
        width = int(custom_size.group(1))
        height = int(custom_size.group(2))
        prompt = _CUSTOM_SIZE_RE.sub("", prompt)

    negative_flag = _NEGATIVE_RE.search(prompt)
    if negative_flag:
        negative = _append_negative(negative, negative_flag.group(1))
        prompt = _NEGATIVE_RE.sub("", prompt)

    model: Optional[int] = None
    model_cn = _MODEL_CN_RE.search(prompt)
    if model_cn:
        model = int(model_cn.group(1))
        prompt = _MODEL_CN_RE.sub("", prompt)

    steps = defaults.steps
    cfg = defaults.cfg
    seed = -1
    denoising = 0.7
    iterations: Optional[int] = None
    for key, (pattern, parse_value) in PARAM_PATTERNS.items():
        match = re.search(pattern, prompt)
        if not match:
            continue
        value = parse_value(match.group(1))
        if key == "width":
            width = int(value)
        elif key == "height":
            height = int(value)
        elif key == "steps":
            steps = int(value)
        elif key == "cfg":
            cfg = float(value)
        elif key == "denoising":
            denoising = min(1.0, max(0.0, float(value)))
        elif key == "model":
            model = int(value)
        elif key == "seed":
            seed = int(value)
        elif key == "iter":
            iterations = int(value)
        prompt = re.sub(pattern, "", prompt)

    if width is not None:
        width = round8(width)
    if height is not None:
        height = round8(height)

    return prompt.strip(), DrawParams(
        width=width,
        height=height,
        steps=steps,
        cfg=cfg,
        seed=seed,
        negative=negative,
        is_r18=is_r18,
        is_r18g=is_r18g,
        denoising=denoising,
        model=model,
        iter=iterations,
    )


def build_api_prompt(prompt: str, params: DrawParams, has_image: bool) -> str:
    """把结构化参数还原成 SD 服务端认识的提示词串。"""
    parts = [prompt]
    if params.width is not None:
        parts.append(f"-w {params.width}")
    if params.height is not None:
        parts.append(f"-h {params.height}")
    parts.append(f"-s {params.steps}")
    parts.append(f"-c {params.cfg:g}")
    if params.model is not None:
        parts.append(f"-m {params.model}")
    if params.seed != -1:
        parts.append(f"-S {params.seed}")
    if params.negative:
        parts.append(f"--n {params.negative}")
    if has_image and params.denoising:
        parts.append(f"-d {params.denoising:g}")
    if params.iter is not None:
        parts.append(f"-e {params.iter}")
    return " ".join(parts).strip()


def with_size(params: DrawParams, width: int, height: int) -> DrawParams:
    return replace(params, width=width, height=height)


__all__ = [
    "DrawDefaults",
    "DrawParams",
    "build_api_prompt",
    "parse_prompt",
    "round8",
    "with_size",
]
