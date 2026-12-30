from __future__ import annotations

import flet as ft

from ..api import ApiError
from ..theme import (
    PALETTE, card, danger_button, empty_state, hero_banner, info_row, money, outline_button,
    primary_button, section_header, stat_tile, status_pill, text, text_field, title, top_bar,
)
from .common import order_breakdown, support_view
from .update_view import update_entry

SHOP_TABS = ["overview", "orders", "products", "categories", "settings"]
SHOP_LABELS = ["نظرة عامة", "الطلبات", "المنتجات", "التصنيفات", "الإعدادات"]
SHOP_ICONS = [ft.Icons.LAYOUT_DASHBOARD if hasattr(ft.Icons, "LAYOUT_DASHBOARD") else ft.Icons.HOME, ft.Icons.RECEIPT_LONG, ft.Icons.INVENTORY_2, ft.Icons.FOLDER, ft.Icons.SETTINGS]


def shop_shell(app) -> ft.Control:
    if app.shop_tab not in SHOP_TABS:
        app.shop_tab = "overview"
    index = SHOP_TABS.index(app.shop_tab)

    def on_tab_change(e):
        app.shop_tab = SHOP_TABS[int(e.control.selected_index)]
        app.refresh()

    builders = {
        "overview": lambda: shop_overview(app),
        "orders": lambda: shop_orders(app),
        "products": lambda: shop_products(app),
        "categories": lambda: shop_categories(app),
        "settings": lambda: shop_settings(app),
    }
    content = builders[app.shop_tab]()
    nav = ft.NavigationBar(
        selected_index=index,
        bgcolor=PALETTE["surface"],
        indicator_color=PALETTE["brand_soft"],
        on_change=on_tab_change,
        destinations=[ft.NavigationBarDestination(icon=SHOP_ICONS[i], label=SHOP_LABELS[i]) for i in range(len(SHOP_TABS))],
    )
    return ft.Column([ft.Container(content=content, expand=True), nav], expand=True, spacing=0)


def _shop_net_preview(order: dict) -> float:
    if order.get("shop_net") is not None and order.get("status") == "completed":
        return float(order.get("shop_net") or 0)
    return max(0.0, float(order.get("subtotal") or 0) - float(order.get("quoted_shop_commission") or 0))


