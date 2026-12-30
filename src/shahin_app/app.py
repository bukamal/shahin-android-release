from __future__ import annotations

import base64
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

from .api import ApiError, ShahinAPI
from .config import CART_KEY, SESSION_TOKEN_KEY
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
        self.geolocator = FletGeolocator() if FletGeolocator is not None else None
        self.android_update = AndroidUpdate() if AndroidUpdate is not None else None
        self.file_picker = ft.FilePicker(on_result=self._on_file_result)
        try:
            if self.geolocator is not None:
                page.overlay.append(self.geolocator)
            if self.android_update is not None:
                page.overlay.append(self.android_update)
            page.overlay.append(self.file_picker)
        except Exception:
            pass

    # ---------- Persistence ----------
    def _storage_get(self, key: str):
        try:
            return self.page.client_storage.get(key)
        except Exception:
            return None

    def _storage_set(self, key: str, value):
        try:
            self.page.client_storage.set(key, value)
        except Exception:
            pass

    def _storage_remove(self, key: str):
        try:
            self.page.client_storage.remove(key)
        except Exception:
            pass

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
            except ApiError:
                self.clear_session()
        self.show_login()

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

    def require_user_refresh(self):
        try:
            self.user = self.api.me()
        except ApiError:
            self.clear_session()
            self.show_login()
            raise
