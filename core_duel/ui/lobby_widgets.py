"""Handcrafted matte-hardware / Swiss arcade lobby widgets."""

from __future__ import annotations

import math
from pathlib import Path

from kivy.clock import Clock
from kivy.graphics import (
    Color,
    Ellipse,
    Line,
    PopMatrix,
    PushMatrix,
    Rectangle,
    Rotate,
    RoundedRectangle,
    Triangle,
)
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.widget import Widget

from core_duel.core.engine import obstacles_for_preset
from core_duel.core.entities import ARENA_H, ARENA_W
from core_duel.ui.fonts import FONT_CONDENSED, FONT_MONO, FONT_SANS

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "lobby"

# Handcrafted warm obsidian / matte hardware palette (RGBA 0-1)
OBSIDIAN = (0.063, 0.067, 0.078, 1.0)      # #101114
PLATE_BG = (0.094, 0.102, 0.122, 1.0)      # #181A1F
PLATE_RAISED = (0.129, 0.141, 0.169, 1.0)  # #21242B
HAIRLINE = (0.188, 0.204, 0.243, 1.0)      # #30343E
BONE = (0.937, 0.925, 0.902, 1.0)          # #EFECE6
STONE = (0.557, 0.553, 0.537, 1.0)         # #8E8D89
P1_TEAL = (0.169, 0.851, 0.902, 1.0)       # #2BD9E6
P2_ORANGE = (0.949, 0.392, 0.098, 1.0)     # #F26419
SIGNAL_GREEN = (0.204, 0.780, 0.482, 1.0)  # #34C77B
SIGNAL_RED = (0.851, 0.255, 0.255, 1.0)    # #D94141


def asset(name: str) -> str:
    return str(ASSETS / name)


class EmberBackdrop(Widget):
    """Matte obsidian drafting surface with crisp crosshair registration ticks."""

    active = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *_args):
        self.canvas.clear()
        with self.canvas:
            Color(*OBSIDIAN)
            Rectangle(pos=self.pos, size=self.size)

            # Subtle architectural crosshair ticks (handcrafted drafting grid)
            Color(0.24, 0.25, 0.29, 0.35)
            step = 56
            tick = 3.5
            x = self.x + step * 0.5
            while x < self.right:
                y = self.y + step * 0.5
                while y < self.top:
                    Line(points=[x - tick, y, x + tick, y], width=1.0)
                    Line(points=[x, y - tick, x, y + tick], width=1.0)
                    y += step
                x += step


class NeonPanel(BoxLayout):
    """Sharp matte hardware plate with optional solid left/top accent stripe."""

    border_color = ListProperty(list(HAIRLINE))
    bg_color = ListProperty(list(PLATE_BG))
    accent_color = ListProperty([0, 0, 0, 0])
    accent_side = StringProperty("none")  # "left", "top", "none"
    radius_dp = NumericProperty(2)
    glow_alpha = NumericProperty(0.0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            border_color=self._redraw,
            bg_color=self._redraw,
            accent_color=self._redraw,
            accent_side=self._redraw,
            radius_dp=self._redraw,
        )
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        r = float(self.radius_dp)
        with self.canvas.before:
            Color(*self.bg_color)
            if r > 0:
                RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
            else:
                Rectangle(pos=self.pos, size=self.size)

            # Crisp 1px hairline border
            if self.border_color and len(self.border_color) >= 4 and self.border_color[3] > 0:
                Color(*self.border_color)
                if r > 0:
                    Line(rounded_rectangle=(self.x, self.y, self.width, self.height, r), width=1.0)
                else:
                    Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)

            # Optional crisp 3px hardware accent edge
            if self.accent_side != "none" and self.accent_color and self.accent_color[3] > 0:
                Color(*self.accent_color)
                bar = dp(3)
                if self.accent_side == "left":
                    Rectangle(pos=(self.x, self.y), size=(bar, self.height))
                elif self.accent_side == "top":
                    Rectangle(pos=(self.x, self.top - bar), size=(self.width, bar))


class PixelSprite(Image):
    def __init__(self, **kwargs):
        kwargs.setdefault("fit_mode", "contain")
        super().__init__(**kwargs)
        self.mipmap = False
        if self.texture:
            self.texture.mag_filter = "nearest"
            self.texture.min_filter = "nearest"
        self.bind(texture=self._nearest)

    def _nearest(self, *_args):
        if self.texture:
            self.texture.mag_filter = "nearest"
            self.texture.min_filter = "nearest"


