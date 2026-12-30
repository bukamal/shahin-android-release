from __future__ import annotations

import base64
import json
import os
import tempfile
from pathlib import Path
from typing import Callable

import flet as ft

try:
    from flet_geolocator import Geolocator as FletGeolocator
except Exception:
    FletGeolocator = None

try:
    from flet_shahin_update import AndroidUpdate
except Exception:
    AndroidUpdate = None

try:
    from flet_shahin_push import ShahinPush
except Exception:
    ShahinPush = None

from .api import ApiError, ShahinAPI
from .config import CART_KEY, SESSION_TOKEN_KEY
from .logo_data import FALCON_LOGO_B64
from .theme import PALETTE, empty_state, loading_view, primary_button, text, title


class ShahinApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.api = ShahinAPI()
        self.user: dict | None = None
        self.cart: list[dict] = []
        self.root_builder: Callable[[], ft.Control] | None = None
        self.history: list[Callable[[], ft.Control]] = []
        self.customer_tab = "home"
        self.rider_tab = "available"
        self.shop_tab = "overview"
        self.admin_section = "dashboard"
        self.selected_shop: dict | None = None
        self.tracking_order_id: int | None = None
        self.support_mode = "user"
        self.support_user_id: int | None = None
        self.file_callback: Callable | None = None
        self.notifications: list[dict] = []
        self.unread_count = 0
        self._notification_poller_started = False
        self._notifications_primed = False
        self.push_token: str | None = None
        self.geolocator = FletGeolocator() if FletGeolocator is not None else None
        self.android_update = AndroidUpdate() if AndroidUpdate is not None else None
        self.push_client = ShahinPush(on_token=self._on_push_token, on_opened=self._on_push_opened, on_message=self._on_push_message) if ShahinPush is not None else None
        self.file_picker = ft.FilePicker(on_result=self._on_file_result)
        try:
            if self.geolocator is not None:
                page.overlay.append(self.geolocator)
            if self.android_update is not None:
                page.overlay.append(self.android_update)
            if self.push_client is not None:
                page.overlay.append(self.push_client)
            page.overlay.append(self.file_picker)
        except Exception:
            pass

    # ---------- Persistence ----------
    def _session_file(self) -> Path:
        base = os.environ.get("FLET_APP_STORAGE_DATA") or os.environ.get("FLET_APP_STORAGE_TEMP")
        directory = Path(base) if base else Path.home() / ".shahin_android"
        try:
            directory.mkdir(parents=True, exist_ok=True)
        except Exception:
            directory = Path(tempfile.gettempdir()) / "shahin_android"
            directory.mkdir(parents=True, exist_ok=True)
        return directory / "session.json"

    def _file_read(self) -> dict:
        try:
            path = self._session_file()
            if path.is_file():
                data = json.loads(path.read_text(encoding="utf-8"))
                return data if isinstance(data, dict) else {}
        except Exception:
            pass
        return {}

    def _file_write(self, data: dict):
        try:
            path = self._session_file()
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            try:
                os.chmod(path, 0o600)
            except Exception:
                pass
        except Exception:
            pass

    def _storage_get(self, key: str):
        try:
            value = self.page.client_storage.get(key)
            if value is not None:
                return value
        except Exception:
            pass
        data = self._file_read()
        if key == SESSION_TOKEN_KEY:
            return data.get("token")
        if key == CART_KEY:
            return data.get("cart")
        return data.get(key)

    def _storage_set(self, key: str, value):
        try:
            self.page.client_storage.set(key, value)
        except Exception:
            pass
        data = self._file_read()
        if key == SESSION_TOKEN_KEY:
            data["token"] = value
        elif key == CART_KEY:
            data["cart"] = value
        else:
            data[key] = value
        self._file_write(data)

    def _storage_remove(self, key: str):
        try:
            self.page.client_storage.remove(key)
        except Exception:
            pass
        data = self._file_read()
        if key == SESSION_TOKEN_KEY:
            data.pop("token", None)
        elif key == CART_KEY:
            data.pop("cart", None)
        else:
            data.pop(key, None)
        self._file_write(data)

    def save_session(self, token: str):
        self.api.set_token(token)
        self._storage_set(SESSION_TOKEN_KEY, token)

    def clear_session(self):
        self.api.set_token(None)
        self._storage_remove(SESSION_TOKEN_KEY)

    def load_cart(self):
        try:
            raw = self._storage_get(CART_KEY)
            self.cart = raw if isinstance(raw, list) else []
        except Exception:
            self.cart = []

    def save_cart(self):
        self._storage_set(CART_KEY, self.cart)

    # ---------- Navigation ----------
    def boot(self):
        self.load_cart()
        token = self._storage_get(SESSION_TOKEN_KEY)
        if token:
            self.api.set_token(token)
            try:
                self.user = self.api.me()
                self.route_user()
                return
            except ApiError as exc:
                if exc.status in (401, 403):
                    self.clear_session()
                else:
                    self.show_connection_error(exc)
                    return
        self.show_login()

    def show_connection_error(self, exc: Exception):
        def retry(e=None):
            self.boot()

        def switch_account(e=None):
            self.clear_session()
            self.show_login()

        self.show(
            lambda: ft.Container(
                content=ft.Column(
                    [
                        ft.Image(src_base64=FALCON_LOGO_B64, width=110, height=110),
                        title("تعذر الاتصال بالخادم", 18),
                        text("تم الاحتفاظ بجلستك. تحقق من اتصال الإنترنت ثم أعد المحاولة.", 13, PALETTE["muted"], text_align=ft.TextAlign.CENTER),
                        text(str(exc), 11, PALETTE["muted"], text_align=ft.TextAlign.CENTER),
                        primary_button("إعادة المحاولة", retry, ft.Icons.REFRESH, expand=True),
                        ft.TextButton("تسجيل الدخول بحساب آخر", on_click=switch_account),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                ),
                padding=24,
                expand=True,
                alignment=ft.alignment.center,
            )
        )

    def show_login(self):
        from .views.auth import login_view
        self.show(lambda: login_view(self))

    def show_pending(self):
        from .views.auth import pending_view
        self.show(lambda: pending_view(self))

    def route_user(self):
        if not self.user:
            self.show_login()
            return
        self.refresh_notifications(silent=True)
        self.start_notification_poller()
        if self.push_token:
            try:
                self.page.run_task(self._register_push_token, self.push_token)
            except Exception:
                pass
        role = self.user.get("role") or "customer"
        approved = self.user.get("is_approved")
        if role == "admin":
            from .views.admin import admin_shell
            self.show(lambda: admin_shell(self))
        elif role == "shop" and approved:
            from .views.shop import shop_shell
            self.show(lambda: shop_shell(self))
        elif role == "rider" and approved:
            from .views.rider import rider_shell
            self.show(lambda: rider_shell(self))
        elif role in ("shop", "rider") and not approved:
            self.show_pending()
        else:
            from .views.customer import customer_shell
            self.show(lambda: customer_shell(self))

    def show(self, builder: Callable[[], ft.Control]):
        self.root_builder = builder
        self.render()

    def push(self, builder: Callable[[], ft.Control]):
        if self.root_builder:
            self.history.append(self.root_builder)
        self.root_builder = builder
        self.render()

    def back(self):
        if self.history:
            self.root_builder = self.history.pop()
            self.render()
        else:
            self.route_user()

    def render(self):
        self.page.controls.clear()
        if not self.root_builder:
            self.page.add(loading_view())
            self.page.update()
            return
        try:
            control = self.root_builder()
            self.page.add(control)
        except Exception as exc:
            self.page.add(
                ft.Container(
                    content=empty_state(
                        ft.Icons.ERROR_OUTLINE,
                        "حدث خطأ في العرض",
                        str(exc),
                        action=primary_button("إعادة المحاولة", lambda e: self.render(), ft.Icons.REFRESH),
                    ),
                    padding=20,
                )
            )
        self.page.update()

    def refresh(self):
        self.render()

    def logout(self):
        try:
            if self.push_token and self.api.token:
                self.api.unregister_device_token(self.push_token)
        except Exception:
            pass
        try:
            self.api.logout()
        except Exception:
            pass
        self.clear_session()
        self.user = None
        self.history.clear()
        self.cart = []
        self.save_cart()
        self.show_login()

    # ---------- UI helpers ----------
    def toast(self, message: str, error: bool = False, success: bool = False):
        bg = PALETTE["danger"] if error else (PALETTE["success"] if success else PALETTE["ink"])
        try:
            self.page.open(ft.SnackBar(content=ft.Text(message, color="#fff"), bgcolor=bg))
        except Exception:
            self.page.snack_bar = ft.SnackBar(content=ft.Text(message, color="#fff"), bgcolor=bg)
            self.page.snack_bar.open = True
            self.page.update()

    def confirm(self, heading: str, message: str, on_confirm: Callable):
        def close(e=None):
            try:
                self.page.close(dialog)
            except Exception:
                pass

        def accept(e):
            close()
            on_confirm()

        dialog = ft.AlertDialog(
            modal=True,
            title=title(heading, 16),
            content=text(message, 13, PALETTE["muted"]),
            actions=[
                ft.TextButton("إلغاء", on_click=close),
                ft.FilledButton("تأكيد", bgcolor=PALETTE["brand"], color="#fff", on_click=accept),
            ],
        )
        self.page.open(dialog)

    def show_dialog(self, dialog: ft.Control):
        self.page.open(dialog)

    def close_dialog(self, dialog: ft.Control):
        try:
            self.page.close(dialog)
        except Exception:
            pass

    def pick_image(self, callback: Callable):
        self.file_callback = callback
        try:
            self.file_picker.pick_files(file_type=ft.FilePickerFileType.IMAGE, allow_multiple=False)
        except Exception as exc:
            self.toast(f"تعذر فتح اختيار الصورة: {exc}", error=True)

    def _on_file_result(self, event):
        try:
            files = getattr(event, "files", None)
            if not files or not self.file_callback:
                return
            callback = self.file_callback
            self.file_callback = None
            callback(files[0])
        except Exception as exc:
            self.toast(f"تعذر قراءة الملف: {exc}", error=True)

    @staticmethod
    def file_to_data_url(file_obj) -> str:
        path = getattr(file_obj, "path", None)
        if not path:
            raise ApiError("تعذر الوصول إلى مسار الصورة")
        with open(path, "rb") as handle:
            raw = handle.read()
        if len(raw) > 3.5 * 1024 * 1024:
            raise ApiError("حجم الصورة يجب ألا يتجاوز 3.5MB")
        ext = (getattr(file_obj, "name", "") or "").lower()
        mime = "image/png" if ext.endswith(".png") else "image/webp" if ext.endswith(".webp") else "image/jpeg"
        return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"

    def _on_push_token(self, token: str):
        self.push_token = token
        if self.user and self.api.token:
            try:
                self.page.run_task(self._register_push_token, token)
            except Exception:
                pass

    async def _register_push_token(self, token: str):
        import asyncio
        try:
            await asyncio.to_thread(self.api.register_device_token, token, "android")
        except Exception:
            pass

    def _on_push_opened(self, payload: dict):
        self.refresh_notifications(silent=True)
        try:
            from .views.notifications_view import notification_center
            self.push(lambda: notification_center(self))
        except Exception:
            pass

    def _on_push_message(self, payload: dict):
        self.refresh_notifications(silent=False)
        self.toast("لديك إشعار جديد", success=True)

    def refresh_notifications(self, silent: bool = True):
        if not self.user or not self.api.token:
            return
        try:
            data = self.api.notifications(50) or {}
            items = data.get("items") or []
            unread = int(data.get("unread") or 0)
            if not silent and self._notifications_primed and unread > self.unread_count:
                self.toast("لديك إشعار جديد", success=True)
            self.notifications = items
            self.unread_count = unread
            self._notifications_primed = True
        except ApiError:
            pass

    def start_notification_poller(self):
        if self._notification_poller_started:
            return
        self._notification_poller_started = True
        try:
            self.page.run_task(self._notification_loop)
        except Exception:
            pass

    async def _notification_loop(self):
        import asyncio
        await asyncio.sleep(4)
        while self.user and self.api.token:
            try:
                data = await asyncio.to_thread(self.api.notifications, 50)
                items = data.get("items") or []
                unread = int(data.get("unread") or 0)
                if self._notifications_primed and unread > self.unread_count:
                    self.toast("لديك إشعار جديد", success=True)
                self.notifications = items
                self.unread_count = unread
                self._notifications_primed = True
            except Exception:
                pass
            await asyncio.sleep(20)

    def require_user_refresh(self):
        try:
            self.user = self.api.me()
        except ApiError:
            self.clear_session()
            self.show_login()
            raise
