from __future__ import annotations

import flet as ft

from ..api import ApiError
from ..theme import PALETTE, card, empty_state, hero_banner, icon_box, outline_button, primary_button, pill_badge, text, text_field, top_bar

KIND_ICONS = {
    "new_order": (ft.Icons.RECEIPT_LONG, PALETTE["brand_soft"], PALETTE["brand"]),
    "order": (ft.Icons.DELIVERY_DINING, PALETTE["teal_soft"], PALETTE["teal"]),
    "payment": (ft.Icons.PAYMENTS if hasattr(ft.Icons, "PAYMENTS") else ft.Icons.WALLET, PALETTE["green_soft"], PALETTE["success"]),
    "payment_review": (ft.Icons.RECEIPT_LONG, PALETTE["brand_soft"], PALETTE["brand"]),
    "rider_assigned": (ft.Icons.TWO_WHEELER, PALETTE["teal_soft"], PALETTE["teal"]),
    "order_completed": (ft.Icons.CHECK_CIRCLE, PALETTE["green_soft"], PALETTE["success"]),
    "order_cancelled": (ft.Icons.CANCEL, PALETTE["danger_soft"], PALETTE["danger"]),
    "support": (ft.Icons.SUPPORT_AGENT, PALETTE["teal_soft"], PALETTE["teal"]),
    "admin_order": (ft.Icons.ADMIN_PANEL_SETTINGS, PALETTE["brand_soft"], PALETTE["brand"]),
}


def notification_bell(app) -> ft.Control:
    unread = int(getattr(app, "unread_count", 0) or 0)
    return ft.IconButton(
        icon=ft.Icons.NOTIFICATIONS_OUTLINED,
        icon_color=PALETTE["brand"],
        tooltip="الإشعارات",
        badge=ft.Badge(text=str(unread), bgcolor=PALETTE["brand"], text_color="#ffffff") if unread > 0 else None,
        on_click=lambda e: app.push(lambda: notification_center(app)),
    )


