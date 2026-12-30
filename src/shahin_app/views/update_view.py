from __future__ import annotations

import asyncio

import flet as ft

from .. import updater
from ..theme import PALETTE, card, eyebrow, outline_button, primary_button, text, title, top_bar
from ..version import APP_VERSION, BUILD_NUMBER


def update_entry(app) -> ft.Control:
    def open_update(e=None):
        app.push(lambda: update_view(app))

    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Icon(ft.Icons.SYSTEM_UPDATE, color=PALETTE["brand"], size=22),
                    width=46,
                    height=46,
                    bgcolor=PALETTE["brand_soft"],
                    border_radius=14,
                    alignment=ft.alignment.center,
                ),
                ft.Column(
                    [
                        text("تحديث التطبيق", 14, weight=ft.FontWeight.W_800),
                        text(f"الإصدار الحالي {APP_VERSION} • بناء {BUILD_NUMBER}", 11, PALETTE["muted"]),
                    ],
                    spacing=2,
                    expand=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_LEFT, color=PALETTE["muted"], size=20),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=11,
        ),
        bgcolor=PALETTE["surface"],
        border=ft.border.all(1, PALETTE["line"]),
        border_radius=17,
        padding=13,
        on_click=open_update,
    )


def update_view(app) -> ft.Control:
    state = {"info": None, "path": None, "busy": False, "cancel": False}
    status_text = title("جاري فحص التحديثات...", 18)
    detail_text = text("نتحقق من أحدث إصدار منشور على GitHub Releases.", 13, PALETTE["muted"])
    notes_text = text("", 13, PALETTE["muted"])
    progress_bar = ft.ProgressBar(value=0, bar_height=8, color=PALETTE["brand"], bgcolor=PALETTE["brand_soft"], border_radius=99, visible=False)
    progress_text = text("", 12, PALETTE["muted"])
    status_badge = ft.Container(
        content=text("جاري الفحص", 11, PALETTE["brand_dark"], weight=ft.FontWeight.W_700),
        bgcolor=PALETTE["brand_soft"],
        border_radius=999,
        padding=ft.padding.symmetric(horizontal=10, vertical=4),
    )
    check_btn = outline_button("إعادة فحص التحديثات", None, ft.Icons.REFRESH, expand=True)
    install_btn = primary_button("تنزيل وتثبيت التحديث", None, ft.Icons.DOWNLOAD, expand=True)
    install_btn.visible = False
    notes_box = card(ft.Column([text("ملاحظات الإصدار", 14, weight=ft.FontWeight.W_800), notes_text], spacing=6))
    notes_box.visible = False
    status_icon = ft.Container(
        content=ft.Icon(ft.Icons.SYSTEM_UPDATE, color=PALETTE["brand"], size=25),
        width=52,
        height=52,
        bgcolor=PALETTE["brand_soft"],
        border_radius=16,
        alignment=ft.alignment.center,
    )

    def set_badge(label: str, bg: str, fg: str):
        status_badge.content.value = label
        status_badge.content.color = fg
        status_badge.bgcolor = bg

    def set_busy(busy: bool):
        state["busy"] = busy
        check_btn.disabled = busy
        install_btn.disabled = busy or state["info"] is None
        app.page.update()

    async def do_check(e=None):
        if state["busy"]:
            return
        set_busy(True)
        status_text.value = "جاري فحص التحديثات..."
        detail_text.value = "نتحقق من أحدث إصدار منشور على GitHub Releases."
        set_badge("جاري الفحص", PALETTE["brand_soft"], PALETTE["brand_dark"])
        install_btn.visible = False
        app.page.update()
        try:
            info = await asyncio.to_thread(updater.check_for_update, APP_VERSION, BUILD_NUMBER)
        except Exception as exc:
            status_text.value = "تعذر التحقق من التحديثات"
            detail_text.value = str(exc)
            set_badge("تعذر الاتصال", PALETTE["danger_soft"], PALETTE["danger"])
            state["info"] = None
            set_busy(False)
            return
        state["info"] = info
        if info is None:
            status_text.value = "التطبيق محدّث بالكامل"
            detail_text.value = f"الإصدار الحالي {APP_VERSION} (بناء {BUILD_NUMBER}) هو أحدث إصدار متاح."
            set_badge("محدّث", PALETTE["green_soft"], PALETTE["success"])
            install_btn.visible = False
            notes_box.visible = False
            set_busy(False)
            return
        size_label = f" • الحجم: {info.size / (1024 * 1024):.1f}MB" if info.size else ""
        status_text.value = f"يتوفر تحديث جديد: {info.version}"
        detail_text.value = f"الإصدار الحالي {APP_VERSION} (بناء {BUILD_NUMBER}) ← الإصدار {info.version} (بناء {info.build}){size_label}"
        notes_text.value = info.notes or "تحديث جديد لتطبيق شاهين يتضمن تحسينات وإصلاحات."
        notes_box.visible = True
        set_badge("يتوفر تحديث", PALETTE["warning_soft"], PALETTE["warning"])
        install_btn.visible = True
        install_btn.text = "تنزيل وتثبيت التحديث"
        set_busy(False)

    async def do_install(e=None):
        info = state["info"]
        if info is None or state["busy"]:
            return
        if app.android_update is None:
            detail_text.value = "جسر تثبيت أندرويد غير متاح في هذا البناء."
            set_badge("غير متاح", PALETTE["danger_soft"], PALETTE["danger"])
            app.page.update()
            return
        set_busy(True)
        state["cancel"] = False
        progress_bar.visible = True
        progress_bar.value = 0
        progress_text.value = "بدء التنزيل..."
        status_text.value = "جاري تنزيل التحديث"
        set_badge("جارٍ التنزيل", PALETTE["teal_soft"], PALETTE["teal"])
        app.page.update()
        loop = asyncio.get_running_loop()
        last = {"time": 0.0}

        def on_progress(done: int, total: int):
            now = loop.time()
            if total and done < total and now - last["time"] < 0.12:
                return
            last["time"] = now

            def apply():
                progress_bar.value = (done / total) if total else None
                label = f"{done / (1024 * 1024):.1f}MB" + (f" / {total / (1024 * 1024):.1f}MB" if total else "")
                progress_text.value = label
                try:
                    app.page.update()
                except Exception:
                    pass

            loop.call_soon_threadsafe(apply)

        path = state["path"]
        try:
            if path is None or not path.is_file():
                path = await asyncio.to_thread(
                    updater.download_update,
                    info,
                    updater.app_update_dir() / f"v{info.version}-b{info.build}",
                    on_progress=on_progress,
                    cancel=lambda: state["cancel"],
                )
            progress_text.value = "جاري التحقق من بصمة SHA-256..."
            set_badge("جارٍ التحقق", PALETTE["teal_soft"], PALETTE["teal"])
            app.page.update()
            ok = await asyncio.to_thread(updater.verify_update, path, info)
            if not ok:
                state["path"] = None
                path.unlink(missing_ok=True)
                status_text.value = "فشل التحقق من التحديث"
                detail_text.value = "بصمة الملف غير مطابقة؛ تم إلغاء التثبيت لحماية جهازك."
                set_badge("فشل التحقق", PALETTE["danger_soft"], PALETTE["danger"])
                progress_bar.visible = False
                progress_text.value = ""
                set_busy(False)
                return
            state["path"] = path
            progress_bar.value = 1
            progress_text.value = "اكتمل التنزيل والتحقق"
            result = await app.android_update.install_apk(str(path))
            if result == "permission_required":
                status_text.value = "يلزم السماح بتثبيت التحديثات"
                detail_text.value = "فعّل «السماح بتثبيت التطبيقات من هذا المصدر» من الإعدادات ثم عُد واضغط «متابعة التثبيت». الملف محفوظ ولن يُنزّل مرة أخرى."
                set_badge("إذن التثبيت", PALETTE["warning_soft"], PALETTE["warning"])
                install_btn.text = "متابعة التثبيت"
            else:
                status_text.value = "التحديث جاهز للتثبيت"
                detail_text.value = "وافق على تحديث شاهين في نافذة أندرويد. سيتم إغلاق التطبيق واستبداله بالإصدار الجديد."
                set_badge("جاهز للتثبيت", PALETTE["green_soft"], PALETTE["success"])
                install_btn.text = "فتح المثبّت مجدداً"
            set_busy(False)
        except Exception as exc:
            progress_bar.visible = False
            progress_text.value = ""
            status_text.value = "تعذر تثبيت التحديث"
            detail_text.value = str(exc)
            set_badge("خطأ", PALETTE["danger_soft"], PALETTE["danger"])
            set_busy(False)

    check_btn.on_click = lambda e: app.page.run_task(do_check)
    install_btn.on_click = lambda e: app.page.run_task(do_install)

    hero = ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Container(
                            content=ft.Text("🦅", size=28),
                            width=62,
                            height=62,
                            bgcolor="#ffffff22",
                            border_radius=19,
                            alignment=ft.alignment.center,
                        ),
                        ft.Column(
                            [
                                eyebrow("مركز التحديثات"),
                                title("تحديث تطبيق شاهين", 21),
                                text("أحدث إصدار، تحقق آمن، وتثبيت مباشر.", 12, "#dbe8ee"),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                ),
                ft.Row(
                    [
                        ft.Container(
                            content=text(f"الإصدار {APP_VERSION}", 11, "#ffffff", weight=ft.FontWeight.W_700),
                            bgcolor="#ffffff20",
                            border_radius=999,
                            padding=ft.padding.symmetric(horizontal=11, vertical=5),
                        ),
                        ft.Container(
                            content=text(f"بناء {BUILD_NUMBER}", 11, "#ffffff", weight=ft.FontWeight.W_700),
                            bgcolor="#ffffff20",
                            border_radius=999,
                            padding=ft.padding.symmetric(horizontal=11, vertical=5),
                        ),
                        ft.Container(
                            content=text("Android", 11, "#ffffff", weight=ft.FontWeight.W_700),
                            bgcolor="#ffffff20",
                            border_radius=999,
                            padding=ft.padding.symmetric(horizontal=11, vertical=5),
                        ),
                    ],
                    spacing=7,
                ),
            ],
            spacing=14,
        ),
        gradient=ft.LinearGradient(colors=[PALETTE["ink"], "#1d4c5d", PALETTE["brand"]], begin=ft.alignment.top_right, end=ft.alignment.bottom_left),
        border_radius=22,
        padding=20,
    )

    status_card = card(
        ft.Column(
            [
                ft.Row(
                    [
                        status_icon,
                        ft.Column([status_badge, status_text, detail_text], spacing=5, expand=True),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=12,
                ),
                progress_bar,
                progress_text,
                install_btn,
                check_btn,
            ],
            spacing=12,
        ),
        padding=18,
    )

    security_card = card(
        ft.Column(
            [
                text("لماذا التحديث آمن؟", 15, weight=ft.FontWeight.W_800),
                ft.Row(
                    [
                        ft.Icon(ft.Icons.VERIFIED_USER if hasattr(ft.Icons, "VERIFIED_USER") else ft.Icons.VERIFIED, color=PALETTE["success"], size=20),
                        text("التحقق من بصمة SHA-256 قبل التثبيت", 13, PALETTE["muted"], expand=True),
                    ],
                    spacing=8,
                ),
                ft.Row(
                    [
                        ft.Icon(ft.Icons.SECURITY, color=PALETTE["success"], size=20),
                        text("مطابقة توقيع APK مع التطبيق المثبت", 13, PALETTE["muted"], expand=True),
                    ],
                    spacing=8,
                ),
                ft.Row(
                    [
                        ft.Icon(ft.Icons.PUBLIC, color=PALETTE["teal"], size=20),
                        text("التنزيل من مستودع الإصدارات الرسمي فقط", 13, PALETTE["muted"], expand=True),
                    ],
                    spacing=8,
                ),
            ],
            spacing=10,
        ),
        padding=18,
    )

    content = ft.Column([hero, status_card, notes_box, security_card], spacing=13)
    app.page.run_task(do_check)
    return ft.Column(
        [
            top_bar(app, "تحديث التطبيق", f"الإصدار الحالي {APP_VERSION} • بناء {BUILD_NUMBER}"),
            ft.Container(content=ft.Column([content], scroll=ft.ScrollMode.AUTO), padding=14, expand=True),
        ],
        expand=True,
        spacing=0,
    )
