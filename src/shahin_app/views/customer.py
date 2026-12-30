from __future__ import annotations

import uuid

import flet as ft

from ..api import ApiError
from ..theme import (
    PALETTE, card, danger_button, empty_state, eyebrow, info_row, money, outline_button,
    primary_button, section_header, status_pill, text, text_field, title, top_bar,
)
from .common import order_breakdown, support_view, tracking_view
from .update_view import update_entry

TABS = ["home", "orders", "cart", "support", "profile"]
TAB_LABELS = ["الرئيسية", "طلباتي", "السلة", "الدعم", "حسابي"]
TAB_ICONS = [ft.Icons.HOME, ft.Icons.LIST_ALT, ft.Icons.SHOPPING_CART, ft.Icons.SUPPORT_AGENT, ft.Icons.PERSON]


def customer_shell(app) -> ft.Control:
    if app.customer_tab not in TABS:
        app.customer_tab = "home"
    index = TABS.index(app.customer_tab)

    def on_tab_change(e):
        app.customer_tab = TABS[int(e.control.selected_index)]
        app.refresh()

    builders = {
        "home": lambda: customer_home(app),
        "orders": lambda: customer_orders(app),
        "cart": lambda: customer_cart(app),
        "support": lambda: support_view(app, show_back=False),
        "profile": lambda: customer_profile(app),
    }
    content = builders[app.customer_tab]()
    nav = ft.NavigationBar(
        selected_index=index,
        bgcolor=PALETTE["surface"],
        indicator_color=PALETTE["brand_soft"],
        on_change=on_tab_change,
        destinations=[
            ft.NavigationBarDestination(icon=TAB_ICONS[i], label=TAB_LABELS[i]) for i in range(len(TABS))
        ],
    )
    return ft.Column([ft.Container(content=content, expand=True), nav], expand=True, spacing=0)


def cart_count(app) -> int:
    return sum(int(item.get("quantity") or 0) for item in app.cart)


def cart_subtotal(app) -> float:
    return sum(float(item.get("price") or 0) * int(item.get("quantity") or 0) for item in app.cart)


def _shop_card(app, shop: dict) -> ft.Control:
    def open_shop(e):
        app.selected_shop = shop
        app.push(lambda: shop_menu_view(app, shop))

    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Text(shop.get("icon") or "🏪", size=24),
                    width=54,
                    height=54,
                    bgcolor=PALETTE["brand_soft"],
                    border_radius=16,
                    alignment=ft.alignment.center,
                ),
                ft.Column(
                    [
                        text(shop.get("shop_name") or "متجر", 15, weight=ft.FontWeight.W_800),
                        text(shop.get("address") or "", 12, PALETTE["muted"], max_lines=1),
                        text(shop.get("category_name") or "متجر", 11, PALETTE["brand_dark"], weight=ft.FontWeight.W_700),
                    ],
                    spacing=2,
                    expand=True,
                ),
                ft.Icon(ft.Icons.ARROW_BACK, color=PALETTE["muted"], size=18),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        ),
        bgcolor=PALETTE["surface"],
        border=ft.border.all(1, PALETTE["line"]),
        border_radius=17,
        padding=13,
        on_click=open_shop,
    )


