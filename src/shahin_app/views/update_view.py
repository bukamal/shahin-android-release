from __future__ import annotations

import asyncio

import flet as ft

from .. import updater
from ..theme import PALETTE, card, outline_button, primary_button, soft_box, text, title, top_bar
from ..version import APP_VERSION, BUILD_NUMBER


def update_entry(app) -> ft.Control:
    return outline_button("تحديث التطبيق", lambda e: app.push(lambda: update_view(app)), ft.Icons.SYSTEM_UPDATE if hasattr(ft.Icons, "SYSTEM_UPDATE") else ft.Icons.REFRESH, expand=True)


def update_view(app) -> ft.Control:
    state = {"info": None, "path": None, "busy": False, "cancel": False}
    status_text = title("فحص التحديثات", 17)
    detail_text = text(f"الإصدار الحالي: {APP_VERSION} (بناء {BUILD_NUMBER})", 12, PALETTE["muted"])
    notes_text = text("", 12, PALETTE["muted"])
    progress_bar = ft.ProgressBar(value=0, color=PALETTE["brand"], bgcolor=PALETTE["soft"], visible=False)
    progress_text = text("", 11, PALETTE["muted"])
    check_btn = primary_button("التحقق من وجود تحديث", None, ft.Icons.REFRESH, expand=True)
    install_btn = primary_button("تنزيل وتثبيت التحديث", None, ft.Icons.DOWNLOAD, expand=True, disabled=True)
    install_btn.visible = False
    notes_box = soft_box(notes_text)
    notes_box.visible = False

    def set_busy(busy: bool):
        state["busy"] = busy
        check_btn.disabled = busy
        install_btn.disabled = busy or state["info"] is None
        app.page.update()

    async def do_check(e=None):
        if state["busy"]:
            return
        set_busy(True)
        status_text.value = "جاري فحص الإصدارات..."
        detail_text.value = "يتم التحقق من GitHub Releases..."
        app.page.update()
        try:
            info = await asyncio.to_thread(updater.check_for_update, APP_VERSION, BUILD_NUMBER)
        except Exception as exc:
            status_text.value = "تعذر التحقق من التحديثات"
            detail_text.value = str(exc)
            install_btn.visible = False
            set_busy(False)
            return
        state["info"] = info
        if info is None:
            status_text.value = "أنت على أحدث إصدار"
            detail_text.value = f"الإصدار الحالي {APP_VERSION} (بناء {BUILD_NUMBER}) هو الأحدث المنشور."
            install_btn.visible = False
            notes_box.visible = False
            set_busy(False)
            return
        status_text.value = f"يتوفر تحديث جديد: {info.version}"
        size_label = f" • الحجم: {info.size / (1024 * 1024):.1f}MB" if info.size else ""
        detail_text.value = f"الإصدار الحالي {APP_VERSION} (بناء {BUILD_NUMBER}) ← {info.version} (بناء {info.build}){size_label}"
        notes_text.value = info.notes or "تحديث جديد لتطبيق شاهين."
        notes_box.visible = True
        install_btn.visible = True
        set_busy(False)

    async def do_install(e=None):
        info = state["info"]
        if info is None or state["busy"]:
            return
        if app.android_update is None:
            detail_text.value = "جسر تثبيت أندرويد غير متاح في هذا البناء."
            app.page.update()
            return
        set_busy(True)
        state["cancel"] = False
        progress_bar.visible = True
        progress_bar.value = 0
        progress_text.value = "بدء التنزيل..."
        status_text.value = "جاري تنزيل التحديث"
        app.page.update()
        loop = asyncio.get_running_loop()
        last = {"time": 0.0}

        def on_progress(done: int, total: int):
            now = loop.time()
            if total and done < total and now - last["time"] < 0.15:
                return
            last["time"] = now

            def apply():
                progress_bar.value = (done / total) if total else None
                progress_text.value = f"{done / (1024 * 1024):.1f}MB" + (f" / {total / (1024 * 1024):.1f}MB" if total else "")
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
            progress_text.value = "جاري التحقق من بصمة الملف..."
            app.page.update()
            ok = await asyncio.to_thread(updater.verify_update, path, info)
            if not ok:
                state["path"] = None
                path.unlink(missing_ok=True)
                status_text.value = "فشل التحقق من التحديث"
                detail_text.value = "بصمة الملف غير مطابقة؛ تم إلغاء التثبيت."
                progress_bar.visible = False
                set_busy(False)
                return
            state["path"] = path
            progress_bar.value = 1
            progress_text.value = "اكتمل التنزيل والتحقق"
            app.page.update()
            result = await app.android_update.install_apk(str(path))
            if result == "permission_required":
                status_text.value = "يلزم السماح بتثبيت التحديثات"
                detail_text.value = "فعّل «السماح بتثبيت التطبيقات من هذا المصدر» ثم عد واضغط «تنزيل وتثبيت التحديث» مجدداً. الملف محفوظ ولن يُنزّل مرة أخرى."
                install_btn.text = "متابعة التثبيت"
            else:
                status_text.value = "التحديث جاهز للتثبيت"
                detail_text.value = "وافق على تحديث شاهين في نافذة أندرويد."
            set_busy(False)
        except Exception as exc:
            progress_bar.visible = False
            progress_text.value = ""
            status_text.value = "تعذر تثبيت التحديث"
            detail_text.value = str(exc)
            set_busy(False)

    check_btn.on_click = lambda e: app.page.run_task(do_check)
    install_btn.on_click = lambda e: app.page.run_task(do_install)

    body = ft.Column(
        [
            card(ft.Column([status_text, detail_text, progress_bar, progress_text, check_btn, install_btn, notes_box], spacing=9)),
            soft_box(text("التحديثات تُنزّل من مستودع الإصدارات الرسمي لشاهين وتُتحقق من بصمة SHA-256 ثم من توقيع APK قبل التثبيت.", 12, PALETTE["muted"]), PALETTE["teal_soft"]),
        ],
        spacing=11,
    )
    return ft.Column(
        [top_bar(app, "تحديث التطبيق", f"الإصدار {APP_VERSION} • بناء {BUILD_NUMBER}"), ft.Container(content=ft.Column([body], scroll=ft.ScrollMode.AUTO), padding=14, expand=True)],
        expand=True,
        spacing=0,
    )
