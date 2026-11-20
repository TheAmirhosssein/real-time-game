"""Arcade-tactical lobby chrome: embers, hex portrait, radar, keycaps, LCD."""

from __future__ import annotations

import math
import random
from pathlib import Path

from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, PushMatrix, PopMatrix, Rectangle, Rotate, RoundedRectangle
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from core_duel.palette import (
    ACCENT_AMBER,
    ACCENT_CYAN,
    BG_VOID,
    BORDER_CONDUIT,
    STATE_ERROR,
    SURFACE_ELEVATED,
    SURFACE_PANEL,
    TEXT_MUTED,
    TEXT_PRIMARY,
)
from core_duel.ui.fonts import FONT_DISPLAY, FONT_PIXEL

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "lobby"


def asset(name: str) -> str:
    return str(ASSETS / name)


class EmberBackdrop(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._sparks = []
        self._clock = None
        self.bind(pos=self._redraw, size=self._redraw)

    def on_parent(self, _inst, parent):
        if parent and self._clock is None:
            self._clock = Clock.schedule_interval(self._tick, 1 / 30)
        elif parent is None and self._clock is not None:
            Clock.unschedule(self._clock)
            self._clock = None

    def _spawn(self, n=2):
        for _ in range(n):
            self._sparks.append(
                {
                    "x": random.random(),
                    "y": -0.05 - random.random() * 0.2,
                    "vy": 0.08 + random.random() * 0.16,
                    "vx": (random.random() - 0.5) * 0.04,
                    "life": 1.0 + random.random(),
                    "r": 1.2 + random.random() * 2.4,
                }
            )

    def _tick(self, dt):
        if len(self._sparks) < 48:
            self._spawn(2)
        alive = []
        for s in self._sparks:
            s["y"] += s["vy"] * dt
            s["x"] += s["vx"] * dt
            s["life"] -= dt * 0.35
            if s["life"] > 0 and s["y"] < 1.15:
                alive.append(s)
        self._sparks = alive
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.clear()
        with self.canvas:
            Color(*BG_VOID)
            Rectangle(pos=self.pos, size=self.size)
            Color(*BORDER_CONDUIT[:3], 0.18)
            step = 48
            x = self.x
            while x <= self.right:
                Line(points=[x, self.y, x, self.top], width=1)
                x += step
            y = self.y
            while y <= self.top:
                Line(points=[self.x, y, self.right, y], width=1)
                y += step
            for s in self._sparks:
                Color(1.0, 0.42, 0.05, max(0.0, min(0.85, s["life"])))
                px = self.x + s["x"] * self.width
                py = self.y + s["y"] * self.height
                Ellipse(pos=(px, py), size=(s["r"], s["r"] * 2.4))


class NeonPanel(BoxLayout):
    border_color = ListProperty(list(ACCENT_CYAN))
    bg_color = ListProperty(list(SURFACE_PANEL))
    radius_dp = NumericProperty(12)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            border_color=self._redraw,
            bg_color=self._redraw,
        )
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        r = float(self.radius_dp)
        with self.canvas.before:
            Color(*self.border_color[:3], 0.22)
            RoundedRectangle(
                pos=(self.x - 2, self.y - 2),
                size=(self.width + 4, self.height + 4),
                radius=[r + 2],
            )
            Color(*self.bg_color)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
            Color(*self.border_color)
            Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, r),
                width=1.25,
            )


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
    source = StringProperty("")
    accent = ListProperty(list(ACCENT_CYAN))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sprite = PixelSprite(source=self.source, size_hint=(0.72, 0.72), pos_hint={"center_x": 0.5, "center_y": 0.5})
        self.add_widget(self.sprite)
        self.bind(pos=self._redraw, size=self._redraw, accent=self._redraw, source=self._sync)
        self._redraw()

    def _sync(self, *_args):
        self.sprite.source = self.source

    def _hex(self, cx, cy, r):
        pts = []
        for i in range(6):
            ang = math.radians(30 + i * 60)
            pts.extend([cx + r * math.cos(ang), cy + r * math.sin(ang)])
        pts.extend(pts[:2])
        return pts

    def _redraw(self, *_args):
        self.canvas.before.clear()
        cx, cy = self.center
        r = min(self.width, self.height) * 0.48
        with self.canvas.before:
            Color(*self.accent[:3], 0.16)
            Line(points=self._hex(cx, cy, r), width=8, cap="none", joint="round")
            Color(*SURFACE_PANEL)
            Line(points=self._hex(cx, cy, r * 0.92), width=r * 0.18, cap="none", joint="round")
            Color(*self.accent)
            Line(points=self._hex(cx, cy, r), width=1.6, cap="none", joint="round")