def customer_home(app) -> ft.Control:
    state = {"city": None, "category": None, "shops": []}

    city_dropdown = ft.Dropdown(label="المدينة", border_radius=14, filled=True, fill_color=PALETTE["soft"], text_size=13)
    category_row = ft.Row(spacing=7, scroll=ft.ScrollMode.AUTO)
    search_input = text_field("ابحث عن متجر", hint="اسم المتجر أو العنوان")
    shops_column = ft.Column(spacing=10)
    count_text = text("", 12, PALETTE["muted"])

    def render_shops():
        term = (search_input.value or "").strip().lower()
        items = [
            s for s in state["shops"]
            if not term or term in str(s.get("shop_name", "")).lower() or term in str(s.get("address", "")).lower()
        ]
        shops_column.controls.clear()
        count_text.value = f"{len(items)} متجر متاح"
        if not items:
            shops_column.controls.append(empty_state(ft.Icons.STORE, "لا توجد متاجر", "جرّب مدينة أو تصنيفاً آخر."))
        else:
            for shop in items:
                shops_column.controls.append(_shop_card(app, shop))
        app.page.update()

    def load_shops(e=None):
        if not state["city"]:
            return
        try:
            state["shops"] = app.api.shops(city_id=int(state["city"]), category_id=int(state["category"]) if state["category"] else None) or []
            render_shops()
        except ApiError as exc:
            shops_column.controls = [empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل المتاجر", exc.message)]
            app.page.update()

    def on_city(e):
        state["city"] = city_dropdown.value
        load_shops()

    def render_categories(categories: list[dict]):
        category_row.controls.clear()
        all_chip = ft.Container(
            content=text("الكل", 12, PALETTE["surface"] if not state["category"] else PALETTE["muted"], weight=ft.FontWeight.W_700),
            bgcolor=PALETTE["brand"] if not state["category"] else PALETTE["surface"],
            border=ft.border.all(1, PALETTE["brand"] if not state["category"] else PALETTE["line"]),
            border_radius=999,
            padding=ft.padding.symmetric(horizontal=13, vertical=8),
            on_click=lambda e: select_category(None),
        )
        category_row.controls.append(all_chip)
        for category in categories:
            category_id = str(category.get("id"))
            selected = state["category"] == category_id
            category_row.controls.append(
                ft.Container(
                    content=text(
                        f"{category.get('icon') or ''} {category.get('name') or ''}".strip(),
                        12,
                        PALETTE["surface"] if selected else PALETTE["muted"],
                        weight=ft.FontWeight.W_700,
                    ),
                    bgcolor=PALETTE["brand"] if selected else PALETTE["surface"],
                    border=ft.border.all(1, PALETTE["brand"] if selected else PALETTE["line"]),
                    border_radius=999,
                    padding=ft.padding.symmetric(horizontal=13, vertical=8),
                    on_click=lambda e, cid=category_id: select_category(cid),
                )
            )
        app.page.update()

    categories_cache = {"items": []}

    def select_category(cid):
        state["category"] = cid
        render_categories(categories_cache["items"])
        load_shops()

    try:
        cities = app.api.cities() or []
        city_dropdown.options = [ft.DropdownOption(key=str(c["id"]), text=c["name"]) for c in cities]
        if cities:
            city_dropdown.value = str(cities[0]["id"])
            state["city"] = city_dropdown.value
        city_dropdown.on_change = on_city
        categories_cache["items"] = app.api.categories() or []
        render_categories(categories_cache["items"])
        load_shops()
    except ApiError as exc:
        shops_column.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر الاتصال", exc.message))

    search_input.on_change = lambda e: render_shops()
    header = top_bar(app, "شاهين", "اطلب من أقرب المتاجر", show_back=False, actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["brand"], on_click=load_shops)])
    hero = ft.Container(
        content=ft.Column(
            [
                eyebrow("توصيل سريع وموثوق"),
                title("ماذا تشتهي اليوم؟", 20),
                text("تصفح المتاجر القريبة وأضف طلبك إلى السلة.", 12, "#dbe8ee"),
            ],
            spacing=3,
        ),
        bgcolor=PALETTE["ink"],
        border_radius=20,
        padding=18,
    )
    body = ft.Column(
        [
            header,
            ft.Container(
                content=ft.Column(
                    [
                        hero,
                        city_dropdown,
                        search_input,
                        category_row,
                        section_header("المتاجر القريبة", "", count_text),
                        shops_column,
                    ],
                    spacing=11,
                ),
                padding=14,
                expand=True,
            ),
        ],
        expand=True,
        spacing=0,
    )
    return ft.Column([ft.Container(content=ft.Column([body], expand=True, scroll=ft.ScrollMode.AUTO), expand=True)], expand=True)