def shop_overview(app) -> ft.Control:
    content = ft.Column(spacing=11)
    try:
        stats = app.api.shop_stats() or {}
        profile = app.api.shop_profile() or {}
        orders = app.api.shop_orders(False) or []
        content.controls.append(hero_banner(profile.get("shop_name") or "متجري", "مفتوح للطلبات" if profile.get("is_open", True) else "مغلق مؤقتاً", "لوحة المتجر", "🏪", chips=["نظرة شاملة", "مفتوح" if profile.get("is_open", True) else "مغلق"]))
        content.controls.append(
            ft.Row(
                [
                    stat_tile("طلبات اليوم", str(stats.get("today_orders") or 0), ft.Icons.RECEIPT_LONG),
                    stat_tile("صافي إيرادات اليوم", money(stats.get("today_revenue")), ft.Icons.WALLET, PALETTE["success"]),
                    stat_tile("طلبات نشطة", str(stats.get("active_orders") or 0), ft.Icons.SCHEDULE if hasattr(ft.Icons, "SCHEDULE") else ft.Icons.REFRESH, PALETTE["teal"]),
                ],
                spacing=8,
            )
        )
        if orders:
            content.controls.append(section_header("آخر الطلبات النشطة", f"{len(orders)} طلب"))
            for order in orders[:5]:
                content.controls.append(
                    card(
                        ft.Row(
                            [
                                ft.Column([text(f"#{order.get('id')} — {order.get('customer_name') or 'عميل'}", 13, weight=ft.FontWeight.W_800), text(money(order.get("total_price")), 12, PALETTE["muted"])], spacing=2, expand=True),
                                status_pill(order.get("status")),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        )
                    )
                )
        else:
            content.controls.append(empty_state(ft.Icons.INBOX if hasattr(ft.Icons, "INBOX") else ft.Icons.RECEIPT_LONG, "لا توجد طلبات نشطة", "ستظهر الطلبات الجديدة هنا فور تأكيد الدفع."))
        content.controls.append(outline_button("تحديث", lambda e: app.refresh(), ft.Icons.REFRESH, expand=True))
    except ApiError as exc:
        content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل البيانات", exc.message))
    header = top_bar(app, "لوحة المتجر", "نظرة عامة", show_back=False, actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["brand"], on_click=lambda e: app.refresh())])
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def shop_orders(app) -> ft.Control:
    content = ft.Column(spacing=10)
    orders_container = ft.Column(spacing=10)
    archived_state = {"value": False}

    def change_status(order_id: int, status: str):
        try:
            app.api.shop_order_status(order_id, status)
            app.toast("تم تحديث حالة الطلب", success=True)
            app.refresh()
        except ApiError as exc:
            app.toast(exc.message, error=True)

    def open_pickup_dialog(order_id: int):
        code_input = text_field("كود الاستلام", hint="4 أرقام", keyboard_type=ft.KeyboardType.NUMBER, max_length=4)
        error_text = text("", 12, PALETTE["danger"])
        def close(e=None):
            app.close_dialog(dialog)
        def submit(e=None):
            code = (code_input.value or "").strip()
            if len(code) != 4 or not code.isdigit():
                error_text.value = "أدخل الكود المكوّن من 4 أرقام"
                app.page.update()
                return
            try:
                app.api.shop_verify_pickup(order_id, code)
                close()
                app.toast("تم تأكيد استلام السائق", success=True)
                app.refresh()
            except ApiError as exc:
                error_text.value = exc.message
                app.page.update()
        dialog = ft.AlertDialog(
            modal=True,
            title=title("تأكيد استلام السائق", 16),
            content=ft.Column([text("أدخل كود الاستلام الذي أرسله لك بوت شاهين.", 12, PALETTE["muted"]), code_input, error_text], tight=True, spacing=8),
            actions=[ft.TextButton("إلغاء", on_click=close), ft.FilledButton("تأكيد", bgcolor=PALETTE["brand"], color="#fff", on_click=submit)],
        )
        app.show_dialog(dialog)

    def render_orders():
        orders_container.controls.clear()
        try:
            orders = app.api.shop_orders(archived_state["value"]) or []
        except ApiError as exc:
            orders_container.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الطلبات", exc.message))
            app.page.update()
            return
        if not orders:
            orders_container.controls.append(empty_state(ft.Icons.RECEIPT_LONG, "لا توجد طلبات", "لا توجد طلبات في هذا القسم حالياً."))
        for order in orders:
            order_id = int(order["id"])
            status = order.get("status")
            actions: list[ft.Control] = []
            if not archived_state["value"]:
                if status == "paid":
                    actions.append(primary_button("قبول وبدء التحضير", lambda e, oid=order_id: change_status(oid, "preparing"), ft.Icons.CHEF_HAT if hasattr(ft.Icons, "CHEF_HAT") else ft.Icons.RESTAURANT, expand=True))
                if status == "preparing":
                    actions.append(primary_button("جاهز للتوصيل", lambda e, oid=order_id: change_status(oid, "ready_for_pickup"), ft.Icons.INVENTORY_2, expand=True))
                if status == "delivering" and not order.get("pickup_verified"):
                    actions.append(primary_button("تأكيد استلام السائق", lambda e, oid=order_id: open_pickup_dialog(oid), ft.Icons.SHIELD if hasattr(ft.Icons, "SHIELD") else ft.Icons.VERIFIED, expand=True))
            phone = order.get("customer_phone") or ""
            rider_phone = order.get("rider_phone") or ""
            contact_buttons = []
            if phone:
                contact_buttons.append(outline_button("اتصال بالعميل", lambda e, p=phone: app.page.launch_url(f"tel:{p}"), ft.Icons.PHONE, expand=True))
            if rider_phone:
                contact_buttons.append(outline_button("اتصال بالسائق", lambda e, p=rider_phone: app.page.launch_url(f"tel:{p}"), ft.Icons.PHONE, expand=True))
            orders_container.controls.append(
                card(
                    ft.Column(
                        [
                            ft.Row([text(f"#{order_id} — {order.get('customer_name') or 'عميل'}", 14, weight=ft.FontWeight.W_800, expand=True), status_pill(status)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            order_breakdown(order),
                            info_row("صافي مستحقك", money(_shop_net_preview(order)), bold=True),
                            text(order.get("address") or "", 12, PALETTE["muted"]),
                            ft.Row(contact_buttons, spacing=7) if contact_buttons else ft.Container(),
                            ft.Row(actions, spacing=7) if actions else ft.Container(),
                        ],
                        spacing=7,
                    )
                )
            )
        app.page.update()

    tabs = ft.Row(
        [
            outline_button("النشطة", lambda e: switch_tab(False), ft.Icons.RECEIPT_LONG, expand=True),
            outline_button("المؤرشفة", lambda e: switch_tab(True), ft.Icons.HISTORY, expand=True),
        ],
        spacing=8,
    )
    def switch_tab(value: bool):
        archived_state["value"] = value
        render_orders()

    content.controls.append(hero_banner("إدارة الطلبات", "تابع الطلبات وحدّث حالتها وأكد استلام السائق", "طلبات المتجر", "📦", chips=["نشطة", "مؤرشفة"]))
    content.controls.append(tabs)
    content.controls.append(orders_container)
    render_orders()
    header = top_bar(app, "الطلبات", "إدارة طلبات المتجر", show_back=False, actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["brand"], on_click=lambda e: render_orders())])
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def shop_products(app) -> ft.Control:
    content = ft.Column(spacing=10)
    categories_state = {"items": []}

    def open_product_dialog(product: dict | None = None):
        name_input = text_field("اسم المنتج", value=(product or {}).get("name") or "")
        price_input = text_field("السعر", value=str((product or {}).get("price") or ""), keyboard_type=ft.KeyboardType.NUMBER)
        image_input = text_field("رابط الصورة (اختياري)", value=(product or {}).get("image_url") or "")
        category_dropdown = ft.Dropdown(
            label="التصنيف",
            border_radius=14,
            filled=True,
            fill_color=PALETTE["soft"],
            options=[ft.DropdownOption(key="", text="بدون تصنيف")] + [ft.DropdownOption(key=str(c["id"]), text=c["name"]) for c in categories_state["items"]],
            value=str((product or {}).get("category_id") or ""),
        )
        error_text = text("", 12, PALETTE["danger"])
        def close(e=None):
            app.close_dialog(dialog)
        def submit(e=None):
            name = (name_input.value or "").strip()
            try:
                price = float((price_input.value or "").strip())
            except ValueError:
                error_text.value = "أدخل سعراً صحيحاً"
                app.page.update()
                return
            if not name:
                error_text.value = "اسم المنتج مطلوب"
                app.page.update()
                return
            payload = {
                "name": name,
                "price": price,
                "category_id": int(category_dropdown.value) if category_dropdown.value else None,
                "image": (image_input.value or "").strip() or None,
                "options": None,
            }
            try:
                if product:
                    app.api.put(f"/api/shop/products/{product['id']}", json=payload)
                else:
                    app.api.post("/api/shop/products", json=payload)
                close()
                app.toast("تم حفظ المنتج", success=True)
                app.refresh()
            except ApiError as exc:
                error_text.value = exc.message
                app.page.update()
        dialog = ft.AlertDialog(
            modal=True,
            title=title("تعديل المنتج" if product else "إضافة منتج", 16),
            content=ft.Column([name_input, price_input, category_dropdown, image_input, error_text], tight=True, spacing=8, scroll=ft.ScrollMode.AUTO),
            actions=[ft.TextButton("إلغاء", on_click=close), ft.FilledButton("حفظ", bgcolor=PALETTE["brand"], color="#fff", on_click=submit)],
        )
        app.show_dialog(dialog)

    def delete_product(product_id: int):
        app.confirm("حذف المنتج؟", "سيتم حذف المنتج نهائياً.", lambda: (_delete_product(app, product_id)))

    try:
        products = app.api.get("/api/shop/products") or []
        categories_state["items"] = app.api.shop_categories() or []
        content.controls.append(hero_banner("كتالوج المنتجات", f"{len(products)} منتج في {len(categories_state['items'])} تصنيف", "المنتجات", "🍽️", chips=["إدارة المنتجات"]))
        content.controls.append(primary_button("إضافة منتج", lambda e: open_product_dialog(None), ft.Icons.ADD, expand=True))
        if not products:
            content.controls.append(empty_state(ft.Icons.INVENTORY_2, "لا توجد منتجات", "أضف منتجك الأول ليبدأ العملاء بالطلب."))
        for product in products:
            content.controls.append(
                card(
                    ft.Column(
                        [
                            ft.Row([text(product.get("name") or "", 14, weight=ft.FontWeight.W_800, expand=True), text(money(product.get("price")), 13, PALETTE["brand"], weight=ft.FontWeight.W_800)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            ft.Row(
                                [
                                    outline_button("تعديل", lambda e, p=product: open_product_dialog(p), ft.Icons.EDIT, expand=True),
                                    danger_button("حذف", lambda e, pid=int(product["id"]): delete_product(pid), ft.Icons.DELETE, expand=True),
                                ],
                                spacing=7,
                            ),
                        ],
                        spacing=7,
                    )
                )
            )
    except ApiError as exc:
        content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل المنتجات", exc.message))
    header = top_bar(app, "المنتجات", "كتالوج المتجر", show_back=False, actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["brand"], on_click=lambda e: app.refresh())])
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def _delete_product(app, product_id: int):
    try:
        app.api.delete(f"/api/shop/products/{product_id}")
        app.toast("تم حذف المنتج", success=True)
        app.refresh()
    except ApiError as exc:
        app.toast(exc.message, error=True)