class RadarSweep(Widget):
    accent = ListProperty(list(ACCENT_AMBER))
    angle = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._clock = None
        self.bind(pos=self._redraw, size=self._redraw, angle=self._redraw, accent=self._redraw)

    def on_parent(self, _inst, parent):
        if parent and self._clock is None:
            self._clock = Clock.schedule_interval(self._spin, 1 / 40)
        elif parent is None and self._clock is not None:
            Clock.unschedule(self._clock)
            self._clock = None

    def _spin(self, dt):
        self.angle = (self.angle + 90 * dt) % 360

    def _redraw(self, *_args):
        self.canvas.clear()
        cx, cy = self.center
        r = min(self.width, self.height) * 0.42
        with self.canvas:
            Color(*self.accent[:3], 0.85)
            for k in (0.33, 0.66, 1.0):
                Line(circle=(cx, cy, r * k), width=1.1)
            Line(points=[cx - r, cy, cx + r, cy], width=1)
            Line(points=[cx, cy - r, cx, cy + r], width=1)
            Color(*self.accent[:3], 0.22)
            PushMatrix()
            Rotate(origin=(cx, cy), angle=self.angle)
            Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2), angle_start=0, angle_end=55)
            PopMatrix()
            Color(*self.accent)
            PushMatrix()
            Rotate(origin=(cx, cy), angle=self.angle)
            Line(points=[cx, cy, cx + r, cy], width=1.4)
            PopMatrix()


class LcdReadout(Label):
    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_PIXEL)
        kwargs.setdefault("font_size", "14sp")
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("color", (1.0, 0.78, 0.18, 1))
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, texture_size=self._fit)
        self._redraw()

    def _fit(self, *_args):
        self.text_size = self.size

    def _redraw(self, *_args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(0.03, 0.04, 0.06, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[6])
            Color(0.16, 0.18, 0.12, 1)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, 6), width=1.2)


class LogoutArcade(ButtonBehavior, Label):
    def __init__(self, **kwargs):
        kwargs.setdefault("text", "LOG OUT  →")
        kwargs.setdefault("font_name", FONT_DISPLAY)
        kwargs.setdefault("font_size", "14sp")
        kwargs.setdefault("bold", True)
        kwargs.setdefault("color", TEXT_PRIMARY)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw)
        self._redraw()

    def on_size(self, *_args):
        self.text_size = self.size

    def _redraw(self, *_args):
        self.canvas.before.clear()
        down = self.state == "down"
        y = self.y - 2 if down else self.y
        with self.canvas.before:
            Color(0.35, 0.05, 0.08, 1)
            RoundedRectangle(pos=(self.x, y - 4), size=self.size, radius=[10])
            Color(0.85 if not down else 0.65, 0.12, 0.16, 1)
            RoundedRectangle(pos=(self.x, y), size=self.size, radius=[10])
            Color(1.0, 0.28, 0.32, 1)
            RoundedRectangle(
                pos=(self.x + 3, y + self.height * 0.45),
                size=(self.width - 6, self.height * 0.42),
                radius=[8],
            )


class Keycap(Label):
    accent = ListProperty(list(ACCENT_CYAN))
    caption = StringProperty("")

    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_PIXEL)
        kwargs.setdefault("font_size", "8sp")
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("color", TEXT_PRIMARY)
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, accent=self._redraw)
        self._redraw()

    def on_size(self, *_args):
        self.text_size = self.size

    def _redraw(self, *_args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.accent[:3], 0.18)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[7])
            Color(*SURFACE_ELEVATED)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[7])
            Color(*self.accent)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, 7), width=1.15)


class TacticalButton(ButtonBehavior, Label):
    bg_color = ListProperty(list(ACCENT_CYAN))
    border_color = ListProperty(list(ACCENT_CYAN))
    radius_dp = NumericProperty(10)

    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_DISPLAY)
        kwargs.setdefault("font_size", "16sp")
        kwargs.setdefault("bold", True)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw, bg_color=self._redraw)
        self._redraw()

    def on_size(self, *_args):
        self.text_size = self.size

    def _redraw(self, *_args):
        self.canvas.before.clear()
        r = float(self.radius_dp)
        bg = list(self.bg_color)
        if self.state == "down":
            bg = [c * 0.78 for c in bg[:3]] + [bg[3] if len(bg) > 3 else 1]
        with self.canvas.before:
            Color(*self.border_color[:3], 0.35)
            RoundedRectangle(pos=(self.x - 1, self.y - 1), size=(self.width + 2, self.height + 2), radius=[r + 1])
            Color(*bg)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
            Color(*self.border_color)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, r), width=1.2)