def shop_menu_view(app, shop: dict) -> ft.Control:
    shop_id = int(shop["id"])
    content_column = ft.Column(spacing=12)
    cart_label = text("", 12, "#ffffff", weight=ft.FontWeight.W_700)

    def update_cart_bar():
        cart_label.value = f"السلة ({cart_count(app)}) • {money(cart_subtotal(app))}"

    def go_cart(e=None):
        app.history.clear()
        app.customer_tab = "cart"
        app.show(lambda: customer_shell(app))

    def add_product(product: dict):
        pid = int(product["id"])
        for item in app.cart:
            if int(item.get("id")) == pid and int(item.get("shopId")) == shop_id:
                item["quantity"] = int(item.get("quantity") or 0) + 1
                break
        else:
            app.cart.append(
                {
                    "id": pid,
                    "name": product.get("name"),
                    "price": float(product.get("price") or 0),
                    "shopId": shop_id,
                    "shopName": shop.get("shop_name") or shop.get("name") or "",
                    "quantity": 1,
                }
            )
        app.save_cart()
        update_cart_bar()
        app.toast(f"تمت إضافة {product.get('name')} إلى السلة", success=True)

    try:
        data = app.api.shop_products(shop_id) or {}
        categories = data.get("categories") or {}
        if not categories:
            content_column.controls.append(empty_state(ft.Icons.INVENTORY_2, "لا توجد منتجات", "هذا المتجر لم يضف منتجات بعد."))
        for category_name, products in categories.items():
            content_column.controls.append(section_header(str(category_name), f"{len(products)} منتج"))
            for product in products:
                p_card = card(
                    ft.Row(
                        [
                            ft.Container(
                                content=ft.Text("🍽️", size=22),
                                width=48,
                                height=48,
                                bgcolor=PALETTE["brand_soft"],
                                border_radius=14,
                                alignment=ft.alignment.center,
                            ),
                            ft.Column(
                                [
                                    text(product.get("name") or "", 14, weight=ft.FontWeight.W_800),
                                    text(money(product.get("price")), 13, PALETTE["brand"], weight=ft.FontWeight.W_800),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            primary_button("إضافة", lambda e, p=product: add_product(p), ft.Icons.ADD),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=10,
                    ),
                    padding=13,
                )
                content_column.controls.append(p_card)
    except ApiError as exc:
        content_column.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل المنتجات", exc.message))

    update_cart_bar()
    header = top_bar(app, shop.get("shop_name") or shop.get("name") or "المتجر", "قائمة المنتجات")
    bottom_bar = ft.Container(
        content=ft.Row(
            [
                ft.Column([text(shop.get("shop_name") or "", 12, "#ffffff", weight=ft.FontWeight.W_800), cart_label], spacing=0, expand=True),
                ft.FilledButton("عرض السلة", on_click=go_cart, bgcolor=PALETTE["brand"], color="#fff", height=42, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        ),
        bgcolor=PALETTE["ink"],
        padding=ft.padding.symmetric(horizontal=14, vertical=10),
    )
    return ft.Column(
        [
            header,
            ft.Container(content=ft.Column([content_column], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True),
            bottom_bar,
        ],
        expand=True,
        spacing=0,
    )


def customer_cart(app) -> ft.Control:
    content = ft.Column(spacing=12)
    address_input = text_field("العنوان التفصيلي", hint="الحي، الشارع، أقرب معلم")
    lat_input = text_field("خط العرض", keyboard_type=ft.KeyboardType.NUMBER)
    lng_input = text_field("خط الطول", keyboard_type=ft.KeyboardType.NUMBER)
    city_input = text_field("المدينة", hint="تحدد تلقائياً")
    quote_box = ft.Column(spacing=4)
    status_text = text("", 12, PALETTE["muted"])
    quote_state = {"data": None, "seq": 0}

    def open_shop_menu(shop_id: int, shop_name: str):
        app.selected_shop = {"id": shop_id, "shop_name": shop_name}
        app.push(lambda: shop_menu_view(app, {"id": shop_id, "shop_name": shop_name}))

    def render_items():
        content.controls.clear()
        if not app.cart:
            content.controls.append(
                empty_state(ft.Icons.SHOPPING_CART, "السلة فارغة", "تصفح المتاجر وأضف منتجاتك المفضلة.", action=primary_button("تصفح المتاجر", lambda e: (setattr(app, "customer_tab", "home"), app.refresh()), ft.Icons.STORE))
            )
            app.page.update()
            return
        shop_id = int(app.cart[0].get("shopId") or 0)
        shop_name = app.cart[0].get("shopName") or "المتجر"
        content.controls.append(section_header("سلة المشتريات", shop_name, outline_button("إضافة المزيد", lambda e: open_shop_menu(shop_id, shop_name), ft.Icons.ADD)))
        for idx, item in enumerate(list(app.cart)):
            def change_qty(e, i=idx, delta=0):
                app.cart[i]["quantity"] = int(app.cart[i].get("quantity") or 1) + delta
                if app.cart[i]["quantity"] <= 0:
                    app.cart.pop(i)
                app.save_cart()
                app.refresh()
            content.controls.append(
                card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    text(item.get("name") or "", 14, weight=ft.FontWeight.W_800, expand=True),
                                    text(money(float(item.get("price") or 0) * int(item.get("quantity") or 0)), 13, PALETTE["brand"], weight=ft.FontWeight.W_800),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.Row(
                                [
                                    ft.IconButton(icon=ft.Icons.REMOVE, on_click=lambda e, i=idx: change_qty(e, i, -1), icon_color=PALETTE["brand_dark"]),
                                    text(str(item.get("quantity") or 0), 14, weight=ft.FontWeight.W_800),
                                    ft.IconButton(icon=ft.Icons.ADD, on_click=lambda e, i=idx: change_qty(e, i, 1), icon_color=PALETTE["brand"]),
                                    ft.Container(expand=True),
                                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, on_click=lambda e, i=idx: change_qty(e, i, -(int(app.cart[i].get("quantity") or 1))), icon_color=PALETTE["danger"]),
                                ],
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        ],
                        spacing=4,
                    ),
                    padding=13,
                )
            )
        content.controls.append(address_input)
        content.controls.append(
            card(
                ft.Column(
                    [
                        text("موقع التسليم", 14, weight=ft.FontWeight.W_800),
                        text("يمكنك استخدام موقعك الحالي أو تحديد الإحداثيات من العنوان.", 12, PALETTE["muted"]),
                        ft.Row(
                            [
                                outline_button("تحديد موقعي", locate_me, ft.Icons.MY_LOCATION, expand=True),
                                outline_button("من العنوان", locate_from_address, ft.Icons.SEARCH, expand=True),
                            ],
                            spacing=8,
                        ),
                        ft.Row([ft.Container(lat_input, expand=True), ft.Container(lng_input, expand=True)], spacing=8),
                        city_input,
                        status_text,
                    ],
                    spacing=8,
                )
            )
        )
        content.controls.append(card(ft.Column([text("ملخص السعر", 14, weight=ft.FontWeight.W_800), quote_box], spacing=6)))
        content.controls.append(primary_button("تأكيد الطلب", submit_order, ft.Icons.CHECK_CIRCLE, expand=True))
        refresh_quote()
        app.page.update()

    def refresh_quote():
        quote_box.controls.clear()
        subtotal = cart_subtotal(app)
        quote_box.controls.append(info_row("المنتجات", money(subtotal)))
        quote = quote_state["data"]
        if quote:
            quote_box.controls.append(info_row("أجرة التوصيل", money(quote.get("delivery_fee"))))
            quote_box.controls.append(info_row("الوقت المتوقع", f"{quote.get('eta_minutes', 0)} دقيقة"))
            quote_box.controls.append(info_row("الإجمالي", money(quote.get("total")), bold=True))
        else:
            quote_box.controls.append(info_row("أجرة التوصيل", "تُحسب بعد تحديد الموقع"))
            quote_box.controls.append(info_row("الإجمالي المبدئي", money(subtotal), bold=True))
        app.page.update()

    def fetch_quote():
        if not app.cart:
            return
        try:
            lat = float((lat_input.value or "").strip())
            lng = float((lng_input.value or "").strip())
        except ValueError:
            status_text.value = "أدخل إحداثيات صالحة أو استخدم تحديد الموقع."
            app.page.update()
            return
        payload = {
            "shop_id": int(app.cart[0].get("shopId")),
            "items": [{"id": int(i["id"]), "quantity": int(i["quantity"])} for i in app.cart],
            "delivery_latitude": lat,
            "delivery_longitude": lng,
        }
        try:
            quote_state["data"] = app.api.quote(payload)
            status_text.value = "✅ تم حساب أجرة التوصيل"
        except ApiError as exc:
            quote_state["data"] = None
            status_text.value = exc.message
        refresh_quote()

    def locate_me(e):
        if app.geolocator is None:
            app.toast("خدمة تحديد الموقع غير متاحة في هذا البناء", error=True)
            return
        try:
            app.geolocator.request_permission()
            position = app.geolocator.get_current_position()
            lat_input.value = f"{position.latitude:.6f}"
            lng_input.value = f"{position.longitude:.6f}"
            status_text.value = "✅ تم تحديد موقعك"
            fetch_quote()
        except Exception as exc:
            status_text.value = "تعذر تحديد الموقع: " + str(exc)
            app.page.update()

    def locate_from_address(e):
        address = (address_input.value or "").strip()
        if not address:
            app.toast("أدخل العنوان أولاً", error=True)
            return
        status_text.value = "جاري تحديد العنوان..."
        app.page.update()
        try:
            result = app.api.geocode(address)
            lat_input.value = f"{result['latitude']:.6f}"
            lng_input.value = f"{result['longitude']:.6f}"
            if result.get("city"):
                city_input.value = result["city"]
            status_text.value = "✅ تم تحديد العنوان"
            fetch_quote()
        except ApiError as exc:
            status_text.value = exc.message
            app.page.update()

    def submit_order(e):
        if not app.cart:
            return
        address = (address_input.value or "").strip()
        if not address:
            app.toast("أدخل العنوان التفصيلي", error=True)
            return
        try:
            lat = float((lat_input.value or "").strip())
            lng = float((lng_input.value or "").strip())
        except ValueError:
            app.toast("حدد موقع التسليم أولاً", error=True)
            return
        try:
            result = app.api.create_order(
                {
                    "shop_id": int(app.cart[0].get("shopId")),
                    "items": [{"id": int(i["id"]), "quantity": int(i["quantity"])} for i in app.cart],
                    "address": address,
                    "delivery_latitude": lat,
                    "delivery_longitude": lng,
                    "city_name": (city_input.value or "").strip(),
                },
                str(uuid.uuid4()),
            )
            app.cart = []
            app.save_cart()
            app.push(lambda: order_success_view(app, result))
        except ApiError as exc:
            app.toast(exc.message, error=True)

    header = top_bar(app, "السلة", "راجع طلبك ثم أكد الطلب", show_back=False)
    render_items()
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def order_success_view(app, data: dict) -> ft.Control:
    order_id = int(data.get("order_id"))
    payment = data.get("payment") or {}
    upload_status = text("", 12, PALETTE["muted"])

    def go_orders(e=None):
        app.history.clear()
        app.customer_tab = "orders"
        app.show(lambda: customer_shell(app))

    def upload_receipt_file(file_obj):
        try:
            data_url = app.file_to_data_url(file_obj)
            app.api.upload_receipt(order_id, data_url)
            app.toast("تم رفع الإيصال بنجاح وإرساله للإدارة", success=True)
            go_orders()
        except Exception as exc:
            upload_status.value = str(exc)
            app.toast(str(exc), error=True)
            app.page.update()

    def choose_receipt(e):
        upload_status.value = "اختر صورة إيصال الدفع..."
        app.page.update()
        app.pick_image(upload_receipt_file)

    def copy_wallet(e):
        wallet = payment.get("wallet") or ""
        try:
            app.page.set_clipboard(wallet)
            app.toast("تم نسخ رقم المحفظة", success=True)
        except Exception:
            app.toast("تعذر النسخ", error=True)

    payment_controls: list[ft.Control] = []
    if payment.get("name") and payment.get("wallet"):
        payment_controls = [
            info_row("اسم المستلم", payment.get("name") or ""),
            info_row("رقم المحفظة", payment.get("wallet") or "", bold=True),
            outline_button("نسخ رقم المحفظة", copy_wallet, ft.Icons.COPY, expand=True),
            text(payment.get("instructions") or "", 12, PALETTE["brand_dark"]),
        ]
    body = ft.Column(
        [
            empty_state(ft.Icons.CHECK_CIRCLE, f"تم إنشاء الطلب #{order_id}", f"المبلغ الإجمالي: {money(data.get('total'))}"),
            card(ft.Column([text("الدفع عبر شام كاش", 15, weight=ft.FontWeight.W_800), *payment_controls], spacing=8)) if payment_controls else card(text("يرجى إرسال إثبات الدفع إلى الإدارة.", 13, PALETTE["muted"])),
            primary_button("رفع صورة إيصال الدفع", choose_receipt, ft.Icons.UPLOAD_FILE, expand=True),
            upload_status,
            text("بعد رفع الإيصال ستراجع الإدارة الطلب ويصل إلى المتجر.", 12, PALETTE["muted"], text_align=ft.TextAlign.CENTER),
            outline_button("عرض طلباتي", go_orders, ft.Icons.LIST_ALT, expand=True),
        ],
        spacing=12,
    )
    return ft.Column([top_bar(app, "تم إنشاء الطلب", f"طلب #{order_id}"), ft.Container(content=ft.Column([body], expand=True, scroll=ft.ScrollMode.AUTO), padding=16, expand=True)], expand=True, spacing=0)


def customer_orders(app) -> ft.Control:
    content = ft.Column(spacing=11)

    def open_tracking(order_id: int):
        app.push(lambda: tracking_view(app, order_id))

    def open_rate_dialog(order: dict):
        order_id = int(order["id"])
        shop_rating = ft.Dropdown(label="تقييم المتجر", value="5", options=[ft.DropdownOption(key=str(i), text=str(i)) for i in range(1, 6)], border_radius=14)
        rider_rating = ft.Dropdown(label="تقييم السائق", value="5", options=[ft.DropdownOption(key=str(i), text=str(i)) for i in range(1, 6)], border_radius=14)
        comment = text_field("ملاحظاتك", hint="شاركنا رأيك...")

        def close(e=None):
            app.close_dialog(dialog)

        def submit(e=None):
            try:
                app.api.rate_order(order_id, int(shop_rating.value), "shop", (comment.value or "").strip())
                app.api.rate_order(order_id, int(rider_rating.value), "rider", (comment.value or "").strip())
                close()
                app.toast("شكراً لتقييمك", success=True)
            except ApiError as exc:
                app.toast(exc.message, error=True)

        dialog = ft.AlertDialog(
            modal=True,
            title=title(f"تقييم الطلب #{order_id}", 16),
            content=ft.Column([shop_rating, rider_rating, comment], tight=True, spacing=10),
            actions=[ft.TextButton("إلغاء", on_click=close), ft.FilledButton("إرسال", bgcolor=PALETTE["brand"], color="#fff", on_click=submit)],
        )
        app.show_dialog(dialog)

    def reorder(order: dict):
        items = order.get("items") or []
        if isinstance(items, str):
            import json
            try:
                items = json.loads(items)
            except Exception:
                items = []
        if not items:
            app.toast("تفاصيل الطلب غير متاحة لإعادة الطلب", error=True)
            return
        app.cart = [
            {
                "id": int(i["id"]),
                "name": i.get("name"),
                "price": float(i.get("price") or 0),
                "shopId": int(order.get("shop_id")),
                "shopName": order.get("shop_name") or "",
                "quantity": int(i.get("quantity") or 1),
            }
            for i in items
        ]
        app.save_cart()
        app.customer_tab = "cart"
        app.refresh()

    try:
        orders = app.api.my_orders() or []
        if not orders:
            content.controls.append(empty_state(ft.Icons.LIST_ALT, "لا توجد طلبات", "ابدأ بتصفح المتاجر واطلب وجبتك المفضلة.", action=primary_button("تصفح المتاجر", lambda e: (setattr(app, "customer_tab", "home"), app.refresh()), ft.Icons.STORE)))
        for order in orders:
            status = order.get("status")
            actions = []
            if status in ("verifying", "pending"):
                actions.append(danger_button("إلغاء الطلب", lambda e, oid=int(order["id"]): app.confirm("إلغاء الطلب؟", "سيتم إلغاء الطلب نهائياً.", lambda: (app.api.cancel_order(oid), app.refresh())), ft.Icons.CANCEL, expand=True))
            if status in ("paid", "preparing", "ready_for_pickup", "delivering"):
                actions.append(outline_button("تتبع الطلب", lambda e, oid=int(order["id"]): open_tracking(oid), ft.Icons.LOCATION_ON, expand=True))
            if status == "completed":
                actions.append(primary_button("إعادة الطلب", lambda e, o=order: reorder(o), ft.Icons.REFRESH, expand=True))
                actions.append(outline_button("تقييم", lambda e, o=order: open_rate_dialog(o), ft.Icons.STAR, expand=True))
            content.controls.append(
                card(
                    ft.Column(
                        [
                            ft.Row([text(f"#{order.get('id')} — {order.get('shop_name')}", 14, weight=ft.FontWeight.W_800, expand=True), status_pill(status)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            order_breakdown(order),
                            ft.Row(actions, spacing=7) if actions else ft.Container(),
                        ],
                        spacing=9,
                    )
                )
            )
    except ApiError as exc:
        content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الطلبات", exc.message, action=primary_button("إعادة المحاولة", lambda e: app.refresh(), ft.Icons.REFRESH)))
    header = top_bar(app, "طلباتي", "تابع طلباتك وأعد طلبك المفضل", show_back=False, actions=[ft.IconButton(icon=ft.Icons.REFRESH, icon_color=PALETTE["brand"], on_click=lambda e: app.refresh())])
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)


def customer_profile(app) -> ft.Control:
    content = ft.Column(spacing=12)
    name_field = text_field("الاسم")
    phone_field = text_field("رقم الهاتف", keyboard_type=ft.KeyboardType.PHONE)

    def save(e=None):
        try:
            app.api.update_me((name_field.value or "").strip(), (phone_field.value or "").strip())
            app.toast("تم تحديث الملف الشخصي", success=True)
        except ApiError as exc:
            app.toast(exc.message, error=True)

    try:
        user = app.api.me()
        app.user = user
        orders = app.api.my_orders() or []
        completed = [o for o in orders if o.get("status") == "completed"]
        spent = sum(float(o.get("total_price") or 0) for o in completed)
        name_field.value = user.get("name") or ""
        phone_field.value = user.get("phone") or ""
        content.controls.extend(
            [
                card(
                    ft.Row(
                        [
                            ft.Container(content=text((user.get("name") or "ز")[:1], 24, "#ffffff", weight=ft.FontWeight.W_800), width=62, height=62, bgcolor=PALETTE["brand"], border_radius=19, alignment=ft.alignment.center),
                            ft.Column([title(user.get("name") or "زبون شاهين", 18), text({"customer": "زبون", "shop": "تاجر", "rider": "سائق", "admin": "إدارة"}.get(user.get("role"), "زبون"), 12, PALETTE["muted"])], spacing=2),
                        ],
                        spacing=12,
                    )
                ),
                ft.Row(
                    [
                        card(ft.Column([text(str(len(orders)), 20, PALETTE["brand"], weight=ft.FontWeight.W_800), text("إجمالي الطلبات", 11, PALETTE["muted"])], horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=14, expand=True),
                        card(ft.Column([text(money(spent), 16, PALETTE["brand"], weight=ft.FontWeight.W_800), text("إجمالي الإنفاق", 11, PALETTE["muted"])], horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=14, expand=True),
                    ],
                    spacing=10,
                ),
                card(ft.Column([text("المعلومات الشخصية", 15, weight=ft.FontWeight.W_800), name_field, phone_field, primary_button("حفظ التغييرات", save, ft.Icons.SAVE, expand=True)], spacing=10)),
                update_entry(app),
                outline_button("تسجيل الخروج", lambda e: app.confirm("تسجيل الخروج؟", "سيتم الخروج من حسابك على هذا الجهاز.", app.logout), ft.Icons.LOGOUT, expand=True),
            ]
        )
    except ApiError as exc:
        content.controls.append(empty_state(ft.Icons.ERROR_OUTLINE, "تعذر تحميل الحساب", exc.message))
    header = top_bar(app, "حسابي", "بياناتك الشخصية ونشاطك", show_back=False)
    return ft.Column([header, ft.Container(content=ft.Column([content], expand=True, scroll=ft.ScrollMode.AUTO), padding=14, expand=True)], expand=True, spacing=0)
