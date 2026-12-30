import asyncio

import flet as ft

from shahin_app.app import ShahinApp
from shahin_app.logo_data import FALCON_LOGO_B64
from shahin_app.theme import PALETTE


def main(page: ft.Page) -> None:
    page.title = "شاهين | التوصيل السريع"
    page.rtl = True
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = PALETTE["bg"]
    page.padding = 0
    page.spacing = 0
    try:
        page.window.full_screen = True
    except Exception:
        pass
    app = ShahinApp(page)

    logo_holder = ft.Container(
        content=ft.Image(src_base64=FALCON_LOGO_B64, width=140, height=140, fit=ft.ImageFit.CONTAIN),
        scale=1.0,
        animate_scale=ft.Animation(420, ft.AnimationCurve.EASE_IN_OUT),
        alignment=ft.alignment.center,
    )
    splash = ft.Container(
        content=ft.Column(
            [
                logo_holder,
                ft.Text("شاهين", size=34, weight=ft.FontWeight.W_800, color="#ffffff"),
                ft.Text("توصيل سريع وموثوق", size=14, color="#cfe0e8"),
                ft.ProgressRing(width=24, height=24, color="#ffffff", stroke_width=3),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        expand=True,
        alignment=ft.alignment.center,
        gradient=ft.LinearGradient(
            colors=[PALETTE["ink"], "#1d4c5d", PALETTE["brand"]],
            begin=ft.alignment.top_right,
            end=ft.alignment.bottom_left,
        ),
    )
    page.add(splash)
    page.update()

    async def splash_sequence():
        for _ in range(2):
            logo_holder.scale = 1.12
            page.update()
            await asyncio.sleep(0.42)
            logo_holder.scale = 0.94
            page.update()
            await asyncio.sleep(0.42)
        logo_holder.scale = 1.0
        page.update()
        await asyncio.sleep(0.15)
        app.boot()

    page.run_task(splash_sequence)


if __name__ == "__main__":
    ft.app(target=main, assets_dir="assets")
