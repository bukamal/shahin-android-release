from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError
from urllib.request import Request, urlopen

GITHUB_REPO = "bukamal/shahin-android-release"
USER_AGENT = "ShahinAndroidUpdater/1.0"
MANIFEST_ASSET = "update.json"
_CHUNK = 256 * 1024


class UpdaterError(Exception):
    pass


class UpdaterHTTPError(UpdaterError):
    def __init__(self, status: int, message: str | None = None):
        self.status = int(status)
        super().__init__(message or f"HTTP {status}")


@dataclass(frozen=True)
class UpdateInfo:
    version: str
    build: int
    tag: str
    filename: str
    download_url: str
    sha256: str
    size: int = 0
    notes: str = ""
    page_url: str = ""


def version_tuple(value: str) -> tuple[int, ...]:
    text = str(value or "").strip().lstrip("vV")
    parts = []
    for chunk in text.split("."):
        digits = "".join(ch for ch in chunk if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts) or (0,)


def is_newer(version: str, build: int, current_version: str, current_build: int) -> bool:
    a, b = version_tuple(version), version_tuple(current_version)
    length = max(len(a), len(b))
    a = a + (0,) * (length - len(a))
    b = b + (0,) * (length - len(b))
    if a != b:
        return a > b
    return int(build or 0) > int(current_build or 0)


def _fetch_bytes(url: str, *, timeout: float = 20.0, accept: str | None = None, opener=None) -> bytes:
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    request = Request(url, headers=headers)
    open_fn = opener or urlopen
    try:
        with open_fn(request, timeout=timeout) as response:
            return response.read()
    except HTTPError as exc:
        raise UpdaterHTTPError(exc.code, f"HTTP {exc.code}") from exc
    except Exception as exc:
        raise UpdaterError(f"تعذر الاتصال بخادم التحديثات: {exc}") from exc


def fetch_latest_release(*, repo: str | None = None, timeout: float = 20.0, opener=None) -> dict:
    url = f"https://api.github.com/repos/{repo or GITHUB_REPO}/releases/latest"
    raw = _fetch_bytes(url, timeout=timeout, accept="application/vnd.github+json", opener=opener)
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise UpdaterError("استجابة خادم التحديثات غير صالحة") from exc


def _parse_tag(tag: str) -> tuple[str, int] | None:
    match = re.fullmatch(r"v?(\d+\.\d+\.\d+)(?:-b(\d+))?", str(tag or "").strip())
    if not match:
        return None
    return match.group(1), int(match.group(2) or 0)


def check_for_update(current_version: str, current_build: int, *, repo: str | None = None, opener=None) -> UpdateInfo | None:
    release = fetch_latest_release(repo=repo, opener=opener)
    if release.get("draft"):
        raise UpdaterError("إصدار التحديث غير منشور بعد")
    tag = str(release.get("tag_name") or "")
    parsed = _parse_tag(tag)
    assets = release.get("assets") or []
    manifest_url = next((a.get("browser_download_url") for a in assets if a.get("name") == MANIFEST_ASSET), None)
    manifest: dict = {}
    if manifest_url:
        try:
            manifest = json.loads(_fetch_bytes(manifest_url, opener=opener).decode("utf-8"))
        except UpdaterError:
            raise
        except Exception as exc:
            raise UpdaterError("ملف التحديث update.json غير صالح") from exc
    if manifest:
        version = str(manifest.get("version") or (parsed[0] if parsed else ""))
        build = int(manifest.get("build") or (parsed[1] if parsed else 0))
        filename = str(manifest.get("filename") or "")
        sha256 = str(manifest.get("sha256") or "")
        size = int(manifest.get("size") or 0)
        notes = str(manifest.get("notes") or release.get("body") or "")
    elif parsed:
        version, build = parsed
        apk_asset = next((a for a in assets if str(a.get("name") or "").lower().endswith(".apk") and a.get("state") == "uploaded"), None)
        if not apk_asset:
            raise UpdaterError("لم يُنشر ملف APK لهذا الإصدار")
        filename = str(apk_asset.get("name") or "")
        sha256 = str(apk_asset.get("digest") or "").removeprefix("sha256:")
        size = int(apk_asset.get("size") or 0)
        notes = str(release.get("body") or "")
    else:
        raise UpdaterError("إصدار التحديث غير صالح")
    if not is_newer(version, build, current_version, current_build):
        return None
    apk_asset = next((a for a in assets if a.get("name") == filename), None)
    if not apk_asset:
        apk_asset = next((a for a in assets if str(a.get("name") or "").lower().endswith(".apk") and a.get("state") == "uploaded"), None)
    if not apk_asset:
        raise UpdaterError("لم يُعثر على ملف APK في الإصدار")
    if not filename:
        filename = str(apk_asset.get("name") or "Shahin.apk")
    if not sha256:
        sha256 = str(apk_asset.get("digest") or "").removeprefix("sha256:")
    if not sha256:
        raise UpdaterError("ملف التحديث لا يحتوي بصمة تحقق")
    if not size:
        size = int(apk_asset.get("size") or 0)
    return UpdateInfo(
        version=version,
        build=build,
        tag=tag,
        filename=filename,
        download_url=str(apk_asset.get("browser_download_url") or ""),
        sha256=sha256,
        size=size,
        notes=notes,
        page_url=str(release.get("html_url") or ""),
    )


def download_update(
    info: UpdateInfo,
    dest_dir: Path,
    *,
    on_progress: Callable[[int, int], None] | None = None,
    cancel: Callable[[], bool] | None = None,
    timeout: float = 60.0,
) -> Path:
    if not info.download_url.startswith("https://github.com/"):
        raise UpdaterError("رابط التحديث غير موثوق")
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", info.filename or "Shahin.apk")
    if not safe_name.lower().endswith(".apk"):
        safe_name += ".apk"
    final_path = dest_dir / safe_name
    part_path = final_path.with_suffix(final_path.suffix + ".part")
    request = Request(info.download_url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=timeout) as response:
            total = int(response.headers.get("Content-Length") or info.size or 0)
            done = 0
            with open(part_path, "wb") as handle:
                while True:
                    if cancel and cancel():
                        raise UpdaterError("أُلغي تنزيل التحديث")
                    chunk = response.read(_CHUNK)
                    if not chunk:
                        break
                    handle.write(chunk)
                    done += len(chunk)
                    if on_progress:
                        on_progress(done, total)
    except UpdaterError:
        part_path.unlink(missing_ok=True)
        raise
    except HTTPError as exc:
        part_path.unlink(missing_ok=True)
        raise UpdaterHTTPError(exc.code, f"فشل تنزيل التحديث (HTTP {exc.code})") from exc
    except Exception as exc:
        part_path.unlink(missing_ok=True)
        raise UpdaterError(f"فشل تنزيل التحديث: {exc}") from exc
    if part_path.stat().st_size == 0:
        part_path.unlink(missing_ok=True)
        raise UpdaterError("ملف التحديث فارغ")
    part_path.replace(final_path)
    return final_path


def verify_update(path: Path, info: UpdateInfo) -> bool:
    path = Path(path)
    if not path.is_file():
        return False
    if info.size and path.stat().st_size != int(info.size):
        return False
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest().lower() == info.sha256.lower()


def app_update_dir() -> Path:
    base = os.environ.get("FLET_APP_STORAGE_DATA") or os.environ.get("FLET_APP_STORAGE_TEMP")
    if base:
        return Path(base) / "updates"
    import tempfile
    return Path(tempfile.gettempdir()) / "shahin_updates"
