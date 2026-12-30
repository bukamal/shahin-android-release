from __future__ import annotations

from typing import Any

from flet.core.control import Control

_INSTALL_TIMEOUT = 600.0


class AndroidUpdate(Control):
    """Non-visual bridge that opens Android's package installer for a verified APK."""

    def __init__(self, *, visible: bool | None = None, data: Any = None):
        super().__init__(visible=visible, data=data)

    def _get_control_name(self):
        return "shahin_update"

    async def install_apk(self, path: str) -> str:
        raw = await self.invoke_method_async(
            "install_apk",
            {"path": str(path)},
            wait_for_result=True,
            wait_timeout=_INSTALL_TIMEOUT,
        )
        result = str(raw or "")
        if result.startswith("error:"):
            raise RuntimeError(result[6:])
        if result not in ("ok", "permission_required"):
            raise RuntimeError("تعذر فتح مثبت أندرويد")
        return result