class HexPortrait(FloatLayout):
    """Crisp framed pilot avatar plate with subtle left accent bar."""

    source = StringProperty("")
    accent = ListProperty(list(P1_TEAL))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sprite = PixelSprite(
            source=self.source,
            size_hint=(0.82, 0.82),
            pos_hint={"center_x": 0.52, "center_y": 0.5},
        )
        self.add_widget(self.sprite)
        self.bind(pos=self._redraw, size=self._redraw, accent=self._redraw, source=self._sync)
        self._redraw()

    def _sync(self, *_args):
        self.sprite.source = self.source

    def _redraw(self, *_args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*PLATE_RAISED)
            Rectangle(pos=self.pos, size=self.size)
            Color(*HAIRLINE)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)
            Color(*self.accent)
            Rectangle(pos=self.pos, size=(dp(2.5), self.height))


class RadarSweep(Widget):
    """Minimalist matte oscilloscope crosshair scanner."""

    accent = ListProperty(list(P2_ORANGE))
    angle = NumericProperty(0)
    active = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._clock = None
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            angle=self._redraw,
            accent=self._redraw,
            active=self._sync_clock,
        )

    def on_parent(self, _inst, parent):
        self._sync_clock()

    def _sync_clock(self, *_args):
        should_run = self.parent is not None and self.active
        if should_run and self._clock is None:
            self._clock = Clock.schedule_interval(self._spin, 1 / 40)
        elif not should_run and self._clock is not None:
            Clock.unschedule(self._clock)
            self._clock = None
        self._redraw()

    def _spin(self, dt):
        self.angle = (self.angle - 110 * dt) % 360

    def _redraw(self, *_args):
        self.canvas.clear()
        cx, cy = self.center
        r = min(self.width, self.height) * 0.40
        if r <= 4:
            return
        col = self.accent if self.active else STONE
        ring_a = 0.55 if self.active else 0.25
        with self.canvas:
            Color(*OBSIDIAN[:3], 0.7)
            Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))

            Color(*col[:3], ring_a)
            Line(circle=(cx, cy, r), width=1.0)
            Color(*col[:3], ring_a * 0.6)
            Line(circle=(cx, cy, r * 0.55), width=1.0)
            Line(points=[cx - r, cy, cx + r, cy], width=1.0)
            Line(points=[cx, cy - r, cx, cy + r], width=1.0)

            if self.active:
                Color(*self.accent[:3], 0.16)
                PushMatrix()
                Rotate(origin=(cx, cy), angle=self.angle)
                Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2), angle_start=0, angle_end=48)
                PopMatrix()

                Color(*self.accent)
                PushMatrix()
                Rotate(origin=(cx, cy), angle=self.angle)
                Line(points=[cx, cy, cx, cy + r], width=1.4)
                PopMatrix()

                pulse = 0.35 + 0.65 * abs(math.sin(math.radians(self.angle * 2)))
                Color(*self.accent[:3], pulse)
                bx, by = cx + r * 0.42, cy + r * 0.28
                Ellipse(pos=(bx - 3, by - 3), size=(6, 6))
            else:
                Color(*STONE[:3], 0.45)
                Ellipse(pos=(cx - 2.5, cy - 2.5), size=(5, 5))


