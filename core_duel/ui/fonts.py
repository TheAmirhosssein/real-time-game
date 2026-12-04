"""Register bundled UI, monospace, and Swiss-arcade display fonts."""

from __future__ import annotations

from pathlib import Path

from kivy.core.text import LabelBase

FONTS_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"

FONT_DISPLAY = "Rajdhani"
FONT_UI = "Inter"
FONT_MONO = "JetBrainsMono"
FONT_PIXEL = "PressStart2P"
FONT_CONDENSED = "ArcadeCondensed"
FONT_SANS = "SwissSans"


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

    cond_reg = FONTS_DIR / "NimbusSansNarrow-Regular.otf"
    cond_bold = FONTS_DIR / "NimbusSansNarrow-Bold.otf"
    cond_bi = FONTS_DIR / "NimbusSansNarrow-BoldOblique.otf"
    if cond_reg.exists():
        LabelBase.register(
            FONT_CONDENSED,
            fn_regular=str(cond_reg),
            fn_bold=str(cond_bold if cond_bold.exists() else cond_reg),
            fn_italic=str(cond_bi if cond_bi.exists() else cond_reg),
            fn_bolditalic=str(cond_bi if cond_bi.exists() else cond_bold),
        )

    sans_reg = FONTS_DIR / "NimbusSans-Regular.otf"
    sans_bold = FONTS_DIR / "NimbusSans-Bold.otf"
    if sans_reg.exists():
        LabelBase.register(
            FONT_SANS,
            fn_regular=str(sans_reg),
            fn_bold=str(sans_bold if sans_bold.exists() else sans_reg),
        )
