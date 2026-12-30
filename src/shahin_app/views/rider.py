from __future__ import annotations

import flet as ft

from ..api import ApiError
from ..theme import (
    PALETTE, card, danger_button, empty_state, info_row, money, outline_button,
    primary_button, section_header, soft_box, status_pill, text, title, top_bar,
)
from .common import support_view
from .update_view import update_entry

RIDER_TABS = ["available", "active", "history", "account"]
RIDER_LABELS = ["المتاحة", "نشطة", "السجل", "حسابي"]
RIDER_ICONS = [ft.Icons.LOCATION_ON, ft.Icons.NAVIGATION, ft.Icons.HISTORY, ft.Icons.PERSON]


def rider_shell(app) -> ft.Control:
    if app.rider_tab not in RIDER_TABS:
        app.rider_tab = "available"
    if not getattr(app, "_rider_online_synced", False):
        try:
            app.api.rider_online(True)
        except Exception:
            pass
        app._rider_online_synced = True
    index = RIDER_TABS.index(app.rider_tab)

    def on_tab_change(e):
        app.rider_tab = RIDER_TABS[int(e.control.selected_index)]
        app.refresh()

    builders = {
        "available": lambda: rider_available(app),
        "active": lambda: rider_active(app),
        "history": lambda: rider_history(app),
        "account": lambda: rider_account(app),
    }
    content = builders[app.rider_tab]()
    nav = ft.NavigationBar(
        selected_index=index,
        bgcolor=PALETTE["surface"],
        indicator_color=PALETTE["brand_soft"],
        on_change=on_tab_change,
        destinations=[ft.NavigationBarDestination(icon=RIDER_ICONS[i], label=RIDER_LABELS[i]) for i in range(len(RIDER_TABS))],
    )
    return ft.Column([ft.Container(content=content, expand=True), nav], expand=True, spacing=0)


def _rider_net(order: dict) -> float:
    fee = float(order.get("delivery_fee") or 0)
    quoted = order.get("quoted_rider_commission")
    if quoted is None:
        commission = min(float(order.get("quoted_platform_fee") or 0), fee)
    else:
        commission = float(quoted or 0)
    return max(0.0, fee - commission)


def _send_location(app, status_text: ft.Text):
    if app.geolocator is None:
        status_text.value = "خدمة الموقع غير متاحة في هذا البناء"
        app.toast("خدمة تحديد الموقع غير متاحة", error=True)
        app.page.update()
        return
    try:
        app.geolocator.request_permission()
        position = app.geolocator.get_current_position()
        app.api.rider_location(position.latitude, position.longitude)
        status_text.value = "✅ تم إرسال موقعك للإدارة والعميل"
        app.toast("تم تحديث الموقع", success=True)
    except Exception as exc:
        status_text.value = f"تعذر إرسال الموقع: {exc}"
        app.toast("تعذر إرسال الموقع", error=True)
    app.page.update()


