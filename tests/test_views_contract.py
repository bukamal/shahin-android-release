from __future__ import annotations


from shahin_app.app import ShahinApp
from shahin_app.views import admin, customer, rider, shop
from shahin_app.views.auth import login_view, pending_view
from shahin_app.views.common import support_view, tracking_view
from shahin_app.views.update_view import update_entry, update_view
from shahin_app.views.notifications_view import notification_bell, notification_center


class FakeStorage:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value):
        self.data[key] = value
        return True

    def remove(self, key):
        self.data.pop(key, None)
        return True


class FakePage:
    def __init__(self):
        self.overlay = []
        self.controls = []
        self.client_storage = FakeStorage()
        self.title = ""
        self.rtl = False
        self.bgcolor = ""
        self.padding = 0
        self.spacing = 0

    def add(self, *controls):
        self.controls.extend(controls)

    def update(self):
        pass

    def open(self, control):
        pass

    def close(self, control):
        pass

    def launch_url(self, url):
        pass

    def run_task(self, handler, *args):
        pass


class FakeAPI:
    def __init__(self):
        self.token = None
        self.get_calls = []
        self.post_calls = []

    def set_token(self, token):
        self.token = token

    def me(self):
        return {"id": 1, "telegram_id": "1", "role": "customer", "name": "زبون", "phone": "", "is_approved": True}

    def cities(self):
        return [{"id": 1, "name": "دمشق"}]

    def categories(self):
        return [{"id": 1, "name": "مطعم", "icon": "🍔"}]

    def shops(self, **kwargs):
        return [{"id": 1, "shop_name": "مطعم الشام", "address": "دمشق", "category_name": "مطعم", "icon": "🍔"}]

    def shop_products(self, shop_id):
        return {"categories": {"وجبات": [{"id": 1, "name": "شاورما", "price": 12000}]}}

    def my_orders(self):
        return [{"id": 5, "status": "delivering", "shop_name": "متجر", "items": [{"name": "شاورما", "quantity": 1}], "subtotal": 10000, "delivery_fee": 3000, "total_price": 13000, "shop_id": 1}]

    def notifications(self, limit=50):
        return {"items": [{"id": 1, "kind": "order", "title": "تحديث الطلب #5", "body": "قيد التوصيل", "created_at": "2026-12-30T10:00:00Z", "read_at": None}], "unread": 1}

    def notification_preferences(self):
        return {"enabled": True, "order_updates": True, "payment_updates": True, "support_updates": True, "quiet_hours_enabled": False, "quiet_start": 22, "quiet_end": 8, "timezone_offset_minutes": 180}

    def order_status(self, order_id):
        return {"status": "delivering", "code_verified": False, "rider_name": "سائق", "rider_phone": "0999000000"}

    def order_eta(self, order_id):
        return {"eta_minutes": 10, "distance_km": 2}

    def support_messages(self):
        return []

    def rider_stats(self):
        return {"today_orders": 0, "today_earnings": 0, "rating": None}

    def rider_online(self, value):
        return {"success": True}

    def rider_available(self):
        return []

    def rider_active(self):
        return None

    def rider_history(self):
        return []

    def shop_stats(self):
        return {"today_orders": 0, "today_revenue": 0, "active_orders": 0}

    def shop_profile(self):
        return {"shop_name": "متجر", "is_open": True, "latitude": 1.0, "longitude": 2.0}

    def shop_orders(self, archived=False):
        return []

    def shop_categories(self):
        return []

    def get(self, path, **kwargs):
        self.get_calls.append(path)
        if path == "/api/shop/products":
            return []
        if path == "/api/admin/stats":
            return {"today_orders": 0, "today_revenue": 0, "pending_shops": 0, "pending_riders": 0}
        if path == "/api/admin/finance":
            return {"total_platform_fees": 0}
        if path in ("/api/admin/orders/pending", "/api/admin/pending"):
            return []
        if path == "/api/admin/pricing":
            return {"price_per_km": 30000, "minimum_delivery_fee": 30000, "shop_commission_rate": 0, "rider_commission_rate": 16.67, "max_shop_commission": None, "min_rider_fee": 0}
        return []

    def post(self, path, **kwargs):
        self.post_calls.append(path)
        return {"success": True}

    def put(self, path, **kwargs):
        return {"success": True}

    def delete(self, path, **kwargs):
        return {"success": True}


def make_app(role="customer"):
    page = FakePage()
    app = ShahinApp(page)
    api = FakeAPI()
    app.api = api
    app.user = {"id": 1, "telegram_id": "1", "role": role, "name": "مستخدم", "phone": "", "is_approved": True}
    return app


def test_login_and_pending_views_build():
    app = make_app()
    assert login_view(app) is not None
    app.user["role"] = "shop"
    app.user["is_approved"] = False
    assert pending_view(app) is not None


def test_customer_shell_tabs_build():
    app = make_app("customer")
    for tab in customer.TABS:
        app.customer_tab = tab
        assert customer.customer_shell(app) is not None


def test_rider_shell_tabs_build():
    app = make_app("rider")
    for tab in rider.RIDER_TABS:
        app.rider_tab = tab
        assert rider.rider_shell(app) is not None


def test_shop_shell_tabs_build():
    app = make_app("shop")
    for tab in shop.SHOP_TABS:
        app.shop_tab = tab
        assert shop.shop_shell(app) is not None


def test_admin_shell_sections_build():
    app = make_app("admin")
    for section, _ in admin.ADMIN_SECTIONS:
        app.admin_section = section
        assert admin.admin_shell(app) is not None


def test_support_view_builds():
    app = make_app("customer")
    assert support_view(app, show_back=False) is not None


def test_tracking_view_builds():
    app = make_app("customer")
    assert tracking_view(app, 5) is not None


def test_update_view_and_entry_build():
    app = make_app("customer")
    assert update_entry(app) is not None
    assert update_view(app) is not None


def test_update_entry_click_opens_update_view():
    app = make_app("customer")
    app.show(lambda: login_view(app))
    entry = update_entry(app)
    assert callable(app.push)
    entry.on_click(None)
    assert app.root_builder is not None
    assert len(app.history) == 1
    assert len(app.page.controls) == 1


def test_notifications_view_and_bell_build():
    app = make_app("customer")
    app.api.token = "session"
    app.unread_count = 1
    assert notification_bell(app) is not None
    assert notification_center(app) is not None
