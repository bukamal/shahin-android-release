import os

API_BASE_URL = os.getenv("SHAHIN_API_URL", "https://delivery-dragon.vercel.app").rstrip("/")
REQUEST_TIMEOUT = 30.0
LOGIN_POLL_INTERVAL = 2.0
LOGIN_POLL_ATTEMPTS = 150
SESSION_TOKEN_KEY = "shahin_session_token"
CART_KEY = "shahin_android_cart"
