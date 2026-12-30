from __future__ import annotations

import base64

import flet as ft

from ..api import ApiError
from .update_view import update_entry
from ..theme import (
    col,
    PALETTE, card, danger_button, empty_state, hero_banner, icon_box, info_row, money, outline_button,
    primary_button, section_header, soft_box, stat_tile, status_pill, text, text_field, title, top_bar,
)

ADMIN_SECTIONS = [
    ("dashboard", "الرئيسية"),
    ("pending_orders", "مراجعة الطلبات"),
    ("approvals", "طلبات التسجيل"),
    ("shops", "المتاجر"),
    ("riders", "السائقين"),
    ("finance", "المالية"),
    ("refunds", "الاسترداد"),
    ("pricing", "التسعير والعمولة"),
    ("admins", "إدارة الأدمن"),
    ("ratings", "التقييمات"),
    ("reports", "الطلبات المكتملة"),
    ("cities", "المدن"),
    ("shop_categories", "فئات المتاجر"),
    ("support", "الدعم"),
]
ADMIN_META = {
    "dashboard": ("مركز إدارة شاهين", "راقب الطلبات والمالية والمستخدمين", "🦅"),
    "pending_orders": ("مراجعة طلبات الدفع", "تحقق من الإيصالات واعتمد الطلبات", "🧾"),
    "approvals": ("طلبات التسجيل", "راجع المتاجر والسائقين الجدد", "👤"),
    "shops": ("إدارة المتاجر", "الاعتماد، الفتح والإغلاق", "🏪"),
    "riders": ("إدارة السائقين", "الاعتماد والتعليق والحذف", "🛵"),
    "finance": ("المالية والمستحقات", "الإيرادات والعمولات والمستحقات", "💰"),
    "refunds": ("الاسترداد", "إلغاء الطلبات المدفوعة وصرف المبالغ", "↩️"),
    "pricing": ("التسعير والعمولة", "أجرة التوصيل ونسب عمولة المتجر والسائق", "⚙️"),
    "admins": ("إدارة الأدمن", "إضافة المشرفين وسحب الصلاحيات", "🛡️"),
    "ratings": ("التقييمات", "مراجعة تقييمات العملاء", "⭐"),
    "reports": ("الطلبات المكتملة", "تقارير الطلبات والعمولات", "📊"),
    "cities": ("المدن", "إدارة مدن الخدمة", "📍"),
    "shop_categories": ("فئات المتاجر", "إضافة وتعديل وحذف فئات المتاجر", "🏷️"),
    "support": ("الدعم الفني", "محادثات العملاء والمتاجر والسائقين", "💬"),
}