def rider_available(app) -> ft.Control:
    content = ft.Column(spacing=11)
    try:
        stats = app.api.rider_stats() or {}
        app.api.rider_online(True)
        orders = app.api.rider_available() or []
        content.controls.append(
            ft.Row(
                [
                    card(ft.Column([text(str(stats.get("today_orders") or 0), 18, PALETTE["brand"], weight=ft.FontWeight.W_800), text("طلبات اليوم", 11, PALETTE["muted"])], horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, expand=True),
                    card(ft.Column([text(money(stats.get("today_earnings")), 14, PALETTE["brand"], weight=ft.FontWeight.W_800), text("صافي الربح", 11, PALETTE["muted"])], horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, expand=True),
                    card(ft.Column([text(str(stats.get("rating") and round(float(stats["rating"]), 1) or "-"), 18, PALETTE["brand"], weight=ft.FontWeight.W_800), text("التقييم", 11, PALETTE["muted"])], horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, expand=True),
                ],
                spacing=8,
            )
        )
        if not orders:
            content.controls.append(empty_state(ft.Icons.RADAR, "لا توجد طلبات متاحة الآن", "ستظهر الطلبات الجديدة هنا تلقائياً عند تجهيزها من المتاجر."))
        else:
            content.controls.append(section_header("طلبات متاحة", f"{len(orders)} طلب جاهز للاستلام"))
        for order in orders:
            order_id = int(order["id"])
            net = _rider_net(order)
            def accept(e, oid=order_id):
                try:
                    app.api.rider_accept(oid)
                    app.toast("تم قبول الطلب", success=True)
                    app.rider_tab = "active"
                    app.refresh()
                except ApiError as exc:
                    app.toast(exc.message, error=True)
            def reject(e, oid=order_id):
                app.confirm("رفض الطلب؟", "لن يظهر هذا الطلب لك مجدداً.", lambda: (_reject_order(app, oid), app.refresh()))
            content.controls.append(
                card(
                    ft.Column(
                        [
                            ft.Row([text(f"#{order_id} — {order.get('shop_name')}", 14, weight=ft.FontWeight.W_800, expand=True), text(money(net), 14, PALETTE["brand"], weight=ft.FontWeight.W_800)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            text(order.get("shop_address") or "", 12, PALETTE["muted"]),
                            text(order.get("address") or "", 12, PALETTE["muted"]),
                            info_row("أجرة التوصيل", money(order.get("delivery_fee"))),
                            info_row("صافي أرباحك", money(net), bold=True),
                            ft.Row([primary_button("قبول الطلب", accept, ft.Icons.CHECK, expand=True), danger_button("رفض", reject, ft.Icons.CLOSE, expand=True)], spacing=8),
                        ],
                        spacing=6,
                    )
                )
            )
        content.controls.append(outline_button("تحديث الطلبات", lambda e: app.refresh(), ft.Icons.REFRESH, expand=True))
    except ApiError as exc:
        content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الطلبات", exc.message))
    header = top_bar(app, "لوحة السائق", "الطلبات المتاحة", show_back=False, actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["brand"], on_click=lambda e: app.refresh())])
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def _reject_order(app, order_id: int):
    try:
        app.api.rider_reject(order_id)
    except ApiError as exc:
        app.toast(exc.message, error=True)


def rider_active(app) -> ft.Control:
    content = ft.Column(spacing=11)
    status_text = text("", 12, PALETTE["muted"])
    try:
        order = app.api.rider_active()
        if not order:
            content.controls.append(empty_state(ft.Icons.NAVIGATION, "لا يوجد طلب نشط", "اقبل طلباً من قسم «المتاحة» للبدء بالتوصيل."))
        else:
            order_id = int(order["id"])
            status_data = app.api.order_status(order_id)
            shop_phone = order.get("shop_phone") or ""
            customer_phone = order.get("customer_phone") or ""
            content.controls.append(
                card(
                    ft.Column(
                        [
                            ft.Row([text(f"#{order_id} — {order.get('shop_name')}", 15, weight=ft.FontWeight.W_800, expand=True), status_pill("delivering")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            info_row("أجرة التوصيل", money(order.get("delivery_fee"))),
                            info_row("صافي أرباحك", money(_rider_net(order)), bold=True),
                            info_row("المتجر", order.get("shop_address") or ""),
                            info_row("العميل", order.get("customer_name") or ""),
                            info_row("عنوان التسليم", order.get("address") or ""),
                            ft.Row(
                                [
                                    outline_button("اتصال بالمتجر", lambda e: app.page.launch_url(f"tel:{shop_phone}") if shop_phone else app.toast("رقم المتجر غير متوفر", error=True), ft.Icons.STORE, expand=True),
                                    outline_button("اتصال بالعميل", lambda e: app.page.launch_url(f"tel:{customer_phone}") if customer_phone else app.toast("رقم العميل غير متوفر", error=True), ft.Icons.PHONE, expand=True),
                                ],
                                spacing=7,
                            ),
                        ],
                        spacing=6,
                    )
                )
            )
            content.controls.append(
                soft_box(
                    ft.Column(
                        [
                            text("كود التأكيد للعميل", 12, PALETTE["brand_dark"], weight=ft.FontWeight.W_700),
                            text(order.get("confirmation_code") or "----", 26, PALETTE["brand_dark"], weight=ft.FontWeight.W_800, text_align=ft.TextAlign.CENTER),
                            text("✓ تم التحقق من العميل" if status_data.get("code_verified") else "بانتظار إدخال العميل للكود", 12, PALETTE["success"] if status_data.get("code_verified") else PALETTE["warning"], text_align=ft.TextAlign.CENTER),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=3,
                    ),
                    PALETTE["brand_soft"],
                    16,
                )
            )
            content.controls.append(
                soft_box(
                    text(
                        "✓ تم تأكيد الاستلام من المتجر" if order.get("pickup_verified") else "بانتظار تأكيد المتجر لاستلام الطلب",
                        12,
                        PALETTE["success"] if order.get("pickup_verified") else PALETTE["warning"],
                        weight=ft.FontWeight.W_700,
                    ),
                    PALETTE["green_soft"] if order.get("pickup_verified") else PALETTE["warning_soft"],
                )
            )
            def complete(e, oid=order_id):
                try:
                    app.api.rider_complete(oid)
                    app.toast("تم توصيل الطلب بنجاح", success=True)
                    app.rider_tab = "available"
                    app.refresh()
                except ApiError as exc:
                    app.toast(exc.message, error=True)
            def cancel(e, oid=order_id):
                app.confirm("تعذر التوصيل؟", "سيعود الطلب متاحاً لسائق آخر.", lambda: (_cancel_rider_order(app, oid), app.refresh()))
            ready = bool(status_data.get("code_verified")) and bool(order.get("pickup_verified"))
            content.controls.append(primary_button("تم التوصيل", complete, ft.Icons.CHECK_CIRCLE, expand=True, disabled=not ready))
            content.controls.append(outline_button("إرسال موقعي الحالي", lambda e: _send_location(app, status_text), ft.Icons.MY_LOCATION, expand=True))
            lat = order.get("shop_lat") or order.get("delivery_latitude")
            lng = order.get("shop_lng") or order.get("delivery_longitude")
            if lat and lng:
                content.controls.append(outline_button("عرض الموقع على الخريطة", lambda e, la=lat, ln=lng: app.page.launch_url(f"https://www.openstreetmap.org/?mlat={la}&mlon={ln}#map=15/{la}/{ln}"), ft.Icons.MAP, expand=True))
            status_text.value = "اضغط «إرسال موقعي الحالي» لتحديث موقعك للعميل."
            content.controls.append(status_text)
            content.controls.append(danger_button("تعذر التوصيل", cancel, ft.Icons.CANCEL, expand=True))
        content.controls.append(outline_button("تحديث", lambda e: app.refresh(), ft.Icons.REFRESH, expand=True))
    except ApiError as exc:
        content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الطلب النشط", exc.message))
    header = top_bar(app, "الطلب النشط", "تفاصيل التوصيل الحالية", show_back=False, actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["brand"], on_click=lambda e: app.refresh())])
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def _cancel_rider_order(app, order_id: int):
    try:
        app.api.rider_cancel(order_id, "تعذر التوصيل من التطبيق")
    except ApiError as exc:
        app.toast(exc.message, error=True)


def rider_history(app) -> ft.Control:
    content = ft.Column(spacing=10)
    try:
        orders = app.api.rider_history() or []
        if not orders:
            content.controls.append(empty_state(ft.Icons.HISTORY, "لا يوجد سجل بعد", "ستظهر هنا توصيلاتك المكتملة مع الأرباح."))
        for order in orders:
            content.controls.append(
                card(
                    ft.Column(
                        [
                            ft.Row([text(f"#{order.get('id')} — {order.get('shop_name')}", 14, weight=ft.FontWeight.W_800, expand=True), text(money(order.get("rider_fee")), 14, PALETTE["brand"], weight=ft.FontWeight.W_800)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            text(str(order.get("created_at") or "")[:10], 12, PALETTE["muted"]),
                        ],
                        spacing=4,
                    )
                )
            )
    except ApiError as exc:
        content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل السجل", exc.message))
    header = top_bar(app, "سجل التوصيلات", "آخر الطلبات المكتملة", show_back=False)
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def rider_account(app) -> ft.Control:
    content = ft.Column(spacing=11)
    state = {"online": True}
    try:
        stats = app.api.rider_stats() or {}
    except ApiError:
        stats = {}
    def toggle_online(e):
        state["online"] = bool(e.control.value)
        try:
            app.api.rider_online(state["online"])
            app.toast("أنت متصل الآن" if state["online"] else "أنت غير متصل", success=state["online"])
        except ApiError as exc:
            app.toast(exc.message, error=True)
    content.controls.extend(
        [
            card(ft.Column([title(app.user.get("name") or "سائق شاهين", 18), text(app.user.get("phone") or "", 12, PALETTE["muted"]), ft.Switch(label="متصل لاستقبال الطلبات", value=True, active_color=PALETTE["brand"], on_change=toggle_online)], spacing=8)),
            ft.Row(
                [
                    card(ft.Column([text(str(stats.get("today_orders") or 0), 18, PALETTE["brand"], weight=ft.FontWeight.W_800), text("طلبات اليوم", 11, PALETTE["muted"])], horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, expand=True),
                    card(ft.Column([text(money(stats.get("today_earnings")), 14, PALETTE["brand"], weight=ft.FontWeight.W_800), text("أرباح اليوم", 11, PALETTE["muted"])], horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=12, expand=True),
                ],
                spacing=8,
            ),
            outline_button("الدعم الفني", lambda e: app.push(lambda: support_view(app)), ft.Icons.SUPPORT_AGENT, expand=True),
            update_entry(app),
            danger_button("تسجيل الخروج", lambda e: app.confirm("تسجيل الخروج؟", "سيتم الخروج من حسابك على هذا الجهاز.", app.logout), ft.Icons.LOGOUT, expand=True),
        ]
    )
    header = top_bar(app, "حسابي", "حالة الاتصال والدعم", show_back=False)
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)
