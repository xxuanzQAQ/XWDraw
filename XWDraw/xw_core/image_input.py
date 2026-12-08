"""图片输入：从事件里收集图片引用、读取字节并推算参考图尺寸。"""

from __future__ import annotations

import io
import base64
import binascii
from typing import Optional
from pathlib import Path

import httpx
from PIL import Image, UnidentifiedImageError

from gsuid_core.models import Event

from .prompt import DrawParams, round8, with_size

MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_REFERENCE_SIDE = 1536
MIN_REFERENCE_SIDE = 64


def collect_image_refs(ev: Event) -> tuple[str, ...]:
    refs: list[str] = []
    for content in ev.content:
        if content.type in ("image", "img") and isinstance(content.data, str):
            ref = content.data.strip()
            if ref:
                refs.append(ref)
    for item in ev.image_list:
        if isinstance(item, str) and item.strip():
            refs.append(item.strip())
    if isinstance(ev.image, str) and ev.image.strip():
        refs.append(ev.image.strip())
    return tuple(dict.fromkeys(refs))


def _decode_base64(value: str) -> bytes:
    encoded = value
    if value.startswith("data:image/"):
        _, separator, encoded = value.partition(",")
        if not separator:
            raise ValueError("图片 base64 数据格式不正确")
    elif value.startswith("base64://"):
        encoded = value[9:]
    try:
        return base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("图片 base64 数据无法解码") from exc


def _validate_image(data: bytes) -> bytes:
    if not data:
        raise ValueError("图片内容为空")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("图片超过 20MB")
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError("无法识别这张图片") from exc
    return data


async def read_image_ref(ref: str, timeout: float = 20.0) -> bytes:
    value = ref.strip()
    if not value:
        raise ValueError("图片引用为空")
    if value.startswith(("data:image/", "base64://")):
        return _validate_image(_decode_base64(value))
    if value.startswith("link://"):
        value = value[7:]
    if value.startswith(("http://", "https://")):
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                response = await client.get(value)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ValueError("下载图片失败") from exc
        return _validate_image(response.content)
    if value.startswith("file://"):
        value = value[7:]
    path = Path(value)
    if not path.is_file():
        raise ValueError("图片文件不存在")
    return _validate_image(path.read_bytes())


def image_size(data: bytes) -> Optional[tuple[int, int]]:
    try:
        with Image.open(io.BytesIO(data)) as image:
            width, height = image.size
    except (UnidentifiedImageError, OSError, ValueError):
        return None
    if width <= 0 or height <= 0:
        return None
    return width, height


def reference_size(data: bytes) -> Optional[tuple[int, int]]:
    size = image_size(data)
    if size is None:
        return None
    width, height = size
    ratio = min(1.0, MAX_REFERENCE_SIDE / max(width, height))
    return (
        max(MIN_REFERENCE_SIDE, round8(width * ratio)),
        max(MIN_REFERENCE_SIDE, round8(height * ratio)),
    )


def apply_reference_size(params: DrawParams, data: bytes) -> DrawParams:
    size = reference_size(data)
    if size is None:
        return params
    width, height = size
    if params.width is not None:
        width = params.width
    if params.height is not None:
        height = params.height
    return with_size(params, width, height)


__all__ = [
    "apply_reference_size",
    "collect_image_refs",
    "image_size",
    "read_image_ref",
    "reference_size",
]
