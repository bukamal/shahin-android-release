# شاهين | تطبيق Android (Flet)

تطبيق Android أصلي مبني بلغة Python وFlet، يطابق هوية واجهة شاهين ويستخدم Backend مشروع `delivery-dragon`.

## المزايا

- تسجيل دخول آمن عبر Telegram (Deep Link + رمز لمرة واحدة + جلسة قابلة للإلغاء).
- واجهة عربية RTL بهوية شاهين الجديدة.
- **الزبون:** المدن، التصنيفات، المتاجر، المنتجات، السلة، حساب أجرة التوصيل عبر `/api/orders/quote`، إنشاء الطلب، رفع إيصال الدفع، متابعة الطلب، تتبع السائق والخريطة، كود التسليم، التقييم، الدردشة، الملف الشخصي.
- **السائق:** حالة الاتصال، الطلبات المتاحة مع صافي الأرباح، قبول/رفض، الطلب النشط، أكواد التأكيد، إرسال الموقع، اتصال بالعميل والمتجر، السجل.
- **المتجر:** الإحصائيات، إدارة الطلبات وتأكيد استلام السائق، المنتجات، التصنيفات، فتح/إغلاق المتجر، الموقع، الدعم.
- **الإدارة:** لوحة رئيسية، مراجعة طلبات الدفع وعرض الإيصالات، الموافقات، المتاجر، السائقين، المالية والمستحقات، الاسترداد، إعدادات التسعير والعمولات النسبية، إدارة الأدمن، التقييمات، الطلبات المكتملة، المدن، ودعم المحادثات.

## المتطلبات الخلفية (Backend)

يتطلب مستودع `delivery-dragon` بالترحيلات `001`–`012`، بما فيها:
- جداول `mobile_login_requests`, `mobile_sessions`.
- دعم `Authorization: Bearer <session>` في `requireAuth`.
- `POST /api/mobile/auth/start` و`GET /api/mobile/auth/poll` و`POST /api/mobile/auth/logout`.
- `POST /api/orders/quote`, `POST /api/orders/:id/receipt`.
- `POST /api/rider/location`, `GET /api/geo/forward`.

عنوان الخادم الافتراضي: `https://delivery-dragon.vercel.app` ويمكن تغييره بـ `SHAHIN_API_URL`.

## التشغيل محلياً

```bash
pip install "flet==0.28.3" "flet-geolocator==0.1.0" httpx pytest ruff
pip install -e extensions/flet_shahin_update
pip install -e extensions/flet_shahin_push
pip install -e .
flet run src/main.py
```

## الاختبارات

```bash
PYTHONPATH=src python tools/quality_gate.py
python tools/apk_release_preflight.py
```

## بناء APK

```bash
pip install "flet==0.28.3" "flet-cli==0.28.3" "flet-geolocator==0.1.0"
pip install -e extensions/flet_shahin_update
pip install -e extensions/flet_shahin_push
pip install -e .
flet build apk --build-number "$(python tools/app_version.py --build)" --build-version "$(python tools/app_version.py --version)"
```

يتم بناء APK الموقّع ونشره تلقائياً من مستودع الإصدارات العام:
`https://github.com/bukamal/shahin-android-release`
وتجد أحدث ملف APK في قسم Releases هناك.

## ملاحظات أمان

- لا يحتوي التطبيق أي مفاتيح سرية للخادم أو البوت.
- الجلسة تُخزن في `client_storage` ويمكن إلغاؤها من الخادم.
- الصور المرفوعة تُتحقق من نوعها وحجمها (حتى 3.5MB).
- الدفع ما زال يدوياً عبر شام كاش؛ التطبيق يعرض بيانات المحفظة ويرفع الإيصال للإدارة.
