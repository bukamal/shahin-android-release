import flet as ft

from shahin_app.app import ShahinApp
from shahin_app.theme import PALETTE


def main(page: ft.Page) -> None:
    page.title = "شاهين | التوصيل السريع"
    page.rtl = True
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = PALETTE["bg"]
    page.padding = 0
    page.spacing = 0
    app = ShahinApp(page)
    app.boot()


if __name__ == "__main__":
    ft.app(target=main, assets_dir="assets")
