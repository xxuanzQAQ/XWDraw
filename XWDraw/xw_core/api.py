"""小岸绘图服务端（Stable Diffusion WebUI API）客户端与响应解析。"""

from __future__ import annotations

import io
import base64
import asyncio
from typing import Optional
from dataclasses import dataclass
from urllib.parse import quote
from collections.abc import Mapping

import httpx
from PIL import Image, UnidentifiedImageError

from .prompt import DrawParams, build_api_prompt

MAX_IMAGE_BYTES = 20 * 1024 * 1024
DOWNLOAD_ATTEMPTS = 3


class XwApiError(RuntimeError):
    """可以直接展示给用户的接口错误。"""

    def __init__(self, message: str, status_code: int = 0) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class ApiSettings:
    host: str
    token: str
    proxy: str
    timeout: float


@dataclass(frozen=True)
class PresetLists:
    styles: tuple[str, ...]
    characters: tuple[str, ...]
    costumes: tuple[str, ...]
    users: tuple[str, ...]


@dataclass(frozen=True)
class PresetDetail:
    name: str
    preset_type: str
    prompt: str
    full_prompt: str
    images: tuple[str, ...]


@dataclass(frozen=True)
class UserPreset:
    name: str
    content: str
    added_at: str


@dataclass(frozen=True)
class ImageMetadata:
    nsfw_score: Optional[float]
    is_r18: bool
    is_r18g: bool
    width: Optional[int]
    height: Optional[int]
    model_index: Optional[int]
    steps: Optional[int]
    cfg_scale: Optional[float]
    original_input: str
    prompt: str
    characters: tuple[str, ...]
    styles: tuple[str, ...]
    costumes: tuple[str, ...]


@dataclass(frozen=True)
class GenerationResult:
    filename: str
    width: Optional[int]
    height: Optional[int]
    prompt: str


@dataclass(frozen=True)
class GenerationConfig:
    model_count: Optional[int]
    default_model_index: Optional[int]
    default_steps: Optional[int]
    default_cfg_scales: str
    steps_range: Optional[tuple[float, float]]
    cfg_range: Optional[tuple[float, float]]
    width_range: Optional[tuple[float, float]]
    height_range: Optional[tuple[float, float]]
    denoising_range: Optional[tuple[float, float]]


def normalize_host(host: str) -> str:
    value = host.strip().rstrip("/")
    if not value.startswith(("http://", "https://")):
        raise XwApiError("SD API 地址必须以 http:// 或 https:// 开头")
    return value


def image_path(filename: str) -> str:
    parts = [part for part in filename.strip().split("/") if part]
    if not parts:
        raise XwApiError("绘图服务返回的图片路径为空")
    return "/api/image/" + "/".join(quote(part, safe="") for part in parts)


def _new_client(settings: ApiSettings) -> httpx.AsyncClient:
    proxy = settings.proxy.strip() or None
    return httpx.AsyncClient(
        timeout=httpx.Timeout(settings.timeout, connect=20.0),
        follow_redirects=True,
        headers={"Authorization": f"Bearer {settings.token}"},
        proxy=proxy,
    )


def _friendly_status(status: int) -> str:
    if status == 401:
        return "访问令牌无效或已过期"
    if status == 403:
        return "访问被拒绝（可能是配额不足或权限不够）"
    if status == 404:
        return "接口或资源不存在"
    if status == 409:
        return "资源冲突"
    if status == 429:
        return "请求过于频繁，请稍后再试"
    if status >= 500:
        return "绘图服务暂时不可用"
    return "请求失败"


def _error_message(response: httpx.Response) -> str:
    text = response.text.strip()
    if not text:
        return f"HTTP {response.status_code}"
    try:
        payload: object = response.json()
    except ValueError:
        return f"HTTP {response.status_code}: {text[:200]}"
    if isinstance(payload, Mapping):
        for key in ("detail", "message", "error"):
            if key not in payload:
                continue
            value = payload[key]
            if isinstance(value, str) and value.strip():
                return value.strip()[:200]
    return f"HTTP {response.status_code}: {text[:200]}"


async def _request_json(
    client: httpx.AsyncClient,
    url: str,
    method: str,
    body: Optional[Mapping[str, object]] = None,
) -> object:
    try:
        response = await client.request(method, url, json=body)
    except httpx.TimeoutException as exc:
        raise XwApiError("请求绘图服务超时，请稍后重试或调大请求超时") from exc
    except httpx.TransportError as exc:
        raise XwApiError("连接绘图服务失败，请检查地址、代理与网络") from exc
    if response.status_code >= 400:
        raise XwApiError(
            f"{_friendly_status(response.status_code)}：{_error_message(response)}",
            response.status_code,
        )
    try:
        return response.json()
    except ValueError as exc:
        raise XwApiError("绘图服务返回了无法解析的数据") from exc


