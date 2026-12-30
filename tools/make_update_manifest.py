#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path


def main() -> int:
    apk = Path(os.environ["APK_PATH"])
    version = os.environ["APP_VERSION"]
    build = int(os.environ["BUILD_NUMBER"])
    notes = os.environ.get("RELEASE_NOTES", "تحديث جديد لتطبيق شاهين Android.")
    if not apk.is_file():
        print(f"APK not found: {apk}", file=sys.stderr)
        return 1
    digest = hashlib.sha256()
    with open(apk, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    manifest = {
        "version": version,
        "build": build,
        "filename": apk.name,
        "sha256": digest.hexdigest(),
        "size": apk.stat().st_size,
        "notes": notes,
    }
    Path("update.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
