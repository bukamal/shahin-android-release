#!/usr/bin/env python3
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    version_text = (ROOT / "src" / "shahin_app" / "version.py").read_text(encoding="utf-8")
    version = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', version_text)
    build = re.search(r"BUILD_NUMBER\s*=\s*(\d+)", version_text)
    assert version, "APP_VERSION missing"
    assert build, "BUILD_NUMBER missing"
    assert 'flet==0.28.3' in pyproject
    assert '"android.permission.INTERNET"' in pyproject
    assert '[tool.flet.app]' in pyproject and 'module = "main"' in pyproject
    assert (ROOT / "src" / "main.py").exists()
    assert (ROOT / "src" / "assets" / "icon.png").exists()
    print(f"preflight OK: Shahin {version.group(1)} build {build.group(1)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