def shop_categories(app) -> ft.Control:
    content = ft.Column(spacing=10)

    def open_category_dialog(category: dict | None = None):
        name_input = text_field("اسم التصنيف", value=(category or {}).get("name") or "")
        order_input = text_field("ترتيب العرض", value=str((category or {}).get("display_order") or 0), keyboard_type=ft.KeyboardType.NUMBER)
        error_text = text("", 12, PALETTE["danger"])
        def close(e=None):
            app.close_dialog(dialog)
        def submit(e=None):
            name = (name_input.value or "").strip()
            if not name:
                error_text.value = "اسم التصنيف مطلوب"
                app.page.update()
                return
            try:
                order = int((order_input.value or "0").strip() or 0)
            except ValueError:
                order = 0
            try:
                if category:
                    app.api.put(f"/api/shop/product-categories/{category['id']}", json={"name": name, "display_order": order})
                else:
                    app.api.post("/api/shop/product-categories", json={"name": name, "display_order": order})
                close()
                app.toast("تم حفظ التصنيف", success=True)
                app.refresh()
            except ApiError as exc:
                error_text.value = exc.message
                app.page.update()
        dialog = ft.AlertDialog(
            modal=True,
            title=title("تعديل التصنيف" if category else "إضافة تصنيف", 16),
            content=ft.Column([name_input, order_input, error_text], tight=True, spacing=8),
            actions=[ft.TextButton("إلغاء", on_click=close), ft.FilledButton("حفظ", bgcolor=PALETTE["brand"], color="#fff", on_click=submit)],
        )
        app.show_dialog(dialog)

    def delete_category(category_id: int):
        def do():
            try:
                app.api.delete(f"/api/shop/product-categories/{category_id}")
                app.toast("تم حذف التصنيف", success=True)
                app.refresh()
            except ApiError as exc:
                app.toast(exc.message, error=True)
        app.confirm("حذف التصنيف؟", "ستبقى المنتجات بدون تصنيف.", do)

    try:
        categories = app.api.shop_categories() or []
        content.controls.append(hero_banner("تصنيفات المنتجات", f"{len(categories)} تصنيف لتنظيم الكتالوج", "التصنيفات", "📂", chips=["تنظيم المنتجات"]))
        content.controls.append(primary_button("إضافة تصنيف", lambda e: open_category_dialog(None), ft.Icons.ADD, expand=True))
        if not categories:
            content.controls.append(empty_state(ft.Icons.FOLDER, "لا توجد تصنيفات", "أنشئ تصنيفات لتنظيم منتجاتك."))
        for category in categories:
            content.controls.append(
                card(
                    ft.Column(
                        [
                            text(category.get("name") or "", 14, weight=ft.FontWeight.W_800),
                            text(f"ترتيب العرض: {category.get('display_order') or 0}", 12, PALETTE["muted"]),
                            ft.Row(
                                [
                                    outline_button("تعديل", lambda e, c=category: open_category_dialog(c), ft.Icons.EDIT, expand=True),
                                    danger_button("حذف", lambda e, cid=int(category["id"]): delete_category(cid), ft.Icons.DELETE, expand=True),
                                ],
                                spacing=7,
                            ),
                        ],
                        spacing=6,
                    )
                )
            )
    except ApiError as exc:
        content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل التصنيفات", exc.message))
    header = top_bar(app, "التصنيفات", "تنظيم المنتجات", show_back=False, actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["brand"], on_click=lambda e: app.refresh())])
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def shop_settings(app) -> ft.Control:
    content = ft.Column(spacing=11)
    status_text = text("", 12, PALETTE["muted"])
    try:
        profile = app.api.shop_profile() or {}
        is_open = profile.get("is_open", True)
        has_location = bool(profile.get("latitude") and profile.get("longitude"))
        def toggle_open(e):
            try:
                result = app.api.shop_toggle_open()
                app.toast("تم فتح المتجر" if result.get("is_open") else "تم إغلاق المتجر", success=True)
                app.refresh()
            except ApiError as exc:
                app.toast(exc.message, error=True)
        def update_location(e):
            if app.geolocator is None:
                app.toast("خدمة تحديد الموقع غير متاحة في هذا البناء", error=True)
                return
            try:
                app.geolocator.request_permission()
                position = app.geolocator.get_current_position()
                app.api.shop_location(position.latitude, position.longitude)
                status_text.value = "✅ تم تحديث موقع المتجر"
                app.toast("تم تحديث موقع المتجر", success=True)
                app.refresh()
            except Exception as exc:
                status_text.value = f"تعذر تحديد الموقع: {exc}"
                app.page.update()
        content.controls.extend(
            [
                hero_banner(profile.get("shop_name") or "متجري", "مفتوح للطلبات" if is_open else "مغلق مؤقتاً", "إعدادات المتجر", "⚙️", chips=["بيانات المتجر", "الموقع"]),
                card(ft.Column([text("بيانات المتجر", 15, weight=ft.FontWeight.W_800), info_row("اسم المتجر", profile.get("shop_name") or "—"), info_row("الهاتف", profile.get("phone") or "غير محدد"), info_row("العنوان", profile.get("address") or "غير محدد"), info_row("الحالة", "مفتوح" if is_open else "مغلق")], spacing=7)),
                card(ft.Column([text("موقع المتجر", 15, weight=ft.FontWeight.W_800), text("✅ الموقع محدد" if has_location else "❌ الموقع غير محدد", 12, PALETTE["success"] if has_location else PALETTE["warning"]), outline_button("تحديث موقع المتجر", update_location, ft.Icons.MY_LOCATION, expand=True), status_text], spacing=7)),
                outline_button("إغلاق المتجر مؤقتاً" if is_open else "فتح المتجر للطلبات", toggle_open, ft.Icons.POWER_SETTINGS_NEW if hasattr(ft.Icons, "POWER_SETTINGS_NEW") else ft.Icons.PLAY_ARROW, expand=True),
                outline_button("الدعم الفني", lambda e: app.push(lambda: support_view(app)), ft.Icons.SUPPORT_AGENT, expand=True),
                update_entry(app),
                danger_button("تسجيل الخروج", lambda e: app.confirm("تسجيل الخروج؟", "سيتم الخروج من حسابك على هذا الجهاز.", app.logout), ft.Icons.LOGOUT, expand=True),
            ]
        )
    except ApiError as exc:
        content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الإعدادات", exc.message))
    header = top_bar(app, "إعدادات المتجر", "بيانات ومكان المتجر", show_back=False)
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)