def admin_shell(app) -> ft.Control:
    keys = [item[0] for item in ADMIN_SECTIONS]
    if app.admin_section not in keys:
        app.admin_section = "dashboard"
    labels = dict(ADMIN_SECTIONS)
    selector = ft.Dropdown(
        label="القسم",
        value=app.admin_section,
        border_radius=14,
        filled=True,
        fill_color=PALETTE["soft"],
        text_size=13,
        options=[ft.DropdownOption(key=k, text=v) for k, v in ADMIN_SECTIONS],
    )

    def on_section(e):
        app.admin_section = selector.value or "dashboard"
        app.refresh()

    selector.on_change = on_section
    builders = {
        "dashboard": lambda: admin_dashboard(app),
        "pending_orders": lambda: admin_pending_orders(app),
        "approvals": lambda: admin_approvals(app),
        "shops": lambda: admin_shops(app),
        "riders": lambda: admin_riders(app),
        "finance": lambda: admin_finance(app),
        "refunds": lambda: admin_refunds(app),
        "pricing": lambda: admin_pricing(app),
        "admins": lambda: admin_admins(app),
        "ratings": lambda: admin_ratings(app),
        "reports": lambda: admin_reports(app),
        "cities": lambda: admin_cities(app),
        "shop_categories": lambda: admin_shop_categories(app),
        "support": lambda: admin_support_users(app),
    }
    controls = builders.get(app.admin_section, builders["dashboard"])()
    header = top_bar(
        app,
        "لوحة الإدارة",
        labels.get(app.admin_section, "مركز التحكم"),
        show_back=False,
        actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["teal"], on_click=lambda e: app.refresh())],
    )
    meta_title, meta_subtitle, meta_icon = ADMIN_META.get(app.admin_section, ADMIN_META["dashboard"])
    body = col(
        [
            hero_banner(meta_title, meta_subtitle, "لوحة الإدارة", meta_icon, chips=[labels.get(app.admin_section, "مركز التحكم")]),
            selector,
            *controls,
        ],
        spacing=11,
    )
    return col([header, ft.Container(content=col([body], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def admin_dashboard(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        stats = app.api.get("/api/admin/stats") or {}
        finance = app.api.get("/api/admin/finance") or {}
        pending_orders = app.api.get("/api/admin/orders/pending", params={"limit": 5}) or []
        pending_approvals = int(stats.get("pending_shops") or 0) + int(stats.get("pending_riders") or 0)
        controls.append(
            ft.Row(
                [
                    stat_tile("طلبات اليوم", str(stats.get("today_orders") or 0), ft.Icons.RECEIPT_LONG),
                    stat_tile("قيمة الطلبات اليوم", money(stats.get("today_revenue")), ft.Icons.TRENDING_UP if hasattr(ft.Icons, "TRENDING_UP") else ft.Icons.STAR, PALETTE["success"]),
                ],
                spacing=8,
            )
        )
        controls.append(
            ft.Row(
                [
                    stat_tile("إيراد المنصة", money(finance.get("total_platform_fees")), ft.Icons.ACCOUNT_BALANCE_WALLET, PALETTE["teal"]),
                    stat_tile("طلبات موافقة", str(pending_approvals), ft.Icons.PERSON_ADD, PALETTE["warning"]),
                ],
                spacing=8,
            )
        )
        if pending_approvals:
            controls.append(soft_box(ft.Row([ft.Icon(ft.Icons.PERSON_ADD, color=PALETTE["brand"]), text(f"{pending_approvals} طلب تسجيل بانتظار الموافقة", 13, PALETTE["brand_dark"], weight=ft.FontWeight.W_700, expand=True), outline_button("مراجعة", lambda e: set_section(app, "approvals"), ft.Icons.CHEVRON_LEFT if hasattr(ft.Icons, "CHEVRON_LEFT") else None)], vertical_alignment=ft.CrossAxisAlignment.CENTER), PALETTE["brand_soft"]))
        if pending_orders:
            controls.append(soft_box(ft.Row([ft.Icon(ft.Icons.RECEIPT_LONG, color=PALETTE["brand"]), text(f"{len(pending_orders)} طلب دفع بانتظار المراجعة", 13, PALETTE["brand_dark"], weight=ft.FontWeight.W_700, expand=True), outline_button("فتح", lambda e: set_section(app, "pending_orders"), ft.Icons.CHEVRON_LEFT if hasattr(ft.Icons, "CHEVRON_LEFT") else None)], vertical_alignment=ft.CrossAxisAlignment.CENTER), PALETTE["brand_soft"]))
        controls.append(
            card(
                col(
                    [
                        text("إجراءات سريعة", 15, weight=ft.FontWeight.W_800),
                        ft.Row(
                            [
                                outline_button("طلبات الدفع", lambda e: set_section(app, "pending_orders"), ft.Icons.RECEIPT_LONG, expand=True),
                                outline_button("المتاجر", lambda e: set_section(app, "shops"), ft.Icons.STORE, expand=True),
                            ],
                            spacing=7,
                        ),
                        ft.Row(
                            [
                                outline_button("السائقين", lambda e: set_section(app, "riders"), ft.Icons.TWO_WHEELER, expand=True),
                                outline_button("المالية", lambda e: set_section(app, "finance"), ft.Icons.ACCOUNT_BALANCE_WALLET, expand=True),
                            ],
                            spacing=7,
                        ),
                        update_entry(app),
                        outline_button("تسجيل الخروج", lambda e: app.confirm("تسجيل الخروج؟", "سيتم الخروج من حساب الإدارة.", app.logout), ft.Icons.LOGOUT, expand=True),
                    ],
                    spacing=8,
                )
            )
        )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل البيانات", exc.message))
    return controls


def set_section(app, section: str):
    app.admin_section = section
    app.refresh()


def _screenshot_dialog(app, order_id: int):
    try:
        raw, mime = app.api.get_bytes(f"/api/admin/orders/{order_id}/screenshot")
        encoded = base64.b64encode(raw).decode("ascii")
        dialog = ft.AlertDialog(
            modal=True,
            title=title(f"إيصال الطلب #{order_id}", 16),
            content=ft.Container(content=ft.Image(src_base64=encoded, fit=ft.ImageFit.CONTAIN, height=360), width=320),
            actions=[ft.TextButton("إغلاق", on_click=lambda e: app.close_dialog(dialog))],
        )
        app.show_dialog(dialog)
    except ApiError as exc:
        app.toast(exc.message, error=True)


def admin_pending_orders(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        orders = app.api.get("/api/admin/orders/pending", params={"limit": 50}) or []
        if not orders:
            controls.append(empty_state(ft.Icons.RECEIPT_LONG, "لا توجد طلبات بانتظار المراجعة", "كل طلبات الدفع تمت مراجعتها."))
        for order in orders:
            order_id = int(order["id"])
            def approve(e, oid=order_id):
                def do():
                    try:
                        app.api.post(f"/api/admin/orders/{oid}/approve", json={})
                        app.toast("تم اعتماد الدفع وإشعار المتجر", success=True)
                        app.refresh()
                    except ApiError as exc:
                        app.toast(exc.message, error=True)
                app.confirm("تأكيد استلام الدفع؟", "تأكد من وصول المبلغ إلى المحفظة قبل الاعتماد.", do)
            def reject(e, oid=order_id):
                def do():
                    try:
                        app.api.post(f"/api/admin/orders/{oid}/reject", json={})
                        app.toast("تم رفض الطلب", success=True)
                        app.refresh()
                    except ApiError as exc:
                        app.toast(exc.message, error=True)
                app.confirm("رفض الطلب؟", "سيتم إلغاء الطلب وإشعار الزبون.", do)
            controls.append(
                card(
                    col(
                        [
                            ft.Row([text(f"#{order_id} — {order.get('customer_name') or ''}", 14, weight=ft.FontWeight.W_800, expand=True), status_pill("pending")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            info_row("المتجر", order.get("shop_name") or ""),
                            info_row("المبلغ", money(order.get("total_price")), bold=True),
                            ft.Row(
                                [
                                    primary_button("تأكيد الدفع", approve, ft.Icons.CHECK, expand=True),
                                    outline_button("عرض الإيصال", lambda e, oid=order_id: _screenshot_dialog(app, oid), ft.Icons.VISIBILITY, expand=True),
                                ],
                                spacing=7,
                            ),
                            danger_button("رفض", reject, ft.Icons.CLOSE, expand=True),
                        ],
                        spacing=7,
                    )
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الطلبات", exc.message))
    return controls


def admin_approvals(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        users = app.api.get("/api/admin/pending") or []
        if not users:
            controls.append(empty_state(ft.Icons.PERSON_ADD, "لا توجد طلبات تسجيل معلقة", "جميع طلبات التسجيل تمت معالجتها."))
        for user in users:
            user_id = int(user["id"])
            role_label = "متجر" if user.get("role") == "shop" else "سائق"
            def approve(e, uid=user_id):
                try:
                    app.api.post("/api/admin/approve", json={"user_id": uid})
                    app.toast("تمت الموافقة على الحساب", success=True)
                    app.refresh()
                except ApiError as exc:
                    app.toast(exc.message, error=True)
            def reject(e, uid=user_id):
                app.confirm("رفض طلب التسجيل؟", "سيتم حذف طلب التسجيل نهائياً.", lambda: (_reject_user(app, uid)))
            controls.append(
                card(
                    col(
                        [
                            text(f"{user.get('name') or 'مستخدم'} ({role_label})", 14, weight=ft.FontWeight.W_800),
                            text(user.get("phone") or "", 12, PALETTE["muted"]),
                            ft.Row([primary_button("موافقة", approve, ft.Icons.CHECK, expand=True), danger_button("رفض وحذف", reject, ft.Icons.DELETE, expand=True)], spacing=7),
                        ],
                        spacing=7,
                    )
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الطلبات", exc.message))
    return controls


def _reject_user(app, user_id: int):
    try:
        app.api.post(f"/api/admin/users/{user_id}/reject", json={})
        app.toast("تم رفض طلب التسجيل", success=True)
        app.refresh()
    except ApiError as exc:
        app.toast(exc.message, error=True)


def admin_shops(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        shops = app.api.get("/api/admin/shops") or []
        if not shops:
            controls.append(empty_state(ft.Icons.STORE, "لا توجد متاجر", "لم يسجل أي متجر بعد."))
        for shop in shops:
            shop_id = int(shop["id"])
            owner_id = int(shop["owner_id"])
            approved = bool(shop.get("owner_approved"))
            def toggle_approval(e, uid=owner_id, val=not approved):
                try:
                    app.api.post(f"/api/admin/users/{uid}/set-approval", json={"is_approved": val})
                    app.toast("تم تحديث حالة الاعتماد", success=True)
                    app.refresh()
                except ApiError as exc:
                    app.toast(exc.message, error=True)
            def toggle_open(e, sid=shop_id):
                try:
                    app.api.post(f"/api/admin/shops/{sid}/toggle-open", json={})
                    app.refresh()
                except ApiError as exc:
                    app.toast(exc.message, error=True)
            def delete(e, sid=shop_id):
                app.confirm("حذف المتجر؟", "لا يمكن حذف متجر له سجل طلبات.", lambda: (_delete_shop(app, sid)))
            controls.append(
                card(
                    col(
                        [
                            ft.Row([text(shop.get("shop_name") or "", 14, weight=ft.FontWeight.W_800, expand=True), status_pill("completed" if approved else "pending")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            text(f"{shop.get('owner_name') or ''} • {shop.get('owner_phone') or ''}", 12, PALETTE["muted"]),
                            text(f"{shop.get('city_name') or ''} • {shop.get('address') or ''}", 12, PALETTE["muted"]),
                            ft.Row(
                                [
                                    outline_button("تعليق" if approved else "موافقة", toggle_approval, ft.Icons.CHECK if not approved else ft.Icons.PAUSE, expand=True),
                                    outline_button("إغلاق" if shop.get("is_open") else "فتح", toggle_open, ft.Icons.POWER_SETTINGS_NEW if hasattr(ft.Icons, "POWER_SETTINGS_NEW") else ft.Icons.LOCK, expand=True),
                                ],
                                spacing=7,
                            ),
                            danger_button("حذف", delete, ft.Icons.DELETE, expand=True),
                        ],
                        spacing=6,
                    )
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل المتاجر", exc.message))
    return controls


def _delete_shop(app, shop_id: int):
    try:
        app.api.delete(f"/api/admin/shops/{shop_id}")
        app.toast("تم حذف المتجر", success=True)
        app.refresh()
    except ApiError as exc:
        app.toast(exc.message, error=True)


def admin_riders(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        riders = app.api.get("/api/admin/riders") or []
        if not riders:
            controls.append(empty_state(ft.Icons.TWO_WHEELER, "لا يوجد سائقون", "لم يسجل أي سائق بعد."))
        for rider in riders:
            user_id = int(rider["id"])
            approved = bool(rider.get("is_approved"))
            def toggle_approval(e, uid=user_id, val=not approved):
                try:
                    app.api.post(f"/api/admin/users/{uid}/set-approval", json={"is_approved": val})
                    app.toast("تم تحديث حالة السائق", success=True)
                    app.refresh()
                except ApiError as exc:
                    app.toast(exc.message, error=True)
            def delete(e, uid=user_id):
                app.confirm("حذف السائق؟", "لا يمكن حذف سائق له سجل طلبات.", lambda: (_delete_rider(app, uid)))
            controls.append(
                card(
                    col(
                        [
                            ft.Row([text(rider.get("name") or "سائق", 14, weight=ft.FontWeight.W_800, expand=True), status_pill("completed" if approved else "pending")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            text(f"{rider.get('phone') or ''} • {rider.get('vehicle_type') or ''} {rider.get('vehicle_number') or ''}", 12, PALETTE["muted"]),
                            ft.Row([outline_button("تعليق" if approved else "موافقة", toggle_approval, ft.Icons.CHECK if not approved else ft.Icons.PAUSE, expand=True), danger_button("حذف", delete, ft.Icons.DELETE, expand=True)], spacing=7),
                        ],
                        spacing=6,
                    )
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل السائقين", exc.message))
    return controls


def _delete_rider(app, user_id: int):
    try:
        app.api.delete(f"/api/admin/riders/{user_id}")
        app.toast("تم حذف السائق", success=True)
        app.refresh()
    except ApiError as exc:
        app.toast(exc.message, error=True)


def admin_finance(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        data = app.api.get("/api/admin/finance") or {}
        payouts = app.api.get("/api/admin/payouts", params={"status": "pending"}) or []
        controls.append(
            card(
                col(
                    [
                        text("ملخص الأرباح والمدفوعات", 15, weight=ft.FontWeight.W_800),
                        info_row("إجمالي إيراد المنصة", money(data.get("total_platform_fees")), bold=True),
                        info_row("عمولات المتاجر", money(data.get("total_shop_commissions"))),
                        info_row("حصة المنصة من التوصيل", money(data.get("total_delivery_commissions"))),
                        info_row("مستحقات المتاجر المعلقة", money(data.get("pending_shop_payouts"))),
                        info_row("مستحقات السائقين المعلقة", money(data.get("pending_rider_payouts"))),
                        info_row("إجمالي المصروف", money(data.get("paid_payouts"))),
                    ],
                    spacing=6,
                )
            )
        )
        if not payouts:
            controls.append(empty_state(ft.Icons.WALLET, "لا توجد مستحقات معلقة", "جميع المستحقات تم صرفها."))
        else:
            controls.append(section_header("المستحقات بانتظار الصرف", f"{len(payouts)} مستحق"))
        for payout in payouts:
            payout_id = int(payout["id"])
            label = "متجر" if payout.get("transaction_type") == "shop_payout" else "سائق"
            def mark(e, pid=payout_id):
                def do():
                    try:
                        app.api.post(f"/api/admin/payouts/{pid}/mark-paid", json={})
                        app.toast("تم تحديد المستحق كمصروف", success=True)
                        app.refresh()
                    except ApiError as exc:
                        app.toast(exc.message, error=True)
                app.confirm("تأكيد الصرف؟", "لا يمكن التراجع عن هذه العملية.", do)
            controls.append(
                card(
                    col(
                        [
                            ft.Row([text(f"{label} #{payout.get('order_id')} — {payout.get('payee_name') or ''}", 14, weight=ft.FontWeight.W_800, expand=True), text(money(payout.get("amount")), 14, PALETTE["brand"], weight=ft.FontWeight.W_800)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            primary_button("تحديد كمصروف", mark, ft.Icons.CHECK, expand=True),
                        ],
                        spacing=7,
                    )
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل المالية", exc.message))
    return controls


def admin_refunds(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        orders = app.api.get("/api/admin/refunds/orders") or []
        pending = app.api.get("/api/admin/refunds", params={"status": "pending"}) or []
        controls.append(section_header("طلبات قابلة للاسترداد", f"{len(orders)} طلب"))
        if not orders:
            controls.append(empty_state(ft.Icons.ROTATE_LEFT if hasattr(ft.Icons, "ROTATE_LEFT") else ft.Icons.REFRESH, "لا توجد طلبات قابلة للاسترداد", ""))
        for order in orders:
            order_id = int(order["id"])
            def refund(e, oid=order_id):
                app.confirm("استرداد وإلغاء الطلب؟", "سيتم استرداد كامل المبلغ للعميل.", lambda: (_do_refund(app, oid)))
            controls.append(
                card(
                    col(
                        [
                            ft.Row([text(f"#{order_id} — {order.get('customer_name') or ''}", 14, weight=ft.FontWeight.W_800, expand=True), text(money(order.get("total_price")), 14, PALETTE["brand"], weight=ft.FontWeight.W_800)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            text(f"{order.get('shop_name') or ''} • {order.get('status') or ''}", 12, PALETTE["muted"]),
                            danger_button("استرداد وإلغاء الطلب", refund, ft.Icons.REFRESH, expand=True),
                        ],
                        spacing=6,
                    )
                )
            )
        controls.append(section_header("استردادات بانتظار الصرف", f"{len(pending)} استرداد"))
        if not pending:
            controls.append(empty_state(ft.Icons.CHECK_CIRCLE, "لا توجد استردادات معلقة", ""))
        for item in pending:
            refund_id = int(item["id"])
            def mark_paid(e, rid=refund_id):
                app.confirm("تأكيد صرف الاسترداد؟", "بعد التحويل الفعلي للعميل.", lambda: (_do_refund_paid(app, rid)))
            controls.append(
                card(
                    col(
                        [
                            ft.Row([text(f"طلب #{item.get('order_id')} — {item.get('customer_name') or ''}", 14, weight=ft.FontWeight.W_800, expand=True), text(money(item.get("amount")), 14, PALETTE["brand"], weight=ft.FontWeight.W_800)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            text(f"{item.get('customer_phone') or ''} • {item.get('cancel_reason') or ''}", 12, PALETTE["muted"]),
                            primary_button("تأكيد صرف الاسترداد", mark_paid, ft.Icons.CHECK, expand=True),
                        ],
                        spacing=6,
                    )
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الاستردادات", exc.message))
    return controls


def _do_refund(app, order_id: int):
    try:
        app.api.post(f"/api/admin/orders/{order_id}/refund", json={})
        app.toast("تم تسجيل طلب الاسترداد", success=True)
        app.refresh()
    except ApiError as exc:
        app.toast(exc.message, error=True)


def _do_refund_paid(app, refund_id: int):
    try:
        app.api.post(f"/api/admin/refunds/{refund_id}/mark-paid", json={})
        app.toast("تم تأكيد صرف الاسترداد", success=True)
        app.refresh()
    except ApiError as exc:
        app.toast(exc.message, error=True)


def admin_pricing(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        pricing = app.api.get("/api/admin/pricing") or {}
    except ApiError as exc:
        return [empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل التسعير", exc.message)]
    fields = {
        "price_per_km": text_field("سعر الكيلومتر", value=str(pricing.get("price_per_km") or 0), keyboard_type=ft.KeyboardType.NUMBER),
        "minimum_delivery_fee": text_field("الحد الأدنى للتوصيل", value=str(pricing.get("minimum_delivery_fee") or 0), keyboard_type=ft.KeyboardType.NUMBER),
        "shop_commission_rate": text_field("نسبة عمولة المتجر %", value=str(pricing.get("shop_commission_rate") or 0), keyboard_type=ft.KeyboardType.NUMBER),
        "rider_commission_rate": text_field("نسبة المنصة من التوصيل %", value=str(pricing.get("rider_commission_rate") or 0), keyboard_type=ft.KeyboardType.NUMBER),
        "max_shop_commission": text_field("سقف عمولة المتجر (فارغ = بلا سقف)", value="" if pricing.get("max_shop_commission") is None else str(pricing.get("max_shop_commission")), keyboard_type=ft.KeyboardType.NUMBER),
        "min_rider_fee": text_field("الحد الأدنى لربح السائق", value=str(pricing.get("min_rider_fee") or 0), keyboard_type=ft.KeyboardType.NUMBER),
    }
    message = text("", 12, PALETTE["muted"])
    def save(e=None):
        try:
            payload = {
                "price_per_km": float(fields["price_per_km"].value or 0),
                "minimum_delivery_fee": float(fields["minimum_delivery_fee"].value or 0),
                "shop_commission_rate": float(fields["shop_commission_rate"].value or 0),
                "rider_commission_rate": float(fields["rider_commission_rate"].value or 0),
                "max_shop_commission": None if not (fields["max_shop_commission"].value or "").strip() else float(fields["max_shop_commission"].value),
                "min_rider_fee": float(fields["min_rider_fee"].value or 0),
            }
            app.api.put("/api/admin/pricing", json=payload)
            message.value = "تم حفظ إعدادات التسعير والعمولة بنجاح"
            message.color = PALETTE["success"]
            app.toast("تم حفظ التسعير", success=True)
        except (ValueError, ApiError) as exc:
            message.value = str(exc)
            message.color = PALETTE["danger"]
        app.page.update()
    controls.append(card(col([text("تسعير التوصيل والعمولات", 15, weight=ft.FontWeight.W_800), text("الزبون يدفع قيمة المنتجات + أجرة التوصيل، والعمولة تُخصم داخلياً من المتجر والسائق.", 12, PALETTE["muted"]), *fields.values(), message, primary_button("حفظ التسعير", save, ft.Icons.SAVE, expand=True)], spacing=8)))
    return controls


def admin_admins(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    def open_add_dialog(e=None):
        tg_input = text_field("معرف Telegram الرقمي", hint="مثال: 123456789", keyboard_type=ft.KeyboardType.NUMBER)
        name_input = text_field("الاسم (اختياري)")
        phone_input = text_field("الهاتف (اختياري)")
        error_text = text("", 12, PALETTE["danger"])
        def close(ev=None):
            app.close_dialog(dialog)
        def submit(ev=None):
            tg_id = (tg_input.value or "").strip()
            if not tg_id.isdigit() or not (5 <= len(tg_id) <= 20):
                error_text.value = "أدخل معرف Telegram رقمياً صحيحاً"
                app.page.update()
                return
            try:
                result = app.api.post("/api/admin/admins", json={"telegram_id": tg_id, "name": (name_input.value or "").strip(), "phone": (phone_input.value or "").strip()})
                close()
                app.toast("تمت ترقية الحساب إلى أدمن" if result.get("promoted") else "تم إضافة الأدمن", success=True)
                app.refresh()
            except ApiError as exc:
                error_text.value = exc.message
                app.page.update()
        dialog = ft.AlertDialog(modal=True, title=title("إضافة أدمن جديد", 16), content=col([tg_input, name_input, phone_input, error_text], tight=True, spacing=8), actions=[ft.TextButton("إلغاء", on_click=close), ft.FilledButton("إضافة", bgcolor=PALETTE["brand"], color="#fff", on_click=submit)])
        app.show_dialog(dialog)
    controls.append(primary_button("إضافة أدمن", open_add_dialog, ft.Icons.PERSON_ADD, expand=True))
    try:
        admins = app.api.get("/api/admin/admins") or []
        for admin in admins:
            admin_id = int(admin["id"])
            primary = bool(admin.get("is_primary"))
            def remove(e, aid=admin_id):
                app.confirm("سحب صلاحية الأدمن؟", "سيعود الحساب إلى دور زبون.", lambda: (_remove_admin(app, aid)))
            controls.append(
                card(
                    col(
                        [
                            ft.Row([text(admin.get("name") or "أدمن", 14, weight=ft.FontWeight.W_800, expand=True), status_pill("completed" if primary else "paid")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            text(f"Telegram: {admin.get('telegram_id')}", 12, PALETTE["muted"]),
                            text(admin.get("phone") or "", 12, PALETTE["muted"]),
                            ft.Container() if primary else danger_button("سحب الصلاحية", remove, ft.Icons.PERSON_REMOVE if hasattr(ft.Icons, "PERSON_REMOVE") else ft.Icons.DELETE, expand=True),
                        ],
                        spacing=5,
                    )
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الأدمن", exc.message))
    return controls


def _remove_admin(app, admin_id: int):
    try:
        app.api.delete(f"/api/admin/admins/{admin_id}")
        app.toast("تم سحب صلاحية الأدمن", success=True)
        app.refresh()
    except ApiError as exc:
        app.toast(exc.message, error=True)


def admin_ratings(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        ratings = app.api.get("/api/admin/ratings") or []
        if not ratings:
            controls.append(empty_state(ft.Icons.STAR, "لا توجد تقييمات", ""))
        for rating in ratings:
            rating_id = int(rating["id"])
            def remove(e, rid=rating_id):
                app.confirm("حذف التقييم؟", "سيتم حذف التقييم نهائياً.", lambda: (_delete_rating(app, rid)))
            controls.append(card(col([text(f"طلب #{rating.get('order_id')} • ⭐ {rating.get('rating')}/5", 14, weight=ft.FontWeight.W_800), text(f"{rating.get('from_name')} قيّم {rating.get('to_name')}: {rating.get('comment') or ''}", 12, PALETTE["muted"]), danger_button("حذف التقييم", remove, ft.Icons.DELETE, expand=True)], spacing=6)))
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل التقييمات", exc.message))
    return controls


def _delete_rating(app, rating_id: int):
    try:
        app.api.delete(f"/api/admin/ratings/{rating_id}")
        app.refresh()
    except ApiError as exc:
        app.toast(exc.message, error=True)


def admin_reports(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        orders = app.api.get("/api/admin/completed-orders") or []
        if not orders:
            controls.append(empty_state(ft.Icons.BAR_CHART, "لا توجد طلبات مكتملة", ""))
        for order in orders[:100]:
            controls.append(
                card(
                    col(
                        [
                            ft.Row([text(f"#{order.get('id')} — {order.get('customer_name') or ''}", 14, weight=ft.FontWeight.W_800, expand=True), text(money(order.get("total_price")), 14, PALETTE["brand"], weight=ft.FontWeight.W_800)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            text(f"🏪 {order.get('shop_name') or ''} • 🛵 {order.get('rider_name') or '-'}", 12, PALETTE["muted"]),
                            info_row("عمولة المنصة", money(order.get("platform_commission"))),
                        ],
                        spacing=5,
                    )
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل التقارير", exc.message))
    return controls


def admin_cities(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    def open_add_dialog(e=None):
        name_input = text_field("اسم المدينة")
        error_text = text("", 12, PALETTE["danger"])
        def close(ev=None):
            app.close_dialog(dialog)
        def submit(ev=None):
            name = (name_input.value or "").strip()
            if not name:
                error_text.value = "اسم المدينة مطلوب"
                app.page.update()
                return
            try:
                app.api.post("/api/admin/cities", json={"name": name, "is_active": True})
                close()
                app.toast("تمت إضافة المدينة", success=True)
                app.refresh()
            except ApiError as exc:
                error_text.value = exc.message
                app.page.update()
        dialog = ft.AlertDialog(modal=True, title=title("إضافة مدينة", 16), content=col([name_input, error_text], tight=True, spacing=8), actions=[ft.TextButton("إلغاء", on_click=close), ft.FilledButton("حفظ", bgcolor=PALETTE["brand"], color="#fff", on_click=submit)])
        app.show_dialog(dialog)
    controls.append(primary_button("إضافة مدينة", open_add_dialog, ft.Icons.ADD, expand=True))
    try:
        cities = app.api.get("/api/admin/cities") or []
        for city in cities:
            city_id = int(city["id"])
            def delete(e, cid=city_id):
                app.confirm("حذف المدينة؟", "لا يمكن حذف مدينة مرتبطة بطلبات.", lambda: (_delete_city(app, cid)))
            controls.append(card(ft.Row([text(f"{city.get('name')} {'✅' if city.get('is_active') else '❌'}", 14, weight=ft.FontWeight.W_800, expand=True), danger_button("حذف", delete, ft.Icons.DELETE)], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=7)))
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل المدن", exc.message))
    return controls


def _delete_city(app, city_id: int):
    try:
        app.api.delete(f"/api/admin/cities/{city_id}")
        app.refresh()
    except ApiError as exc:
        app.toast(exc.message, error=True)


def admin_shop_categories(app) -> list[ft.Control]:
    controls: list[ft.Control] = []

    def open_dialog(category: dict | None = None):
        name_input = text_field("اسم الفئة", value=(category or {}).get("name") or "")
        icon_input = text_field("الأيقونة (رمز تعبيري)", value=(category or {}).get("icon") or "", hint="مثال: 🍔")
        error_text = text("", 12, PALETTE["danger"])

        def close(ev=None):
            app.close_dialog(dialog)

        def submit(ev=None):
            name = (name_input.value or "").strip()
            if not name:
                error_text.value = "اسم الفئة مطلوب"
                app.page.update()
                return
            payload = {"name": name, "icon": (icon_input.value or "").strip()}
            try:
                if category:
                    app.api.put(f"/api/admin/shop-categories/{category['id']}", json=payload)
                else:
                    app.api.post("/api/admin/shop-categories", json=payload)
                close()
                app.toast("تم حفظ الفئة", success=True)
                app.refresh()
            except ApiError as exc:
                error_text.value = exc.message
                app.page.update()

        dialog = ft.AlertDialog(
            modal=True,
            title=title("تعديل فئة المتاجر" if category else "إضافة فئة متاجر", 16),
            content=col([name_input, icon_input, error_text], tight=True, spacing=8),
            actions=[ft.TextButton("إلغاء", on_click=close), ft.FilledButton("حفظ", bgcolor=PALETTE["brand"], color="#fff", on_click=submit)],
        )
        app.show_dialog(dialog)

    def remove(category_id: int):
        def do():
            try:
                app.api.delete(f"/api/admin/shop-categories/{category_id}")
                app.toast("تم حذف الفئة", success=True)
                app.refresh()
            except ApiError as exc:
                app.toast(exc.message, error=True)
        app.confirm("حذف الفئة؟", "سيتم إلغاء ربط المتاجر المرتبطة بها بهذه الفئة.", do)

    controls.append(primary_button("إضافة فئة متاجر", lambda e: open_dialog(None), ft.Icons.ADD, expand=True))
    try:
        categories = app.api.get("/api/admin/shop-categories") or []
        if not categories:
            controls.append(empty_state(ft.Icons.CATEGORY if hasattr(ft.Icons, "CATEGORY") else ft.Icons.FOLDER, "لا توجد فئات متاجر", "أضف فئات مثل مطعم، سوبرماركت، صيدلية، مخبز."))
        for category in categories:
            cat_id = int(category["id"])
            controls.append(
                card(
                    ft.Row(
                        [
                            icon_box(emoji=category.get("icon") or "🏷️", bg=PALETTE["brand_soft"], fg=PALETTE["brand_dark"], size=44, radius=13),
                            text(category.get("name") or "", 14, weight=ft.FontWeight.W_800, expand=True),
                            outline_button("تعديل", lambda e, c=category: open_dialog(c), ft.Icons.EDIT, expand=False),
                            danger_button("حذف", lambda e, cid=cat_id: remove(cid), ft.Icons.DELETE, expand=False),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=7,
                    ),
                    padding=12,
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الفئات", exc.message))
    return controls


def admin_support_users(app) -> list[ft.Control]:
    controls: list[ft.Control] = []
    try:
        users = app.api.get("/api/admin/support/users") or []
        if not users:
            controls.append(empty_state(ft.Icons.SUPPORT_AGENT, "لا توجد محادثات دعم", ""))
        for user in users:
            user_id = int(user["id"])
            role_label = {"shop": "متجر", "rider": "سائق", "customer": "عميل", "admin": "إدارة"}.get(user.get("role"), "عميل")
            unread = int(user.get("unread_count") or 0)
            controls.append(
                card(
                    ft.Row(
                        [
                            col([text(f"{user.get('name') or 'مستخدم'} ({role_label})", 14, weight=ft.FontWeight.W_800), text(user.get("phone") or "", 12, PALETTE["muted"])], spacing=2, expand=True),
                            text(f"{unread} جديد", 11, PALETTE["danger"], weight=ft.FontWeight.W_700) if unread else ft.Container(),
                            ft.Icon(ft.Icons.CHEVRON_LEFT if hasattr(ft.Icons, "CHEVRON_LEFT") else ft.Icons.ARROW_BACK, color=PALETTE["muted"]),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8,
                    ),
                    padding=13,
                    on_click=lambda e, uid=user_id: app.push(lambda: admin_support_chat(app, uid)),
                )
            )
    except ApiError as exc:
        controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل المحادثات", exc.message))
    return controls


def admin_support_chat(app, user_id: int) -> ft.Control:
    messages_column = ft.Column(spacing=8, expand=True, scroll=ft.ScrollMode.AUTO, auto_scroll=True)
    message_input = text_field("ردك", hint="اكتب رداً...")
    title_text = text("محادثة الدعم", 16, weight=ft.FontWeight.W_800)

    def load(e=None):
        try:
            messages = app.api.get(f"/api/admin/support/messages/{user_id}") or []
            messages_column.controls.clear()
            if messages and messages[0].get("user_name"):
                title_text.value = f"{messages[0].get('user_name')} • {messages[0].get('user_role') or ''}"
            if not messages:
                messages_column.controls.append(empty_state(ft.Icons.SUPPORT_AGENT, "لا توجد رسائل بعد", "ابدأ الرد على المستخدم."))
            for item in messages:
                is_admin = bool(item.get("is_from_admin"))
                body = ft.Container(
                    content=ft.Column(
                        [
                            text("أنت" if is_admin else (item.get("user_name") or "المستخدم"), 10, "#d8eef2" if is_admin else PALETTE["muted"]),
                            text(item.get("message", ""), 14, "#ffffff" if is_admin else PALETTE["ink"]),
                        ],
                        spacing=2,
                        tight=True,
                    ),
                    bgcolor=PALETTE["teal"] if is_admin else "#ffffff",
                    border=ft.border.all(1, PALETTE["teal"] if is_admin else PALETTE["line"]),
                    border_radius=16,
                    padding=ft.padding.symmetric(horizontal=13, vertical=9),
                )
                messages_column.controls.append(ft.Row([body], alignment=ft.MainAxisAlignment.END if is_admin else ft.MainAxisAlignment.START))
        except ApiError as exc:
            messages_column.controls = [empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل المحادثة", exc.message)]
        try:
            app.page.update()
        except Exception:
            pass

    def send(e=None):
        message = (message_input.value or "").strip()
        if not message:
            return
        try:
            app.api.post(f"/api/admin/support/messages/{user_id}", json={"message": message})
            message_input.value = ""
            load()
        except ApiError as exc:
            app.toast(exc.message, error=True)

    input_row = ft.Container(content=ft.Row([ft.Container(content=message_input, expand=True), primary_button("إرسال", send, ft.Icons.SEND)], spacing=8), bgcolor=PALETTE["surface"], border=ft.border.only(top=ft.BorderSide(1, PALETTE["line"])), padding=ft.padding.symmetric(horizontal=12, vertical=8))
    load()
    header = top_bar(app, "محادثة الدعم", "الرد على المستخدم", actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["teal"], on_click=load)])
    return ft.Column(
        [
            header,
            ft.Container(content=messages_column, expand=True, bgcolor="#eaf1f4", padding=12),
            input_row,
        ],
        expand=True,
        spacing=0,
    )