class ArenaMapPreview(Widget):
    """Architectural blueprint floor plan matching the selected arena preset."""

    preset = StringProperty("Standard Containment")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, preset=self._redraw)
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.clear()
        if self.width <= 8 or self.height <= 8:
            return

        pad = dp(10)
        avail_w = max(10.0, self.width - pad * 2)
        avail_h = max(10.0, self.height - pad * 2)
        aspect = ARENA_W / ARENA_H
        if avail_w / avail_h > aspect:
            mw = avail_h * aspect
            mh = avail_h
        else:
            mw = avail_w
            mh = avail_w / aspect
        mx = self.x + (self.width - mw) * 0.5
        my = self.y + (self.height - mh) * 0.5
        sx = mw / ARENA_W
        sy = mh / ARENA_H

        is_overclock = self.preset == "Overclocked"
        wall_col = P2_ORANGE if is_overclock else BONE

        with self.canvas:
            # Matte blueprint backing
            Color(0.071, 0.076, 0.090, 1.0)
            Rectangle(pos=self.pos, size=self.size)
            Color(*HAIRLINE)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)

            # Arena floor
            Color(0.094, 0.102, 0.122, 1.0)
            Rectangle(pos=(mx, my), size=(mw, mh))

            # Clean drafting grid
            Color(0.22, 0.24, 0.28, 0.45)
            for i in range(1, 8):
                gx = mx + mw * (i / 8.0)
                Line(points=[gx, my, gx, my + mh], width=1.0)
            for j in range(1, 5):
                gy = my + mh * (j / 5.0)
                Line(points=[mx, gy, mx + mw, gy], width=1.0)

            # Center line & energy ring
            cx = mx + mw * 0.5
            cy = my + mh * 0.5
            nr = min(mw, mh) * 0.135
            Color(*wall_col[:3], 0.10)
            Ellipse(pos=(cx - nr, cy - nr), size=(nr * 2, nr * 2))
            Color(*wall_col[:3], 0.55)
            Line(circle=(cx, cy, nr), width=1.1)
            Color(*wall_col[:3], 0.85)
            Ellipse(pos=(cx - 2.5, cy - 2.5), size=(5, 5))

            # Obstacles from engine.obstacles_for_preset
            for obs in obstacles_for_preset(self.preset):
                ox = mx + obs.x * sx
                oy = my + obs.y * sy
                orad = max(4.0, obs.radius * min(sx, sy))
                Color(0.18, 0.20, 0.24, 1.0)
                Ellipse(pos=(ox - orad, oy - orad), size=(orad * 2, orad * 2))
                Color(*wall_col[:3], 0.85)
                Line(circle=(ox, oy, orad), width=1.25)

            # P1 spawn (left, teal) & P2 spawn (right, tangerine)
            p1x, p1y = mx + 220.0 * sx, cy
            p2x, p2y = mx + (ARENA_W - 220.0) * sx, cy
            pr = max(4.5, min(mw, mh) * 0.062)

            Color(*P1_TEAL)
            Ellipse(pos=(p1x - pr, p1y - pr), size=(pr * 2, pr * 2))
            Color(*P2_ORANGE)
            Ellipse(pos=(p2x - pr, p2y - pr), size=(pr * 2, pr * 2))

            # Crisp outer containment wall
            Color(*wall_col[:3], 0.78)
            Line(rectangle=(mx, my, mw, mh), width=1.25)


class ArenaTab(ButtonBehavior, Label):
    """Segmented horizontal tab for selecting an arena preset."""

    selected = BooleanProperty(False)
    accent = ListProperty(list(P1_TEAL))

    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_CONDENSED)
        kwargs.setdefault("font_size", "15sp")
        kwargs.setdefault("bold", True)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("shorten", True)
        kwargs.setdefault("max_lines", 1)
        super().__init__(**kwargs)
        self.bind(
            pos=self._redraw,
            size=self._on_resize,
            selected=self._redraw,
            state=self._redraw,
            accent=self._redraw,
        )
        self._on_resize()

    def _on_resize(self, *_args):
        self.text_size = (max(0.0, self.width - dp(8)), self.height)
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        down = self.state == "down"
        if self.selected:
            bg = PLATE_RAISED
            self.color = BONE
        elif down:
            bg = (0.11, 0.12, 0.145, 1.0)
            self.color = BONE
        else:
            bg = (0.075, 0.080, 0.095, 1.0)
            self.color = STONE
        with self.canvas.before:
            Color(*bg)
            Rectangle(pos=self.pos, size=self.size)
            Color(*HAIRLINE)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)
            if self.selected:
                Color(*self.accent)
                Rectangle(pos=(self.x, self.y), size=(self.width, dp(2.5)))


class LcdReadout(Label):
    """Clean tabular stat readout (kept for compatibility)."""

    accent = ListProperty(list(HAIRLINE))

    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_MONO)
        kwargs.setdefault("font_size", "14sp")
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("color", BONE)
        kwargs.setdefault("shorten", True)
        kwargs.setdefault("max_lines", 1)
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._on_resize, accent=self._redraw)
        self._on_resize()

    def _on_resize(self, *_args):
        self.text_size = (max(0.0, self.width - dp(10)), self.height)
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*PLATE_RAISED)
            Rectangle(pos=self.pos, size=self.size)
            Color(*HAIRLINE)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)