def notification_center(app) -> ft.Control:
    content = ft.Column(spacing=11)
    try:
        data = app.api.notifications(100) or {}
        items = data.get("items") or []
        unread = int(data.get("unread") or 0)
        app.notifications = items
        app.unread_count = unread
        prefs = app.api.notification_preferences() or {}
    except ApiError as exc:
        return ft.Column(
            [
                top_bar(app, "الإشعارات", "مركز الإشعارات", show_bell=False),
                ft.Container(content=empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الإشعارات", exc.message, action=primary_button("إعادة المحاولة", lambda e: app.refresh(), ft.Icons.REFRESH)), padding=14, expand=True),
            ],
            expand=True,
            spacing=0,
        )

    def mark_read(notification_id: int | None = None):
        try:
            app.api.mark_notifications_read(notification_id)
            app.refresh()
        except ApiError as exc:
            app.toast(exc.message, error=True)

    def clear_read(e=None):
        try:
            app.api.clear_read_notifications()
            app.toast("تم مسح الإشعارات المقروءة", success=True)
            app.refresh()
        except ApiError as exc:
            app.toast(exc.message, error=True)

    def render_item(item: dict) -> ft.Control:
        kind = str(item.get("kind") or "order")
        icon, bg, fg = KIND_ICONS.get(kind, (ft.Icons.NOTIFICATIONS_OUTLINED, PALETTE["brand_soft"], PALETTE["brand"]))
        unread_item = not item.get("read_at")
        nid = int(item.get("id"))
        created = str(item.get("created_at") or "").replace("T", " ")[:16]
        def on_tap(e, target=nid, is_unread=unread_item):
            if is_unread:
                mark_read(target)
        return ft.Container(
            content=ft.Row(
                [
                    icon_box(icon, bg=bg, fg=fg, size=46, radius=14),
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    text(item.get("title") or "إشعار", 14, weight=ft.FontWeight.W_800, expand=True),
                                    pill_badge("جديد", PALETTE["brand_soft"], PALETTE["brand_dark"]) if unread_item else ft.Container(),
                                ],
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            text(item.get("body") or "", 12, PALETTE["muted"]),
                            text(created, 10, PALETTE["muted"]),
                        ],
                        spacing=3,
                        expand=True,
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.START,
                spacing=11,
            ),
            bgcolor=PALETTE["surface"],
            border=ft.border.all(1, PALETTE["brand"] if unread_item else PALETTE["line"]),
            border_radius=17,
            padding=13,
            on_click=on_tap,
        )

    content.controls.append(
        hero_banner(
            "الإشعارات",
            "تابع تحديثات الطلبات والدفع والدعم",
            "مركز الإشعارات",
            "🔔",
            chips=[f"{len(items)} إشعار", f"{unread} غير مقروء"],
        )
    )
    content.controls.append(
        ft.Row(
            [
                primary_button("تعليم الكل كمقروء", lambda e: mark_read(None), ft.Icons.DONE_ALL if hasattr(ft.Icons, "DONE_ALL") else ft.Icons.CHECK, expand=True, disabled=unread == 0),
                outline_button("مسح المقروءة", clear_read, ft.Icons.DELETE_SWEEP if hasattr(ft.Icons, "DELETE_SWEEP") else ft.Icons.DELETE, expand=True),
            ],
            spacing=8,
        )
    )
    if not items:
        content.controls.append(empty_state(ft.Icons.NOTIFICATIONS_NONE if hasattr(ft.Icons, "NOTIFICATIONS_NONE") else ft.Icons.NOTIFICATIONS_OUTLINED, "لا توجد إشعارات بعد", "ستظهر هنا إشعارات الطلبات والدفع والدعم."))
    else:
        for item in items:
            content.controls.append(render_item(item))

    # Preferences
    pref_switches = {
        "enabled": ft.Switch(label="تشغيل الإشعارات", value=bool(prefs.get("enabled", True)), active_color=PALETTE["brand"]),
        "order_updates": ft.Switch(label="تحديثات الطلبات", value=bool(prefs.get("order_updates", True)), active_color=PALETTE["brand"]),
        "payment_updates": ft.Switch(label="تحديثات الدفع", value=bool(prefs.get("payment_updates", True)), active_color=PALETTE["brand"]),
        "support_updates": ft.Switch(label="رسائل الدعم", value=bool(prefs.get("support_updates", True)), active_color=PALETTE["brand"]),
        "quiet_hours_enabled": ft.Switch(label="ساعات الهدوء", value=bool(prefs.get("quiet_hours_enabled", False)), active_color=PALETTE["brand"]),
    }
    quiet_start = text_field("بداية الهدوء (0-23)", value=str(prefs.get("quiet_start", 22) or 22), keyboard_type=ft.KeyboardType.NUMBER)
    quiet_end = text_field("نهاية الهدوء (0-23)", value=str(prefs.get("quiet_end", 8) or 8), keyboard_type=ft.KeyboardType.NUMBER)
    tz_offset = text_field("فرق التوقيت بالدقائق", value=str(prefs.get("timezone_offset_minutes", 180) or 180), keyboard_type=ft.KeyboardType.NUMBER)

    def save_prefs(e=None):
        try:
            payload = {key: bool(sw.value) for key, sw in pref_switches.items()}
            payload["quiet_start"] = int(quiet_start.value or 22)
            payload["quiet_end"] = int(quiet_end.value or 8)
            payload["timezone_offset_minutes"] = int(tz_offset.value or 0)
            app.api.update_notification_preferences(payload)
            app.toast("تم حفظ إعدادات الإشعارات", success=True)
            app.refresh()
        except (ValueError, ApiError) as exc:
            app.toast(str(exc), error=True)

    content.controls.append(
        card(
            ft.Column(
                [
                    ft.Row([icon_box(ft.Icons.SETTINGS, bg=PALETTE["soft"], fg=PALETTE["ink"], size=44, radius=13), ft.Column([text("إعدادات الإشعارات", 15, weight=ft.FontWeight.W_800), text("تحكم في أنواع الإشعارات وساعات الهدوء", 11, PALETTE["muted"])], spacing=2)], spacing=10),
                    *pref_switches.values(),
                    ft.Row([ft.Container(quiet_start, expand=True), ft.Container(quiet_end, expand=True)], spacing=8),
                    tz_offset,
                    primary_button("حفظ الإعدادات", save_prefs, ft.Icons.SAVE, expand=True),
                ],
                spacing=9,
            ),
            padding=16,
        )
    )

    header = top_bar(app, "الإشعارات", f"{unread} غير مقروء", show_bell=False, actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["brand"], on_click=lambda e: app.refresh())])
    return ft.Column([header, ft.Container(content=ft.Column([content], scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)
