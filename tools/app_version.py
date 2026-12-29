#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

_VERSION_FILE = Path(__file__).resolve().parents[1] / "src" / "shahin_app" / "version.py"


def read_app_version() -> tuple[str, str]:
    text = _VERSION_FILE.read_text(encoding="utf-8")
    version = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', text)
    number = re.search(r"BUILD_NUMBER\s*=\s*(\d+)", text)
    return (version.group(1) if version else "0.0.0", number.group(1) if number else "1")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--shell", action="store_true")
    args = parser.parse_args(argv)
    version, number = read_app_version()
    if args.version:
        print(version)
    elif args.build:
        print(number)
    elif args.shell:
        print(f'BUILD_VERSION="{version}"')
        print(f'BUILD_NUMBER="{number}"')
    else:
        print(f"{version} {number}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
