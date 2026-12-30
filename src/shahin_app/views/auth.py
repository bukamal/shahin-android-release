from __future__ import annotations

import asyncio

import flet as ft

from ..api import ApiError
from ..config import LOGIN_POLL_ATTEMPTS, LOGIN_POLL_INTERVAL
from ..theme import PALETTE, card, empty_state, hero_banner, outline_button, primary_button, text, title
from ..version import APP_VERSION, BUILD_NUMBER
from .update_view import update_entry


def login_view(app) -> ft.Control:
    status = text("سجّل الدخول بحسابك في Telegram للوصول إلى شاهين.", 13, PALETTE["muted"], text_align=ft.TextAlign.CENTER)
    progress = ft.ProgressRing(width=26, height=26, color=PALETTE["brand"], stroke_width=3, visible=False)
    open_button = primary_button("فتح Telegram لتأكيد الدخول", lambda e: None, ft.Icons.LOGIN, expand=True, disabled=True)
    check_button = outline_button("تحقق من حالة الدخول", lambda e: None, ft.Icons.REFRESH, expand=True, disabled=True)
    start_button = primary_button("تسجيل الدخول عبر Telegram", lambda e: None, ft.Icons.LOGIN, expand=True)
    state = {"deep_link": None, "token": None, "checking": False, "done": False}

    async def check_status(e=None):
        token = state.get("token")
        if not token or state.get("checking") or state.get("done"):
            return False
        state["checking"] = True
        try:
            try:
                result = await asyncio.to_thread(app.api.auth_poll, token)
            except ApiError as exc:
                if exc.status == 404:
                    status.value = "انتهت صلاحية طلب الدخول. اطلب رمزاً جديداً."
                    state["done"] = True
                    progress.visible = False
                    start_button.disabled = False
                    check_button.disabled = True
                    app.page.update()
                    return False
                status.value = exc.message
                app.page.update()
                return False
            current = result.get("status")
            if current == "pending":
                status.value = "بانتظار تأكيدك في Telegram... اضغط Start في المحادثة ثم عد إلى التطبيق."
                app.page.update()
                return False
            if current == "confirmed":
                state["done"] = True
                progress.visible = False
                app.save_session(result["token"])
                app.user = result.get("user") or app.api.me()
                app.history.clear()
                app.route_user()
                return True
            if current == "expired":
                status.value = "انتهت صلاحية رمز الدخول. اطلب رمزاً جديداً."
                state["done"] = True
                progress.visible = False
                start_button.disabled = False
                check_button.disabled = True
                app.page.update()
                return False
            status.value = "تعذر إكمال تسجيل الدخول، حاول مجدداً."
            app.page.update()
            return False
        finally:
            state["checking"] = False

    async def poll_login(token: str):
        for _ in range(LOGIN_POLL_ATTEMPTS):
            if state.get("done") or state.get("token") != token:
                return
            if await check_status():
                return
            await asyncio.sleep(LOGIN_POLL_INTERVAL)
        if not state.get("done"):
            progress.visible = False
            start_button.disabled = False
            status.value = "لم يصل تأكيد الدخول. اضغط «تحقق من حالة الدخول» أو أعد المحاولة."
            app.page.update()

    def start_login(e):
        state["done"] = False
        state["token"] = None
        start_button.disabled = True
        check_button.disabled = True
        open_button.disabled = True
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
        check_button.disabled = False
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
        if state.get("token"):
            app.page.run_task(check_status)

    def manual_check(e):
        status.value = "جاري التحقق من حالة الدخول..."
        app.page.update()
        app.page.run_task(check_status)

    def on_lifecycle(e):
        try:
            if getattr(e, "state", None) in (ft.AppLifecycleState.RESUME, ft.AppLifecycleState.SHOW) and state.get("token") and not state.get("done"):
                app.page.run_task(check_status)
        except Exception:
            pass

    start_button.on_click = start_login
    open_button.on_click = reopen
    check_button.on_click = manual_check
    app.page.on_app_lifecycle_state_change = on_lifecycle

    login_card = card(
        ft.Column(
            [
                title("تسجيل الدخول عبر Telegram", 18),
                text(
                    "نستخدم حساب Telegram للتحقق من هويتك دون مشاركة أي كلمة مرور. اضغط الزر أدناه ثم Start داخل المحادثة.",
                    13,
                    PALETTE["muted"],
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Row([progress], alignment=ft.MainAxisAlignment.CENTER),
                status,
                start_button,
                open_button,
                check_button,
            ],
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        padding=18,
    )
    hero = hero_banner(
        "مرحباً بك في شاهين",
        "توصيل سريع وموثوق — نسخة Android الرسمية",
        "تسجيل الدخول الآمن",
        "🦅",
        chips=[f"الإصدار {APP_VERSION}", f"بناء {BUILD_NUMBER}", "Android"],
    )
    return ft.Column(
        [
            ft.Container(
                content=ft.Column(
                    [
                        hero,
                        login_card,
                        update_entry(app),
                        text(f"جميع البيانات محمية عبر HTTPS • الإصدار {APP_VERSION} (بناء {BUILD_NUMBER})", 11, PALETTE["muted"], text_align=ft.TextAlign.CENTER),
                    ],
                    spacing=12,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=16,
            )
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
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
                content=ft.Column(
                    [
                        hero_banner(role_label + " قيد المراجعة", "سيتم إشعارك عبر Telegram فور اعتماد الحساب.", "حالة الحساب", "⏳", chips=[f"الإصدار {APP_VERSION}"]),
                        card(
                            ft.Column(
                                [
                                    empty_state(ft.Icons.HOURGLASS_BOTTOM, role_label + " قيد المراجعة", "تم استلام بياناتك وسيراجعها فريق الإدارة قريباً.", action=primary_button("تحديث الحالة", refresh, ft.Icons.REFRESH, expand=True)),
                                    outline_button("تسجيل الخروج", lambda e: app.logout(), ft.Icons.LOGOUT, expand=True),
                                ],
                                spacing=10,
                            ),
                            padding=14,
                        ),
                        update_entry(app),
                    ],
                    spacing=12,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=16,
            )
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
