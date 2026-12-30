from __future__ import annotations

from typing import Callable

import flet as ft

from .logo_data import FALCON_LOGO_B64

PALETTE = {
    "ink": "#162b38",
    "muted": "#5e7381",
    "brand": "#c9561c",
    "brand_dark": "#9f3f12",
    "brand_soft": "#fff1e8",
    "teal": "#0e6a7d",
    "teal_soft": "#e6f4f8",
    "bg": "#f4f7f9",
    "surface": "#ffffff",
    "soft": "#f6f8fa",
    "line": "#e2e9ee",
    "success": "#1c7a52",
    "warning": "#a4600a",
    "danger": "#b52d2d",
    "blue_soft": "#e8f2ff",
    "green_soft": "#e7f5ee",
    "warning_soft": "#fff4df",
    "danger_soft": "#fdecec",
}

STATUS_LABELS = {
    "verifying": "بانتظار إرسال إثبات الدفع",
    "pending": "بانتظار مراجعة الدفع",
    "paid": "تم تأكيد الدفع",
    "preparing": "قيد التحضير",
    "ready_for_pickup": "جاهز للتوصيل",
    "delivering": "قيد التوصيل",
    "completed": "تم التسليم",
    "rejected": "مرفوض",
    "refunded": "مسترد",
}

STATUS_TONES = {
    "verifying": ("warning_soft", "warning"),
    "pending": ("warning_soft", "warning"),
    "paid": ("blue_soft", "#1b5fae"),
    "preparing": ("brand_soft", "brand_dark"),
    "ready_for_pickup": ("#eef0ff", "#4546a8"),
    "delivering": ("teal_soft", "teal"),
    "completed": ("green_soft", "success"),
    "rejected": ("danger_soft", "danger"),
    "refunded": ("danger_soft", "danger"),
}

ROLE_LABELS = {"customer": "زبون", "shop": "تاجر", "rider": "سائق", "admin": "إدارة"}


def money(value: float | int | str | None) -> str:
    try:
        return f"{float(value or 0):,.0f} ل.س"
    except (TypeError, ValueError):
        return f"{value} ل.س"


def status_label(status: str | None) -> str:
    return STATUS_LABELS.get(status or "", status or "")


def status_pill(status: str | None) -> ft.Container:
    bg_key, fg_key = STATUS_TONES.get(status or "", ("soft", "muted"))
    bg = PALETTE.get(bg_key, bg_key)
    fg = PALETTE.get(fg_key, fg_key)
    return ft.Container(
        content=ft.Text(status_label(status), size=11, weight=ft.FontWeight.W_700, color=fg),
        bgcolor=bg,
        border_radius=999,
        padding=ft.padding.symmetric(horizontal=10, vertical=4),
    )


def text(value: str, size: int = 14, color: str | None = None, weight: ft.FontWeight | None = None, **kwargs) -> ft.Text:
    return ft.Text(value, size=size, color=color or PALETTE["ink"], weight=weight, **kwargs)


def title(value: str, size: int = 20) -> ft.Text:
    return ft.Text(value, size=size, weight=ft.FontWeight.W_800, color=PALETTE["ink"])


def col(controls: list[ft.Control] | None = None, **kwargs) -> ft.Column:
    kwargs.setdefault("horizontal_alignment", ft.CrossAxisAlignment.STRETCH)
    return ft.Column(controls if controls is not None else [], **kwargs)


def eyebrow(value: str) -> ft.Text:
    return ft.Text(value, size=12, weight=ft.FontWeight.W_700, color=PALETTE["brand"])


def card(content: ft.Control, padding: int | ft.Padding = 16, margin: int = 0, bgcolor: str | None = None, **kwargs) -> ft.Container:
    return ft.Container(
        content=content,
        bgcolor=bgcolor or PALETTE["surface"],
        border=ft.border.all(1, PALETTE["line"]),
        border_radius=18,
        padding=padding,
        margin=margin,
        **kwargs,
    )


def soft_box(content: ft.Control, bgcolor: str | None = None, padding: int = 12) -> ft.Container:
    return ft.Container(
        content=content,
        bgcolor=bgcolor or PALETTE["soft"],
        border_radius=14,
        padding=padding,
    )


def primary_button(label: str, on_click: Callable, icon: str | None = None, expand: bool = False, disabled: bool = False) -> ft.FilledButton:
    return ft.FilledButton(
        text=label,
        icon=icon,
        on_click=on_click,
        disabled=disabled,
        bgcolor=PALETTE["brand"],
        color="#ffffff",
        expand=expand,
        height=48,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=13)),
    )


