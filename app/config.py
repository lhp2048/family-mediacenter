import os
import shutil
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.runtime_paths import migrate_legacy_named_dir, resolve_family_data_root

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = PROJECT_ROOT / "config.yaml"
# Runtime data lives outside the install tree (upgrade-safe).
DATA_ROOT = resolve_family_data_root(
    product_id="family_mediacenter",
    env_var="FAMILY_MEDIACENTER_DATA",
    install_root=PROJECT_ROOT,
    legacy_relative="data",
)
DATA_DIR = DATA_ROOT
LOGS_DIR = DATA_ROOT / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "family_mediacenter.db"
_DOWNLOADS_ROOT = migrate_legacy_named_dir(
    data_root=DATA_ROOT,
    install_root=PROJECT_ROOT,
    relative="downloads",
    marker_name=".migrated_downloads",
)
DEFAULT_DOWNLOAD_REL = "downloads/multimedia"
DOWNLOAD_DIR = _DOWNLOADS_ROOT / "multimedia"


def default_download_dir() -> str:
    return str(DOWNLOAD_DIR)


DEFAULT_YTDLP_PATH = "yt-dlp"
VENV_YTDLP_PATH = PROJECT_ROOT / ".venv" / "bin" / "yt-dlp"
DEFAULT_FFMPEG_PATH = "ffmpeg"
VENV_FFMPEG_PATH = PROJECT_ROOT / ".venv" / "bin" / "ffmpeg"


def resolve_ytdlp_executable(path_cfg: str | None = None) -> str:
    """Resolve yt-dlp binary; prefer project .venv when config uses default name."""
    raw = (path_cfg or DEFAULT_YTDLP_PATH).strip() or DEFAULT_YTDLP_PATH

    if raw != DEFAULT_YTDLP_PATH:
        p = Path(raw)
        if p.is_file():
            return str(p.resolve())
        found = shutil.which(raw)
        if found:
            return found
        return raw

    if VENV_YTDLP_PATH.is_file():
        return str(VENV_YTDLP_PATH.resolve())
    found = shutil.which(DEFAULT_YTDLP_PATH)
    return found or raw


def resolve_ffmpeg_executable(path_cfg: str | None = None) -> str:
    """Resolve ffmpeg binary; prefer project .venv when config uses default name."""
    raw = (path_cfg or DEFAULT_FFMPEG_PATH).strip() or DEFAULT_FFMPEG_PATH

    if raw != DEFAULT_FFMPEG_PATH:
        p = Path(raw)
        if p.is_file():
            return str(p.resolve())
        found = shutil.which(raw)
        if found:
            return found
        return raw

    if VENV_FFMPEG_PATH.is_file():
        return str(VENV_FFMPEG_PATH.resolve())
    found = shutil.which(DEFAULT_FFMPEG_PATH)
    return found or raw


def resolve_ffprobe_executable(ffmpeg_path: str | None = None) -> str:
    """Resolve ffprobe next to ffmpeg or from PATH."""
    ffmpeg = resolve_ffmpeg_executable(ffmpeg_path)
    p = Path(ffmpeg)
    if p.is_file():
        sibling = p.with_name("ffprobe")
        if sibling.is_file():
            return str(sibling.resolve())
        sibling_exe = p.with_name("ffprobe.exe")
        if sibling_exe.is_file():
            return str(sibling_exe.resolve())
    found = shutil.which("ffprobe")
    return found or "ffprobe"

def resolve_download_dir(path: str | None = None) -> str:
    """Resolve download path; relative paths are under the runtime data root."""
    fallback = DOWNLOAD_DIR.resolve()
    raw = (path or default_download_dir()).strip() or default_download_dir()
    target = Path(raw)
    if not target.is_absolute():
        # Accept legacy "downloads/multimedia" relative to data root or install
        if raw.replace("\\", "/").startswith("downloads/"):
            target = (DATA_ROOT / raw).resolve()
        else:
            target = (DATA_ROOT / raw).resolve()
    else:
        target = target.resolve()
        try:
            target.relative_to(DATA_ROOT.resolve())
        except ValueError:
            try:
                target.relative_to(PROJECT_ROOT.resolve())
            except ValueError:
                if not target.is_dir():
                    target = fallback

    try:
        target.mkdir(parents=True, exist_ok=True)
        return str(target)
    except OSError:
        try:
            fallback.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        return str(fallback)


def download_dir_for_config(abs_or_rel: str) -> str:
    """Prefer data-root-relative path when saving config."""
    raw = (abs_or_rel or "").strip()
    if not raw:
        return str(DOWNLOAD_DIR)
    p = Path(raw)
    if not p.is_absolute():
        return raw.replace("\\", "/")
    try:
        rel = p.resolve().relative_to(DATA_ROOT.resolve())
        return rel.as_posix() or str(DOWNLOAD_DIR)
    except ValueError:
        return raw


def resolve_config_path(path: str | None) -> str:
    """Resolve config file path; relative paths are under project root."""
    raw = (path or "").strip()
    if not raw:
        return ""
    target = Path(raw)
    if not target.is_absolute():
        target = PROJECT_ROOT / target
    return str(target.resolve())


