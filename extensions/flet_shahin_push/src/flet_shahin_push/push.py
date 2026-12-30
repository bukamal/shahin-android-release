from __future__ import annotations

import json

from flet.core.control import Control


class ShahinPush(Control):
    """Non-visual Flet control bridging Firebase Cloud Messaging events to Python."""

    def __init__(self, on_token=None, on_opened=None, on_message=None):
        super().__init__()
        self._on_token = on_token
        self._on_opened = on_opened
        self._on_message = on_message
        self._add_event_handler("token", self._handle_token)
        self._add_event_handler("opened", self._handle_opened)
        self._add_event_handler("message", self._handle_message)

    def _get_control_name(self):
        return "shahin_push"

    def _handle_token(self, event):
        token = event.data.strip() if isinstance(event.data, str) else ""
        if token and self._on_token is not None:
            self._on_token(token)

    def _handle_opened(self, event):
        try:
            data = json.loads(event.data or "{}")
        except (TypeError, ValueError):
            return
        if isinstance(data, dict) and self._on_opened is not None:
            self._on_opened(data)

    def _handle_message(self, event):
        try:
            data = json.loads(event.data or "{}")
        except (TypeError, ValueError):
            return
        if isinstance(data, dict) and self._on_message is not None:
            self._on_message(data)