def outline_button(label: str, on_click: Callable, icon: str | None = None, expand: bool = False, disabled: bool = False) -> ft.OutlinedButton:
    return ft.OutlinedButton(
        text=label,
        icon=icon,
        on_click=on_click,
        disabled=disabled,
        expand=expand,
        height=46,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=13),
            side=ft.BorderSide(1, "#cfdae2"),
            color=PALETTE["ink"],
        ),
    )


def danger_button(label: str, on_click: Callable, icon: str | None = None, expand: bool = False) -> ft.OutlinedButton:
    return ft.OutlinedButton(
        text=label,
        icon=icon,
        on_click=on_click,
        expand=expand,
        height=44,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=13),
            side=ft.BorderSide(1, "#e7c4c4"),
            color=PALETTE["danger"],
        ),
    )


def text_field(label: str, value: str = "", hint: str | None = None, password: bool = False, keyboard_type: ft.KeyboardType | None = None, multiline: bool = False, **kwargs) -> ft.TextField:
    return ft.TextField(
        label=label,
        value=value,
        hint_text=hint,
        password=password,
        keyboard_type=keyboard_type,
        multiline=multiline,
        min_lines=3 if multiline else None,
        max_lines=6 if multiline else None,
        border_radius=14,
        filled=True,
        fill_color=PALETTE["soft"],
        border_color="#cbd7df",
        focused_border_color=PALETTE["brand"],
        content_padding=ft.padding.symmetric(horizontal=14, vertical=12),
        text_size=14,
        label_style=ft.TextStyle(size=12, color=PALETTE["muted"]),
        **kwargs,
    )


def top_bar(app, page_title: str, subtitle: str | None = None, show_back: bool = True, actions: list[ft.Control] | None = None, show_bell: bool = True) -> ft.Container:
    children: list[ft.Control] = []
    if show_back:
        children.append(
            ft.IconButton(
                icon=ft.Icons.ARROW_FORWARD,
                icon_color=PALETTE["brand"],
                tooltip="رجوع",
                on_click=lambda e: app.back(),
            )
        )
    else:
        children.append(
            ft.Image(src_base64=FALCON_LOGO_B64, width=44, height=44, border_radius=13, fit=ft.ImageFit.COVER)
        )
    children.append(
        ft.Column(
            [ft.Text(subtitle or "شاهين", size=11, weight=ft.FontWeight.W_700, color=PALETTE["brand"]), title(page_title, 18)],
            spacing=0,
            expand=True,
        )
    )
    action_controls = list(actions or [])
    if show_bell and getattr(app, "user", None) and getattr(getattr(app, "api", None), "token", None):
        try:
            from .views.notifications_view import notification_bell
            action_controls.append(notification_bell(app))
        except Exception:
            pass
    if action_controls:
        children.extend(action_controls)
    return ft.Container(
        content=ft.Row(children, vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
        bgcolor=PALETTE["surface"],
        border=ft.border.only(bottom=ft.BorderSide(1, PALETTE["line"])),
        padding=ft.padding.symmetric(horizontal=14, vertical=10),
    )


def empty_state(icon: str, heading: str, body: str = "", action: ft.Control | None = None) -> ft.Container:
    controls: list[ft.Control] = [
        ft.Container(
            content=ft.Icon(icon, size=26, color=PALETTE["brand"]),
            width=58,
            height=58,
            bgcolor=PALETTE["brand_soft"],
            border_radius=18,
            alignment=ft.alignment.center,
        ),
        title(heading, 16),
    ]
    if body:
        controls.append(text(body, 13, PALETTE["muted"], text_align=ft.TextAlign.CENTER))
    if action:
        controls.append(ft.Container(content=action, margin=ft.margin.only(top=6)))
    return ft.Container(
        content=ft.Column(controls, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
        padding=ft.padding.symmetric(horizontal=20, vertical=32),
        border=ft.border.all(1, PALETTE["line"]),
        border_radius=18,
        bgcolor=PALETTE["surface"],
    )


def loading_view(label: str = "جاري التحميل...") -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [ft.ProgressRing(width=32, height=32, color=PALETTE["brand"], stroke_width=3), text(label, 13, PALETTE["muted"])],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        ),
        alignment=ft.alignment.center,
        padding=50,
        expand=True,
    )