def resolve_ytdlp_cookies_file(path_cfg: str | None = None) -> str:
    resolved = resolve_config_path(path_cfg)
    if resolved and Path(resolved).is_file():
        return resolved
    return ""


class Aria2Settings(BaseSettings):
    runtime: str = "local"  # local | docker | remote
    rpc_url: str = "http://127.0.0.1:6800/jsonrpc"
    secret: str = ""
    container_name: str = "family-mediacenter-aria2"


class AlistSettings(BaseSettings):
    enabled: bool = False
    runtime: str = "local"  # local | docker | remote
    url: str = "http://127.0.0.1:5244"
    token: str = ""
    binary_path: str = ""
    container_name: str = "family-mediacenter-alist"


class YtdlpSettings(BaseSettings):
    cookies_file: str = ""
    cookies_from_browser: str = ""


class EngineSettings(BaseSettings):
    ytdlp_path: str = "yt-dlp"
    ffmpeg_path: str = "ffmpeg"
    ytdlp: YtdlpSettings = Field(default_factory=YtdlpSettings)
    aria2: Aria2Settings = Field(default_factory=Aria2Settings)
    alist: AlistSettings = Field(default_factory=AlistSettings)


class DownloadSettings(BaseSettings):
    default_dir: str = Field(default_factory=default_download_dir)
    max_concurrent: int = 3


class ServerSettings(BaseSettings):
    host: str = "127.0.0.1"
    port: int = 18026
    api_key: str = ""


class FilesSettings(BaseSettings):
    public_access: bool = True
    public_base_url: str = ""


class WebdavSettings(BaseSettings):
    enabled: bool = False
    username: str = ""
    password: str = ""
    read_only: bool = True


class MaterialsSettings(BaseSettings):
    dir: str = "ebooks"


class IntegrationHomeCardSettings(BaseSettings):
    cardId: str = "ebook"
    title: str = "电子图书"
    subtitle: str = "家庭书库 · 在线阅读"
    previewPath: str = "/api/v1/home/cards/ebook"
    detailRoute: str = "/ebook"
    sortOrder: int = 9
    enabled: bool = True


class IntegrationSettings(BaseSettings):
    portal_url: str = ""
    datacenter_api_base: str = ""
    datacenter_api_key: str = ""
    home_cards: list[IntegrationHomeCardSettings] = Field(default_factory=list)


class TvboxSettings(BaseSettings):
    public_feed: bool = True
    feed_title: str = "Family Media Center TVBox 多合一"
    feed_include_playlists: bool = True
    feed_playlist_group: str = "家庭播放列表"
    test_timeout: float = 15.0
    test_concurrency: int = 8
    test_max_body_mb: int = 5
    test_probe_children: int = 3
    test_live_sample: int = 3
    test_probe_sites: int = 3
    test_cms_search_keyword: str = "电影"
    spider_sidecar_enabled: bool = False
    spider_sidecar_url: str = "http://127.0.0.1:9978"
    spider_sidecar_timeout: float = 25.0
    test_schedule_enabled: bool = False
    test_schedule_interval_minutes: int = 360
    test_schedule_mode: str = "full"
    test_notify_webhook: str = ""


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FAMILY_MEDIACENTER_", extra="ignore")

    server: ServerSettings = Field(default_factory=ServerSettings)
    download: DownloadSettings = Field(default_factory=DownloadSettings)
    engines: EngineSettings = Field(default_factory=EngineSettings)
    files: FilesSettings = Field(default_factory=FilesSettings)
    webdav: WebdavSettings = Field(default_factory=WebdavSettings)
    materials: MaterialsSettings = Field(default_factory=MaterialsSettings)
    integration: IntegrationSettings = Field(default_factory=IntegrationSettings)
    tvbox: TvboxSettings = Field(default_factory=TvboxSettings)


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_settings() -> AppSettings:
    data: dict[str, Any] = {}
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, encoding="utf-8") as f:
            loaded = yaml.safe_load(f) or {}
            if isinstance(loaded, dict):
                data = loaded

    env_url = os.environ.get("FAMILY_MEDIACENTER_URL")
    if env_url:
        # FAMILY_MEDIACENTER_URL used by MCP; host/port can still override via env
        pass

    s = AppSettings(**data)
    s.download.default_dir = resolve_download_dir(s.download.default_dir)
    return s


def save_settings(settings: AppSettings) -> None:
    download = settings.download.model_dump()
    download["default_dir"] = download_dir_for_config(str(download.get("default_dir") or ""))
    data = {
        "server": settings.server.model_dump(),
        "download": download,
        "files": settings.files.model_dump(),
        "webdav": settings.webdav.model_dump(),
        "materials": settings.materials.model_dump(),
        "integration": settings.integration.model_dump(),
        "tvbox": settings.tvbox.model_dump(),
        "engines": {
            "ytdlp_path": settings.engines.ytdlp_path,
            "ffmpeg_path": settings.engines.ffmpeg_path,
            "ytdlp": settings.engines.ytdlp.model_dump(),
            "aria2": settings.engines.aria2.model_dump(),
            "alist": settings.engines.alist.model_dump(),
        },
    }
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, default_flow_style=False)


settings = load_settings()