async def request_json(
    settings: ApiSettings,
    method: str,
    path: str,
    body: Optional[Mapping[str, object]] = None,
) -> object:
    url = f"{normalize_host(settings.host)}{path}"
    async with _new_client(settings) as client:
        return await _request_json(client, url, method, body)


def _has_complete_image_footer(data: bytes) -> bool:
    if not data:
        return False
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return data.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82")
    if data.startswith(b"\xff\xd8"):
        return data.endswith(b"\xff\xd9")
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        expected_size = int.from_bytes(data[4:8], "little") + 8
        return len(data) >= expected_size
    return False


def is_valid_image(data: bytes) -> bool:
    if len(data) <= 1024:
        return False
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError):
        return False
    return True


async def _stream_image(client: httpx.AsyncClient, url: str) -> bytes:
    async with client.stream("GET", url) as response:
        if response.status_code >= 400:
            await response.aread()
            raise XwApiError(
                f"{_friendly_status(response.status_code)}：{_error_message(response)}",
                response.status_code,
            )
        buffer = bytearray()
        async for chunk in response.aiter_bytes(64 * 1024):
            buffer.extend(chunk)
            if len(buffer) > MAX_IMAGE_BYTES:
                raise XwApiError("下载的图片超过 20MB，已停止")
            if _has_complete_image_footer(bytes(buffer)):
                break
        return bytes(buffer)


async def download_image(settings: ApiSettings, path: str) -> bytes:
    host = normalize_host(settings.host)
    url = path if path.startswith(("http://", "https://")) else f"{host}{path}"
    last_error = "图片下载失败"
    async with _new_client(settings) as client:
        for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
            try:
                data = await _stream_image(client, url)
            except httpx.TimeoutException:
                last_error = "下载图片超时"
            except httpx.HTTPError:
                last_error = "下载图片连接失败"
            else:
                if is_valid_image(data):
                    return data
                last_error = "下载到的图片不完整或无法识别"
            if attempt < DOWNLOAD_ATTEMPTS:
                await asyncio.sleep(float(attempt))
    raise XwApiError(last_error)


async def generate_image(
    settings: ApiSettings, params: DrawParams, prompt: str, reference: Optional[bytes]
) -> GenerationResult:
    payload: dict[str, object] = {
        "prompt": build_api_prompt(prompt, params, reference is not None),
        "is_r18": params.is_r18,
        "is_r18g": params.is_r18g,
    }
    if reference is not None:
        payload["image"] = f"data:image/png;base64,{_encode_base64(reference)}"
        payload["denoising_strength"] = params.denoising
    data = await request_json(settings, "POST", "/api/generate", payload)
    return parse_generation_result(data)


def parse_generation_result(payload: object) -> GenerationResult:
    mapping = _mapping(payload, "绘图结果")
    filename = _text(mapping, "filename")
    if not filename:
        raise XwApiError("绘图服务没有返回图片文件名")
    params_raw = _item(mapping, "params")
    params: Mapping[str, object] = _mapping(params_raw, "生成参数") if isinstance(params_raw, Mapping) else {}
    return GenerationResult(
        filename=filename,
        width=_integer(params, "width"),
        height=_integer(params, "height"),
        prompt=_text(mapping, "prompt"),
    )


