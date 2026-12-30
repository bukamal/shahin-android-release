from __future__ import annotations

import asyncio

import flet as ft

from ..api import ApiError
from ..config import LOGIN_POLL_ATTEMPTS, LOGIN_POLL_INTERVAL
from ..theme import PALETTE, card, empty_state, eyebrow, outline_button, primary_button, text, title
from ..version import APP_VERSION, BUILD_NUMBER
from .update_view import update_entry


def login_view(app) -> ft.Control:
    status = text("سجّل الدخول بحسابك في Telegram للوصول إلى شاهين.", 13, PALETTE["muted"], text_align=ft.TextAlign.CENTER)
    progress = ft.ProgressRing(width=26, height=26, color=PALETTE["brand"], stroke_width=3, visible=False)
    open_button = primary_button("فتح Telegram لتأكيد الدخول", lambda e: None, ft.Icons.LOGIN, expand=True, disabled=True)
    start_button = primary_button("تسجيل الدخول عبر Telegram", lambda e: None, ft.Icons.LOGIN, expand=True)
    state = {"deep_link": None, "token": None}

    async def poll_login(token: str):
        for _ in range(LOGIN_POLL_ATTEMPTS):
            await asyncio.sleep(LOGIN_POLL_INTERVAL)
            try:
                result = await asyncio.to_thread(app.api.auth_poll, token)
            except ApiError as exc:
                if exc.status == 404:
                    status.value = "انتهت صلاحية طلب الدخول. اطلب رمزاً جديداً."
                    break
                status.value = exc.message
                app.page.update()
                continue
            current = result.get("status")
            if current == "pending":
                status.value = "بانتظار تأكيدك في Telegram... اضغط Start في المحادثة ثم عد إلى التطبيق."
                app.page.update()
                continue
            if current == "confirmed":
                app.save_session(result["token"])
                app.user = result.get("user") or app.api.me()
                app.history.clear()
                app.route_user()
                return
            if current == "expired":
                status.value = "انتهت صلاحية رمز الدخول. اطلب رمزاً جديداً."
                break
            status.value = "تعذر إكمال تسجيل الدخول، حاول مجدداً."
            break
        progress.visible = False
        start_button.disabled = False
        app.page.update()

    def start_login(e):
        start_button.disabled = True
        progress.visible = True
        status.value = "جاري إنشاء طلب دخول آمن..."
        app.page.update()
        try:
            data = app.api.auth_start("Shahin Android")
        except ApiError as exc:
            progress.visible = False
            start_button.disabled = False
            status.value = exc.message
            app.page.update()
            return
        state["token"] = data["token"]
        state["deep_link"] = data["deep_link"]
        open_button.disabled = False
        status.value = "اضغط «فتح Telegram» ثم Start داخل المحادثة، وسيتم الدخول تلقائياً."
        try:
            app.page.launch_url(data["deep_link"])
        except Exception:
            pass
        app.page.update()
        app.page.run_task(poll_login, data["token"])

    def reopen(e):
        if state["deep_link"]:
            try:
                app.page.launch_url(state["deep_link"])
            except Exception as exc:
                app.toast(f"تعذر فتح Telegram: {exc}", error=True)

    start_button.on_click = start_login
    open_button.on_click = reopen

    return ft.Column(
        [
            ft.Container(
                content=ft.Column(
                    [
                        ft.Container(
                            content=ft.Text("🦅", size=38),
                            width=84,
                            height=84,
                            bgcolor=PALETTE["brand"],
                            border_radius=24,
                            alignment=ft.alignment.center,
                        ),
                        eyebrow("توصيل سريع وموثوق"),
                        title("شاهين", 28),
                        text("نسخة Android", 12, PALETTE["muted"]),
                        card(
                            ft.Column(
                                [
                                    text("تسجيل الدخول الآمن", 16, weight=ft.FontWeight.W_800),
                                    text(
                                        "نستخدم حساب Telegram للتحقق من هويتك دون مشاركة أي كلمة مرور. سيتم فتح محادثة البوت لتأكيد الدخول.",
                                        12,
                                        PALETTE["muted"],
                                        text_align=ft.TextAlign.CENTER,
                                    ),
                                    ft.Container(content=progress, alignment=ft.alignment.center),
                                    status,
                                    start_button,
                                    open_button,
                                ],
                                spacing=10,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            padding=20,
                        ),
                        update_entry(app),
                        text(f"الإصدار {APP_VERSION} (بناء {BUILD_NUMBER}) • جميع البيانات محمية عبر HTTPS", 11, PALETTE["muted"], text_align=ft.TextAlign.CENTER),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                ),
                padding=24,
                alignment=ft.alignment.center,
                expand=True,
            )
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        alignment=ft.MainAxisAlignment.CENTER,
    )


def pending_view(app) -> ft.Control:
    user = app.user or {}
    role_label = "متجرك" if user.get("role") == "shop" else "طلب انضمامك كسائق"

    def refresh(e):
        try:
            app.require_user_refresh()
            app.route_user()
        except Exception as exc:
            app.toast(str(exc), error=True)

    return ft.Column(
        [
            ft.Container(
                content=empty_state(
                    ft.Icons.HOURGLASS_BOTTOM,
                    f"{role_label} قيد المراجعة",
                    "تم استلام بياناتك وسيراجعها فريق الإدارة قريباً. سيتم إشعارك عبر Telegram عند الاعتماد.",
                    action=primary_button("تحديث الحالة", refresh, ft.Icons.REFRESH),
                ),
                padding=20,
            ),
            ft.Container(
                content=outline_button("تسجيل الخروج", lambda e: app.logout(), ft.Icons.LOGOUT, expand=True),
                padding=ft.padding.symmetric(horizontal=20),
            ),
        ],
        expand=True,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
