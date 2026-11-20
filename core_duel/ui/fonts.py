"""Register Rajdhani, Inter, and JetBrains Mono for the tactical UI."""

from __future__ import annotations

from pathlib import Path

from kivy.core.text import LabelBase

FONTS_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"

FONT_DISPLAY = "Rajdhani"
FONT_UI = "Inter"
FONT_MONO = "JetBrainsMono"
FONT_PIXEL = "PressStart2P"


def register_fonts() -> None:
    raj_reg = FONTS_DIR / "Rajdhani-SemiBold.ttf"
    raj_bold = FONTS_DIR / "Rajdhani-Bold.ttf"
    inter_reg = FONTS_DIR / "Inter-Regular.ttf"
    inter_med = FONTS_DIR / "Inter-Medium.ttf"
    mono = FONTS_DIR / "JetBrainsMono-Regular.ttf"
    if raj_reg.exists():
        LabelBase.register(
            FONT_DISPLAY,
            fn_regular=str(raj_reg),
            fn_bold=str(raj_bold if raj_bold.exists() else raj_reg),
        )
    if inter_reg.exists():
        LabelBase.register(
            FONT_UI,
            fn_regular=str(inter_reg),
            fn_bold=str(inter_med if inter_med.exists() else inter_reg),
        )
    if mono.exists():
        LabelBase.register(FONT_MONO, fn_regular=str(mono))
    pixel = FONTS_DIR / "PressStart2P.ttf"
    if pixel.exists():
        LabelBase.register(FONT_PIXEL, fn_regular=str(pixel))