def _encode_base64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _mapping(value: object, what: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise XwApiError(f"{what}格式不正确")
    return value


def _item(mapping: Mapping[str, object], key: str) -> object:
    return mapping[key] if key in mapping else None


def _text(mapping: Mapping[str, object], key: str, default: str = "") -> str:
    value = _item(mapping, key)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return default


def _number(mapping: Mapping[str, object], key: str) -> Optional[float]:
    value = _item(mapping, key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _integer(mapping: Mapping[str, object], key: str) -> Optional[int]:
    value = _number(mapping, key)
    return int(value) if value is not None else None


def _flag(mapping: Mapping[str, object], key: str) -> bool:
    value = _item(mapping, key)
    return value if isinstance(value, bool) else False


def _string_tuple(mapping: Mapping[str, object], key: str) -> tuple[str, ...]:
    value = _item(mapping, key)
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(item.strip() for item in value if isinstance(item, str) and item.strip())


def _float_range(mapping: Mapping[str, object], key: str) -> Optional[tuple[float, float]]:
    value = _item(mapping, key)
    if not isinstance(value, (list, tuple)) or len(value) < 2:
        return None
    first, second = value[0], value[1]
    if isinstance(first, bool) or isinstance(second, bool):
        return None
    if not isinstance(first, (int, float)) or not isinstance(second, (int, float)):
        return None
    return (float(first), float(second))


def _cfg_text(mapping: Mapping[str, object], models: object, default_index: Optional[int]) -> str:
    value = _item(mapping, "default_cfg_scales")
    if not isinstance(value, (int, float, list, tuple)) and isinstance(models, (list, tuple)):
        for model in models:
            if not isinstance(model, Mapping):
                continue
            if _integer(model, "id") != default_index:
                continue
            value = _item(model, "cfg_scale")
            break
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return f"{value:g}"
    if isinstance(value, (list, tuple)):
        return ", ".join(f"{item:g}" for item in value if isinstance(item, (int, float)))
    return "N/A"


def _preset_names(mapping: Mapping[str, object], preset_type: str) -> tuple[str, ...]:
    raw = _item(mapping, preset_type)
    if not isinstance(raw, Mapping):
        return ()
    names: list[str] = []
    for key, value in raw.items():
        if not isinstance(key, str):
            continue
        canonical = key.strip()
        if preset_type in ("style", "character_lora"):
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, str) and item.strip():
                        canonical = item.strip()
                        break
            elif isinstance(value, str) and value.strip():
                canonical = value.strip()
        if canonical:
            names.append(canonical)
    return tuple(dict.fromkeys(names))


def parse_presets(payload: object) -> PresetLists:
    mapping = _mapping(payload, "预设列表")
    return PresetLists(
        styles=_preset_names(mapping, "style"),
        characters=_preset_names(mapping, "character_lora"),
        costumes=_preset_names(mapping, "costume"),
        users=_preset_names(mapping, "user_presets"),
    )


def parse_preset_detail(payload: object, fallback_name: str) -> PresetDetail:
    mapping = _mapping(payload, "预设详情")
    return PresetDetail(
        name=_text(mapping, "name", fallback_name),
        preset_type=_text(mapping, "type"),
        prompt=_text(mapping, "prompt"),
        full_prompt=_text(mapping, "full_prompt"),
        images=_string_tuple(mapping, "images"),
    )


def parse_user_presets(payload: object) -> tuple[UserPreset, ...]:
    top = _mapping(payload, "用户预设")
    nested = _item(top, "user_presets")
    raw = _mapping(nested, "用户预设") if isinstance(nested, Mapping) else top
    presets: list[UserPreset] = []
    for name, info in raw.items():
        if not isinstance(name, str) or not name.strip():
            continue
        content = ""
        added_at = ""
        if isinstance(info, Mapping):
            content = _text(info, "content")
            added_at = _text(info, "added_at")
        elif isinstance(info, str):
            content = info.strip()
        presets.append(UserPreset(name=name.strip(), content=content, added_at=added_at))
    return tuple(presets)


def parse_metadata(payload: object) -> ImageMetadata:
    top = _mapping(payload, "图片元数据")
    nested = _item(top, "metadata")
    metadata = _mapping(nested, "图片元数据") if isinstance(nested, Mapping) else top
    params_raw = _item(metadata, "generation_params")
    params: Mapping[str, object] = _mapping(params_raw, "生成参数") if isinstance(params_raw, Mapping) else {}
    return ImageMetadata(
        nsfw_score=_number(metadata, "nsfw_score"),
        is_r18=_flag(metadata, "is_r18"),
        is_r18g=_flag(metadata, "is_r18g"),
        width=_integer(params, "width"),
        height=_integer(params, "height"),
        model_index=_integer(params, "model_index"),
        steps=_integer(params, "steps"),
        cfg_scale=_number(params, "cfg_scale"),
        original_input=_text(metadata, "original_input"),
        prompt=_text(metadata, "prompt"),
        characters=_string_tuple(metadata, "character"),
        styles=_string_tuple(metadata, "style"),
        costumes=_string_tuple(metadata, "costume"),
    )


def parse_generation_config(payload: object) -> GenerationConfig:
    mapping = _mapping(payload, "生成配置")
    models = _item(mapping, "models")
    default_index = _integer(mapping, "default_model_index")
    model_count = _integer(mapping, "model_count")
    if model_count is None and isinstance(models, (list, tuple)):
        model_count = len(models)
    return GenerationConfig(
        model_count=model_count,
        default_model_index=default_index,
        default_steps=_integer(mapping, "default_steps"),
        default_cfg_scales=_cfg_text(mapping, models, default_index),
        steps_range=_float_range(mapping, "steps_range"),
        cfg_range=_float_range(mapping, "cfg_range"),
        width_range=_float_range(mapping, "width_range"),
        height_range=_float_range(mapping, "height_range"),
        denoising_range=_float_range(mapping, "denoising_range"),
    )


async def fetch_presets(settings: ApiSettings) -> PresetLists:
    return parse_presets(await request_json(settings, "GET", "/api/presets"))


async def fetch_preset_detail(settings: ApiSettings, name: str) -> Optional[PresetDetail]:
    encoded = quote(name.strip(), safe="")
    for preset_type in ("character_lora", "style", "costume"):
        try:
            data = await request_json(settings, "GET", f"/api/preset-detail/{preset_type}/{encoded}")
        except XwApiError as exc:
            if exc.status_code == 404:
                continue
            raise
        mapping = _mapping(data, "预设详情")
        if "name" not in mapping:
            continue
        return parse_preset_detail(mapping, name.strip())
    return None


async def fetch_user_presets(settings: ApiSettings) -> tuple[UserPreset, ...]:
    return parse_user_presets(await request_json(settings, "GET", "/api/user-presets"))


async def add_user_preset(settings: ApiSettings, name: str, content: str) -> str:
    data = await request_json(
        settings,
        "POST",
        "/api/user-presets",
        {"preset_name": name, "preset_content": content},
    )
    mapping = _mapping(data, "添加预设结果")
    return _text(mapping, "message", "添加成功")


async def delete_user_preset(settings: ApiSettings, name: str) -> None:
    await request_json(settings, "DELETE", f"/api/user-presets/{quote(name.strip(), safe='')}")


async def fetch_recommended_prompts(settings: ApiSettings) -> tuple[str, ...]:
    data = await request_json(settings, "GET", "/api/recommended-prompts")
    mapping = _mapping(data, "推荐提示词")
    return _string_tuple(mapping, "prompts")


async def fetch_generation_config(settings: ApiSettings) -> GenerationConfig:
    return parse_generation_config(await request_json(settings, "GET", "/api/generation-config"))


def parse_recent_images(payload: object) -> tuple[str, ...]:
    mapping = _mapping(payload, "最近生成")
    raw = _item(mapping, "images")
    if not isinstance(raw, (list, tuple)):
        return ()
    paths: list[str] = []
    for item in raw:
        if isinstance(item, str) and item.strip():
            paths.append(item.strip())
        elif isinstance(item, Mapping):
            direct = _text(item, "path")
            if direct:
                paths.append(direct)
                continue
            filename = _text(item, "filename")
            if not filename:
                continue
            folder = _text(item, "date_folder")
            paths.append(f"{folder}/{filename}" if folder else filename)
    return tuple(paths)


async def fetch_recent_images(
    settings: ApiSettings,
    *,
    limit: int,
    exclude_r18: bool,
    exclude_r18g: bool,
) -> tuple[str, ...]:
    path = (
        f"/api/recent-images?limit={limit}"
        f"&exclude_r18={'true' if exclude_r18 else 'false'}"
        f"&exclude_r18g={'true' if exclude_r18g else 'false'}"
    )
    return parse_recent_images(await request_json(settings, "GET", path))


async def fetch_image_metadata(settings: ApiSettings, filename: str) -> ImageMetadata:
    folder, _, name = filename.strip().partition("/")
    if not folder or not name:
        raise XwApiError("绘图服务返回的图片路径格式不正确")
    path = f"/api/image-metadata/{quote(folder, safe='')}/{quote(name, safe='')}"
    return parse_metadata(await request_json(settings, "GET", path))


async def fetch_upload_metadata(settings: ApiSettings, image_base64: str) -> ImageMetadata:
    data = await request_json(settings, "POST", "/api/image-metadata-upload", {"image": image_base64})
    return parse_metadata(data)


def image_bytes_to_base64(data: bytes) -> str:
    return _encode_base64(data)


__all__ = [
    "ApiSettings",
    "GenerationConfig",
    "GenerationResult",
    "ImageMetadata",
    "PresetDetail",
    "PresetLists",
    "UserPreset",
    "XwApiError",
    "add_user_preset",
    "delete_user_preset",
    "download_image",
    "fetch_generation_config",
    "fetch_image_metadata",
    "fetch_preset_detail",
    "fetch_presets",
    "fetch_recent_images",
    "fetch_recommended_prompts",
    "fetch_upload_metadata",
    "fetch_user_presets",
    "generate_image",
    "image_bytes_to_base64",
    "image_path",
    "is_valid_image",
    "normalize_host",
    "parse_generation_config",
    "parse_generation_result",
    "parse_metadata",
    "parse_presets",
    "parse_recent_images",
    "parse_user_presets",
    "request_json",
]