class LogoutArcade(ButtonBehavior, Label):
    """Understated matte hardware sign-out button."""

    def __init__(self, **kwargs):
        kwargs.setdefault("text", "SIGN OUT")
        kwargs.setdefault("font_name", FONT_CONDENSED)
        kwargs.setdefault("font_size", "14sp")
        kwargs.setdefault("bold", True)
        kwargs.setdefault("color", STONE)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._on_resize, state=self._redraw)
        self._on_resize()

    def _on_resize(self, *_args):
        self.text_size = (max(0.0, self.width - dp(12)), self.height)
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        down = self.state == "down"
        self.color = BONE if down else STONE
        with self.canvas.before:
            Color(*(SIGNAL_RED if down else (0.11, 0.12, 0.145, 1.0)))
            Rectangle(pos=self.pos, size=self.size)
            Color(*(SIGNAL_RED if down else HAIRLINE))
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)


class Keycap(Label):
    """Minimal tactile keycap badge."""

    accent = ListProperty(list(STONE))

    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_MONO)
        kwargs.setdefault("font_size", "10.5sp")
        kwargs.setdefault("bold", True)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("color", BONE)
        kwargs.setdefault("shorten", True)
        kwargs.setdefault("max_lines", 1)
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._on_resize, accent=self._redraw)
        self._on_resize()

    def _on_resize(self, *_args):
        self.text_size = (max(0.0, self.width - dp(6)), self.height)
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        with self.canvas.before:
            # Subtle 2px physical keycap lip
            Color(0.04, 0.045, 0.055, 1.0)
            RoundedRectangle(pos=(self.x, self.y - 2), size=self.size, radius=[2])
            Color(*PLATE_RAISED)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[2])
            Color(*self.accent[:3], 0.45)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, 2), width=1.0)


class TacticalButton(ButtonBehavior, Label):
    """Flat, sharp-edged tactile arcade switch button."""

    bg_color = ListProperty(list(BONE))
    border_color = ListProperty(list(BONE))
    radius_dp = NumericProperty(2)

    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_CONDENSED)
        kwargs.setdefault("font_size", "18sp")
        kwargs.setdefault("bold", True)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("shorten", True)
        kwargs.setdefault("max_lines", 1)
        super().__init__(**kwargs)
        self.bind(
            pos=self._redraw,
            size=self._on_resize,
            state=self._redraw,
            bg_color=self._redraw,
            border_color=self._redraw,
            disabled=self._redraw,
            radius_dp=self._redraw,
        )
        self._on_resize()

    def _on_resize(self, *_args):
        self.text_size = (max(0.0, self.width - dp(16)), self.height)
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        r = float(self.radius_dp)
        bg = list(self.bg_color)
        border = list(self.border_color)
        down = self.state == "down" and not self.disabled
        y_off = -2 if down else 0
        if self.disabled:
            bg = [0.11, 0.12, 0.145, 0.85]
            border = [0.18, 0.19, 0.22, 0.7]
        elif down:
            bg = [c * 0.82 for c in bg[:3]] + [bg[3] if len(bg) > 3 else 1.0]

        with self.canvas.before:
            # Crisp 3px mechanical shadow lip when raised
            if not self.disabled and not down:
                Color(bg[0] * 0.42, bg[1] * 0.42, bg[2] * 0.42, 1.0)
                RoundedRectangle(pos=(self.x, self.y - 3), size=self.size, radius=[r])
            Color(*bg)
            RoundedRectangle(pos=(self.x, self.y + y_off), size=self.size, radius=[r])
            Color(*border)
            Line(rounded_rectangle=(self.x, self.y + y_off, self.width, self.height, r), width=1.0)


class StatusPill(Label):
    """Sharp flat arcade status stamp."""

    pill_color = ListProperty(list(SIGNAL_GREEN))

    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_CONDENSED)
        kwargs.setdefault("font_size", "13sp")
        kwargs.setdefault("bold", True)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("max_lines", 1)
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._on_resize, pill_color=self._redraw)
        self._on_resize()

    def _on_resize(self, *_args):
        self.text_size = self.size
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.pill_color[:3], 0.12)
            Rectangle(pos=self.pos, size=self.size)
            Color(*self.pill_color[:3], 0.75)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)


class TacticalSpinnerOption(SpinnerOption):
    """Kept for backwards compatibility if referenced."""

    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_SANS)
        kwargs.setdefault("font_size", "14sp")
        kwargs.setdefault("color", BONE)
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        super().__init__(**kwargs)


class TacticalSpinner(Spinner):
    """Kept for backwards compatibility if referenced."""

    border_color = ListProperty(list(HAIRLINE))

    def __init__(self, **kwargs):
        kwargs.setdefault("option_cls", TacticalSpinnerOption)
        super().__init__(**kwargs)
