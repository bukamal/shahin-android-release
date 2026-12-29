#!/usr/bin/env python3
from __future__ import annotations

import compileall
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd: list[str], *, env=None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True, env=env)


def main() -> int:
    compileall.compile_dir(str(ROOT / "src"), quiet=1)
    compileall.compile_dir(str(ROOT / "tools"), quiet=1)
    compileall.compile_dir(str(ROOT / "tests"), quiet=1)
    try:
        import ruff  # noqa: F401
        has_ruff = True
    except Exception:
        has_ruff = False
    if has_ruff:
        run([sys.executable, "-m", "ruff", "check", "src", "tests", "tools"])
    run([sys.executable, "-m", "pytest", "-q"])
    print("quality gate passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
