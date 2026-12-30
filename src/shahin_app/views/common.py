from __future__ import annotations

import flet as ft

from ..api import ApiError
from ..logo_data import FALCON_LOGO_B64
from ..theme import (
    col,
    PALETTE, card, empty_state, hero_banner, info_row, money, outline_button,
    primary_button, soft_box, status_label, text, text_field, title, top_bar,
)


def _parse_items(raw) -> list[dict]:
    if isinstance(raw, str):
        try:
            import json
            raw = json.loads(raw)
        except Exception:
            return []
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def items_summary(order: dict) -> str:
    items = _parse_items(order.get("items"))
    return "، ".join(f"{item.get('name', '')} ×{int(item.get('quantity') or 0)}" for item in items) or "لا توجد تفاصيل"


def order_breakdown(order: dict) -> ft.Control:
    return soft_box(
        col(
            [
                text(items_summary(order), 13),
                ft.Divider(height=8, color=PALETTE["line"]),
                info_row("المنتجات", money(order.get("subtotal"))),
                info_row("أجرة التوصيل", money(order.get("delivery_fee"))),
                info_row("الإجمالي", money(order.get("total_price")), bold=True),
            ],
            spacing=4,
        )
    )


def support_view(app, show_back: bool = True) -> ft.Control:
    messages_column = ft.Column(spacing=8, expand=True, scroll=ft.ScrollMode.AUTO, auto_scroll=True)
    message_input = text_field("رسالتك", hint="اكتب رسالتك...")
    status_text = text("", 12, PALETTE["muted"])
    last_messages: list[dict] = []

    def render_messages(messages: list[dict]):
        messages_column.controls.clear()
        if not messages:
            messages_column.controls.append(
                empty_state(ft.Icons.SUPPORT_AGENT, "كيف يمكننا مساعدتك؟", "اكتب رسالتك وسيرد عليك فريق الدعم قريباً.")
            )
        else:
            for item in messages:
                is_user = not item.get("is_from_admin")
                sender = "أنت" if is_user else (item.get("admin_name") or "فريق الدعم")
                body = ft.Container(
                    content=ft.Column(
                        [
                            text(sender, 10, "#ffe0d0" if is_user else PALETTE["muted"]),
                            text(item.get("message", ""), 14, "#ffffff" if is_user else PALETTE["ink"]),
                        ],
                        spacing=2,
                        tight=True,
                    ),
                    bgcolor=PALETTE["teal"] if is_user else "#ffffff",
                    border=ft.border.all(1, PALETTE["teal"] if is_user else PALETTE["line"]),
                    border_radius=16,
                    padding=ft.padding.symmetric(horizontal=13, vertical=9),
                )
                messages_column.controls.append(
                    ft.Row([body], alignment=ft.MainAxisAlignment.END if is_user else ft.MainAxisAlignment.START)
                )
        try:
            app.page.update()
        except Exception:
            pass

    def load(e=None):
        try:
            nonlocal last_messages
            last_messages = app.api.support_messages() or []
            render_messages(last_messages)
            status_text.value = f"{len(last_messages)} رسالة"
        except ApiError as exc:
            status_text.value = exc.message
        try:
            app.page.update()
        except Exception:
            pass

    def send(e=None):
        message = (message_input.value or "").strip()
        if not message:
            return
        try:
            app.api.send_support(message)
            message_input.value = ""
            load()
        except ApiError as exc:
            app.toast(exc.message, error=True)

    send_button = primary_button("إرسال", send, ft.Icons.SEND)
    header_children: list[ft.Control] = []
    if show_back:
        header_children.append(ft.IconButton(icon=ft.Icons.ARROW_FORWARD, icon_color="#ffffff", on_click=lambda e: app.back()))
    header_children.extend(
        [
            ft.Container(content=ft.Image(src_base64=FALCON_LOGO_B64, width=36, height=36, fit=ft.ImageFit.CONTAIN), width=46, height=46, bgcolor="#22ffffff", border_radius=14, alignment=ft.alignment.center),
            ft.Column(
                [
                    text("الدعم الفني", 11, "#ffd2b8", weight=ft.FontWeight.W_700),
                    title("محادثة الدعم", 18),
                    text("فريق شاهين معك", 11, "#c7ffffff"),
                ],
                spacing=1,
                expand=True,
            ),
            ft.Container(
                content=ft.Row([ft.Icon(ft.Icons.CIRCLE, size=8, color="#3ecf8e"), text("متصل", 11, "#ffffff", weight=ft.FontWeight.W_700)], spacing=5, tight=True),
                bgcolor="#20ffffff",
                border_radius=999,
                padding=ft.padding.symmetric(horizontal=10, vertical=5),
            ),
            ft.IconButton(icon=ft.Icons.REFRESH, on_click=load, icon_color="#ffffff"),
        ]
    )
    header = ft.Container(
        content=ft.Row(header_children, vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=9),
        gradient=ft.LinearGradient(colors=[PALETTE["ink"], "#1d4c5d", PALETTE["teal"]], begin=ft.alignment.top_right, end=ft.alignment.bottom_left),
        padding=ft.padding.symmetric(horizontal=12, vertical=12),
    )
    input_row = ft.Container(
        content=ft.Row([ft.Container(content=message_input, expand=True), send_button], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
        bgcolor=PALETTE["surface"],
        border=ft.border.only(top=ft.BorderSide(1, PALETTE["line"])),
        padding=ft.padding.symmetric(horizontal=12, vertical=8),
    )
    load()
    return ft.Column(
        [
            header,
            ft.Container(content=messages_column, expand=True, bgcolor="#eef2f5", padding=12),
            input_row,
        ],
        expand=True,
        spacing=0,
    )


def tracking_view(app, order_id: int) -> ft.Control:
    content = col(spacing=10)
    code_field: dict[str, ft.TextField | None] = {"input": None}
    error_text = text("", 12, PALETTE["danger"])

    def verify_code(e=None):
        field = code_field.get("input")
        code = (field.value or "").strip() if field else ""
        if len(code) != 4 or not code.isdigit():
            error_text.value = "أدخل الكود المكوّن من 4 أرقام"
            app.page.update()
            return
        try:
            app.api.verify_code(order_id, code)
            app.toast("تم التحقق من الكود بنجاح", success=True)
            load()
        except ApiError as exc:
            error_text.value = exc.message
            app.page.update()

    def load(e=None):
        content.controls.clear()
        error_text.value = ""
        try:
            status_data = app.api.order_status(order_id)
            orders = app.api.my_orders()
            order = next((o for o in orders if int(o.get("id", 0)) == int(order_id)), None)
            status = status_data.get("status")
            status_emojis = {"verifying": "🧾", "pending": "⏳", "paid": "💰", "preparing": "👨‍🍳", "ready_for_pickup": "📦", "delivering": "🛵", "completed": "✅", "rejected": "❌", "refunded": "↩️"}
            content.controls.append(hero_banner(f"طلب #{order_id}", status_label(status), "تتبع الطلب", status_emojis.get(status, "📦"), chips=[status_label(status)]))
            steps = [("paid", "مدفوع"), ("preparing", "تحضير"), ("ready_for_pickup", "جاهز"), ("delivering", "توصيل"), ("completed", "مكتمل")]
            order_steps = ["paid", "preparing", "ready_for_pickup", "delivering", "completed"]
            current_index = order_steps.index(status) if status in order_steps else -1
            step_controls = []
            for idx, (_, label) in enumerate(steps):
                active = idx <= current_index
                step_controls.append(
                    ft.Container(
                        content=text(label, 11, PALETTE["brand_dark"] if active else PALETTE["muted"], weight=ft.FontWeight.W_700 if active else None),
                        bgcolor=PALETTE["brand_soft"] if active else PALETTE["soft"],
                        border_radius=10,
                        padding=ft.padding.symmetric(horizontal=8, vertical=8),
                        expand=True,
                        alignment=ft.alignment.center,
                    )
                )
            content.controls.append(ft.Row(step_controls, spacing=5))
            if order:
                content.controls.append(card(col([text("تفاصيل الطلب", 14, weight=ft.FontWeight.W_800), order_breakdown(order)], spacing=8)))
            if status == "delivering":
                rider_name = status_data.get("rider_name") or "غير معروف"
                rider_phone = status_data.get("rider_phone") or ""
                rider_box = card(
                    col(
                        [
                            text("السائق", 13, PALETTE["muted"]),
                            text(rider_name, 15, weight=ft.FontWeight.W_800),
                            text(rider_phone, 13, PALETTE["muted"]),
                            outline_button("اتصال بالسائق", lambda e, p=rider_phone: app.page.launch_url(f"tel:{p}") if p else app.toast("رقم السائق غير متوفر", error=True), ft.Icons.PHONE, expand=True),
                        ],
                        spacing=5,
                    )
                )
                content.controls.append(rider_box)
                try:
                    eta = app.api.order_eta(order_id)
                    if eta.get("eta_minutes"):
                        content.controls.append(soft_box(text(f"⏱️ الوقت المتوقع: {eta.get('eta_minutes')} دقيقة ({round(float(eta.get('distance_km') or 0))} كم)", 13, PALETTE["teal"]), PALETTE["teal_soft"]))
                except ApiError:
                    pass
                if status_data.get("code_verified"):
                    content.controls.append(soft_box(text("✅ تم التحقق من كود التسليم", 13, PALETTE["success"], weight=ft.FontWeight.W_700), PALETTE["green_soft"]))
                else:
                    code_input = text_field("كود التأكيد", hint="4 أرقام", keyboard_type=ft.KeyboardType.NUMBER, max_length=4)
                    code_field["input"] = code_input
                    content.controls.append(card(col([text("أدخل كود التأكيد الذي يعطيك إياه السائق", 13, PALETTE["muted"]), code_input, error_text, primary_button("تحقق من الكود", verify_code, ft.Icons.CHECK_CIRCLE, expand=True)], spacing=8)))
            content.controls.append(outline_button("تحديث حالة الطلب", load, ft.Icons.REFRESH, expand=True))
        except ApiError as exc:
            content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الطلب", exc.message, action=primary_button("إعادة المحاولة", load, ft.Icons.REFRESH)))
        app.page.update()

    load()
    header = top_bar(app, "تتبع الطلب", f"طلب #{order_id}", actions=[ft.IconButton(icon=ft.Icons.REFRESH, on_click=load, icon_color=PALETTE["teal"])])
    return col([header, ft.Container(content=col([content], scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)
