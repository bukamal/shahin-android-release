from __future__ import annotations

import json

import httpx
import pytest

from shahin_app.api import ApiError, ShahinAPI
from shahin_app.theme import money, status_label, status_pill
from shahin_app.version import APP_VERSION, BUILD_NUMBER


def test_version_is_defined():
    assert APP_VERSION
    assert isinstance(BUILD_NUMBER, int) and BUILD_NUMBER >= 1


def test_money_and_status_labels():
    assert "1,500" in money(1500)
    assert money(None) == "0 ل.س"
    assert status_label("pending") == "بانتظار مراجعة الدفع"
    assert status_label("custom") == "custom"
    pill = status_pill("completed")
    assert pill.border_radius == 999


def test_api_client_auth_and_bearer_headers():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path, request.headers.get("authorization"), request.content))
        if request.url.path == "/api/mobile/auth/start":
            return httpx.Response(200, json={"status": "pending", "token": "t1", "deep_link": "https://t.me/bot?start=login_t1"})
        if request.url.path == "/api/mobile/auth/poll":
            return httpx.Response(200, json={"status": "confirmed", "token": "session-1", "user": {"id": 1, "role": "customer"}})
        if request.url.path == "/api/me":
            return httpx.Response(200, json={"id": 1, "role": "customer"})
        return httpx.Response(404, json={"error": "not found"})

    api = ShahinAPI(base_url="https://example.test", transport=httpx.MockTransport(handler))
    start = api.auth_start("Pixel")
    assert start["token"] == "t1"
    poll = api.auth_poll("t1")
    assert poll["status"] == "confirmed"
    api.set_token(poll["token"])
    assert api.me()["role"] == "customer"
    assert seen[0][0] == "POST" and seen[0][1] == "/api/mobile/auth/start"
    assert json.loads(seen[0][3])["device_name"] == "Pixel"
    assert seen[-1][2] == "Bearer session-1"
    api.close()


def test_api_client_raises_arabic_error_from_server():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(409, json={"error": "الطلب ليس بانتظار الدفع"})

    api = ShahinAPI(base_url="https://example.test", transport=httpx.MockTransport(handler))
    with pytest.raises(ApiError) as exc:
        api.upload_receipt(5, "data:image/png;base64,AAAA")
    assert exc.value.status == 409
    assert "الطلب" in exc.value.message
    api.close()


def test_quote_and_order_payload_contract():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured[request.url.path] = json.loads(request.content or b"{}")
        if request.url.path == "/api/orders/quote":
            return httpx.Response(200, json={"subtotal": 100000, "delivery_fee": 30000, "total": 130000, "eta_minutes": 15})
        return httpx.Response(201, json={"order_id": 9, "total": 130000})

    api = ShahinAPI(base_url="https://example.test", transport=httpx.MockTransport(handler))
    quote = api.quote({"shop_id": 1, "items": [{"id": 3, "quantity": 2}], "delivery_latitude": 33.5, "delivery_longitude": 36.3})
    assert quote["total"] == 130000
    assert captured["/api/orders/quote"]["shop_id"] == 1
    result = api.create_order({"shop_id": 1, "items": [{"id": 3, "quantity": 2}], "address": "دمشق"}, "idem-key")
    assert result["order_id"] == 9
    api.close()


def test_no_hardcoded_secrets():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for path in (root / "src").rglob("*.py"):
        content = path.read_text(encoding="utf-8")
        assert "BOT_TOKEN" not in content
        assert "SUPABASE_SECRET" not in content
        assert "postgresql://" not in content