def info_row(label: str, value: str, bold: bool = False) -> ft.Row:
    return ft.Row(
        [
            text(label, 12, PALETTE["muted"]),
            text(value, 13, PALETTE["ink"], ft.FontWeight.W_700 if bold else ft.FontWeight.W_500, text_align=ft.TextAlign.LEFT),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )


def section_header(heading: str, subtitle: str | None = None, action: ft.Control | None = None) -> ft.Row:
    left = ft.Column([title(heading, 16), text(subtitle or "", 12, PALETTE["muted"])] if subtitle else [title(heading, 16)], spacing=2, expand=True)
    controls: list[ft.Control] = [left]
    if action:
        controls.append(action)
    return ft.Row(controls, vertical_alignment=ft.CrossAxisAlignment.CENTER)


def pill_badge(label: str, bg: str, fg: str, icon: str | None = None) -> ft.Container:
    children: list[ft.Control] = []
    if icon:
        children.append(ft.Icon(icon, size=13, color=fg))
    children.append(ft.Text(label, size=11, weight=ft.FontWeight.W_700, color=fg))
    return ft.Container(
        content=ft.Row(children, spacing=4, tight=True),
        bgcolor=bg,
        border_radius=999,
        padding=ft.padding.symmetric(horizontal=10, vertical=5),
    )


def icon_box(icon: str | None = None, *, emoji: str | None = None, bg: str | None = None, fg: str | None = None, size: int = 52, radius: int = 16) -> ft.Container:
    if emoji:
        content: ft.Control = ft.Text(emoji, size=int(size * 0.48))
    else:
        content = ft.Icon(icon or ft.Icons.STAR, size=int(size * 0.46), color=fg or PALETTE["brand"])
    return ft.Container(
        content=content,
        width=size,
        height=size,
        bgcolor=bg or PALETTE["brand_soft"],
        border_radius=radius,
        alignment=ft.alignment.center,
    )


def hero_banner(heading_text: str, subtitle_text: str = "", eyebrow_text: str = "شاهين", icon_text: str = "🦅", chips: list[str] | None = None, trailing: ft.Control | None = None) -> ft.Container:
    header_row = ft.Row(
        [
            ft.Container(
                content=ft.Image(src_base64=FALCON_LOGO_B64, width=42, height=42, fit=ft.ImageFit.CONTAIN) if icon_text == "🦅" else ft.Text(icon_text, size=27),
                width=60,
                height=60,
                bgcolor="#1affffff",
                border_radius=18,
                alignment=ft.alignment.center,
            ),
            ft.Column(
                [
                    ft.Text(eyebrow_text, size=11, weight=ft.FontWeight.W_700, color="#ffd2b8"),
                    ft.Text(heading_text, size=20, weight=ft.FontWeight.W_800, color="#ffffff"),
                    ft.Text(subtitle_text, size=12, color="#c7ffffff") if subtitle_text else ft.Container(),
                ],
                spacing=2,
                expand=True,
            ),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=12,
    )
    children: list[ft.Control] = [header_row]
    if chips:
        children.append(
            ft.Row(
                [
                    ft.Container(
                        content=ft.Text(chip, size=11, weight=ft.FontWeight.W_700, color="#ffffff"),
                        bgcolor="#1affffff",
                        border=ft.border.all(1, "#21ffffff"),
                        border_radius=999,
                        padding=ft.padding.symmetric(horizontal=11, vertical=5),
                    )
                    for chip in chips
                ],
                spacing=7,
                wrap=True,
            )
        )
    if trailing:
        children.append(trailing)
    return ft.Container(
        content=ft.Column(children, spacing=13),
        gradient=ft.LinearGradient(colors=["#173442", "#1d4c5d", PALETTE["brand"]], stops=[0, 0.58, 1], begin=ft.alignment.top_right, end=ft.alignment.bottom_left),
        border_radius=22,
        padding=20,
    )


def stat_tile(label: str, value: str, icon: str | None = None, tone: str | None = None) -> ft.Container:
    tone = tone or PALETTE["brand"]
    icon_value = icon or ft.Icons.STAR
    bg = PALETTE["brand_soft"]
    if tone == PALETTE["teal"]:
        bg = PALETTE["teal_soft"]
    elif tone == PALETTE["success"]:
        bg = PALETTE["green_soft"]
    elif tone == PALETTE["warning"]:
        bg = PALETTE["warning_soft"]
    return ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Text(label, size=11, color=PALETTE["muted"], weight=ft.FontWeight.W_600, expand=True),
                        ft.Container(
                            content=ft.Icon(icon_value, size=16, color=tone),
                            width=30,
                            height=30,
                            bgcolor=bg,
                            border_radius=9,
                            alignment=ft.alignment.center,
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(value, size=17, weight=ft.FontWeight.W_800, color=PALETTE["ink"]),
            ],
            spacing=6,
        ),
        bgcolor=PALETTE["surface"],
        border=ft.border.all(1, PALETTE["line"]),
        border_radius=16,
        padding=12,
        expand=True,
    )
