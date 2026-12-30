from __future__ import annotations

import time
from typing import Any

import httpx

from .config import API_BASE_URL, REQUEST_TIMEOUT


class ApiError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.message = message
        self.status = status


class ShahinAPI:
    def __init__(self, base_url: str = API_BASE_URL, transport: httpx.BaseTransport | None = None):
        self.base_url = base_url.rstrip("/")
        self.token: str | None = None
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=REQUEST_TIMEOUT,
            transport=transport,
            trust_env=False,
            follow_redirects=True,
            headers={"Accept": "application/json", "User-Agent": "ShahinAndroid/1.0"},
        )

    def close(self) -> None:
        self._client.close()

    def set_token(self, token: str | None) -> None:
        self.token = token

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if extra:
            headers.update(extra)
        return headers

    def request(self, method: str, path: str, *, json: Any = None, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> Any:
        response = None
        last_error = None
        for attempt in range(2):
            try:
                response = self._client.request(method, path, json=json, params=params, headers=self._headers(headers))
                break
            except httpx.RequestError as exc:
                last_error = exc
                if attempt == 0:
                    time.sleep(0.7)
        if response is None:
            raise ApiError("تعذر الاتصال بخادم شاهين. تأكد من اتصال الإنترنت ثم أعد المحاولة.") from last_error
        try:
            data = response.json()
        except ValueError:
            data = None
        if response.status_code >= 400:
            message = None
            if isinstance(data, dict):
                message = data.get("error") or data.get("message")
            raise ApiError(message or f"خطأ في الخادم ({response.status_code})", response.status_code)
        return data

    def get(self, path: str, **kwargs: Any) -> Any:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> Any:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> Any:
        return self.request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> Any:
        return self.request("DELETE", path, **kwargs)

    def get_bytes(self, path: str) -> tuple[bytes, str]:
        try:
            response = self._client.get(path, headers=self._headers())
        except httpx.RequestError as exc:
            raise ApiError("تعذر الاتصال بخادم شاهين. تأكد من اتصال الإنترنت ثم أعد المحاولة.") from exc
        if response.status_code >= 400:
            raise ApiError("تعذر تحميل الملف", response.status_code)
        return response.content, response.headers.get("content-type", "application/octet-stream")

    # Auth
    def auth_start(self, device_name: str = "Android") -> dict[str, Any]:
        return self.post("/api/mobile/auth/start", json={"device_name": device_name})

    def auth_poll(self, token: str) -> dict[str, Any]:
        return self.get("/api/mobile/auth/poll", params={"token": token})

    def logout(self) -> dict[str, Any]:
        return self.post("/api/mobile/auth/logout", json={})

    def me(self) -> dict[str, Any]:
        return self.get("/api/me")

    def update_me(self, name: str, phone: str) -> dict[str, Any]:
        return self.put("/api/me/update", json={"name": name, "phone": phone})

    # Catalog / customer
    def categories(self) -> list[dict[str, Any]]:
        return self.get("/api/categories")

    def cities(self) -> list[dict[str, Any]]:
        return self.get("/api/cities")

    def shops(self, city_id: int | None = None, category_id: int | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": 50}
        if city_id:
            params["city_id"] = city_id
        if category_id:
            params["category_id"] = category_id
        return self.get("/api/shops", params=params)

    def shop_products(self, shop_id: int) -> dict[str, Any]:
        return self.get(f"/api/shops/{shop_id}/products")

    def shop_ratings(self, shop_id: int) -> dict[str, Any]:
        return self.get(f"/api/shops/{shop_id}/ratings")

    def geocode(self, query: str) -> dict[str, Any]:
        return self.get("/api/geo/forward", params={"q": query})

    def quote(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.post("/api/orders/quote", json=payload)

    def create_order(self, payload: dict[str, Any], idempotency_key: str) -> dict[str, Any]:
        return self.post("/api/orders", json=payload, headers={"Idempotency-Key": idempotency_key})

    def upload_receipt(self, order_id: int, image_data_url: str) -> dict[str, Any]:
        return self.post(f"/api/orders/{order_id}/receipt", json={"image": image_data_url})

    def my_orders(self) -> list[dict[str, Any]]:
        return self.get("/api/me/orders")

    def order_status(self, order_id: int) -> dict[str, Any]:
        return self.get(f"/api/orders/{order_id}/status")

    def order_location(self, order_id: int) -> dict[str, Any]:
        return self.get(f"/api/orders/{order_id}/location")

    def order_eta(self, order_id: int) -> dict[str, Any]:
        return self.get(f"/api/orders/{order_id}/eta")

    def verify_code(self, order_id: int, code: str) -> dict[str, Any]:
        return self.post(f"/api/orders/{order_id}/verify-code", json={"code": code})

    def cancel_order(self, order_id: int) -> dict[str, Any]:
        return self.post(f"/api/orders/{order_id}/cancel", json={})

    def rate_order(self, order_id: int, rating: int, target: str, comment: str = "") -> dict[str, Any]:
        return self.post(f"/api/orders/{order_id}/rate", json={"rating": rating, "target": target, "comment": comment})

    # Notifications
    def notifications(self, limit: int = 50) -> dict[str, Any]:
        return self.get("/api/notifications", params={"limit": limit})

    def mark_notifications_read(self, notification_id: int | None = None) -> dict[str, Any]:
        payload = {"id": notification_id} if notification_id else {}
        return self.post("/api/notifications/mark-read", json=payload)

    def clear_read_notifications(self) -> dict[str, Any]:
        return self.post("/api/notifications/clear", json={})

    def notification_preferences(self) -> dict[str, Any]:
        return self.get("/api/notifications/preferences")

    def update_notification_preferences(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.put("/api/notifications/preferences", json=payload)

    def register_device_token(self, token: str, platform: str = "android") -> dict[str, Any]:
        return self.post("/api/notifications/device-token", json={"token": token, "platform": platform})

    def unregister_device_token(self, token: str) -> dict[str, Any]:
        return self.request("DELETE", "/api/notifications/device-token", json={"token": token})

    # Support
    def support_messages(self) -> list[dict[str, Any]]:
        return self.get("/api/support/messages")

    def send_support(self, message: str) -> dict[str, Any]:
        return self.post("/api/support/messages", json={"message": message})

    # Rider
    def rider_stats(self) -> dict[str, Any]:
        return self.get("/api/rider/stats")

    def rider_available(self) -> list[dict[str, Any]]:
        return self.get("/api/rider/available-orders")

    def rider_active(self) -> dict[str, Any] | None:
        return self.get("/api/rider/active-order")

    def rider_history(self) -> list[dict[str, Any]]:
        return self.get("/api/rider/history")

    def rider_online(self, is_online: bool) -> dict[str, Any]:
        return self.post("/api/rider/online-status", json={"is_online": is_online})

    def rider_accept(self, order_id: int) -> dict[str, Any]:
        return self.post("/api/rider/accept-order", json={"order_id": order_id})

    def rider_reject(self, order_id: int) -> dict[str, Any]:
        return self.post("/api/rider/reject-order", json={"order_id": order_id})

    def rider_complete(self, order_id: int) -> dict[str, Any]:
        return self.post("/api/rider/complete-order", json={"order_id": order_id})

    def rider_cancel(self, order_id: int, reason: str = "") -> dict[str, Any]:
        return self.post("/api/rider/cancel-order", json={"order_id": order_id, "reason": reason})

    def rider_location(self, latitude: float, longitude: float) -> dict[str, Any]:
        return self.post("/api/rider/location", json={"latitude": latitude, "longitude": longitude})

    # Shop
    def shop_stats(self) -> dict[str, Any]:
        return self.get("/api/shop/stats")

    def shop_orders(self, archived: bool = False) -> list[dict[str, Any]]:
        return self.get("/api/shop/orders", params={"archived": "true" if archived else "false"})

    def shop_profile(self) -> dict[str, Any]:
        return self.get("/api/shop/profile")

    def shop_toggle_open(self) -> dict[str, Any]:
        return self.post("/api/shop/toggle-open", json={})

    def shop_location(self, latitude: float, longitude: float) -> dict[str, Any]:
        return self.put("/api/shop/location", json={"latitude": latitude, "longitude": longitude})

    def shop_order_status(self, order_id: int, status: str) -> dict[str, Any]:
        return self.post(f"/api/shop/orders/{order_id}/status", json={"status": status})

    def shop_verify_pickup(self, order_id: int, code: str) -> dict[str, Any]:
        return self.post(f"/api/shop/orders/{order_id}/verify-pickup", json={"code": code})

    def shop_categories(self) -> list[dict[str, Any]]:
        return self.get("/api/shop/product-categories")
