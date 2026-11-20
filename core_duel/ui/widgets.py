"""Reusable cyber-arcade controls."""

from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from core_duel.palette import (
    ACCENT_CYAN,
    BG_VOID,
    BORDER_CONDUIT,
    SURFACE_ELEVATED,
    TEXT_MUTED,
    TEXT_PRIMARY,
)
from core_duel.ui.fonts import FONT_DISPLAY, FONT_MONO, FONT_UI


class CyberButton(Button):
    bg_color = ListProperty(list(SURFACE_ELEVATED))
    border_color = ListProperty(list(BORDER_CONDUIT))
    radius_dp = NumericProperty(6)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = TEXT_PRIMARY
        self.bold = True
        self.font_name = FONT_DISPLAY
        self.halign = "center"
        self.valign = "middle"
        self.padding = (0, 0)
        self.bind(
            pos=self._redraw,
            size=self._layout_text,
            bg_color=self._redraw,
            border_color=self._redraw,
            state=self._redraw,
        )
        self._layout_text()
        self._redraw()

    def _layout_text(self, *_args):
        self.text_size = self.size
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        r = float(self.radius_dp)
        bg = list(self.bg_color)
        if self.state == "down":
            bg = [c * 0.75 for c in bg[:3]] + [bg[3] if len(bg) > 3 else 1]
        with self.canvas.before:
            Color(*bg)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
            Color(*self.border_color)
            Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, r),
                width=1.1,
            )


class CyberInput(TextInput):
    border_color = ListProperty(list(BORDER_CONDUIT))

    def __init__(self, **kwargs):
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("foreground_color", TEXT_PRIMARY)
        kwargs.setdefault("cursor_color", TEXT_PRIMARY)
        kwargs.setdefault("hint_text_color", TEXT_MUTED)
        kwargs.setdefault("multiline", False)
        kwargs.setdefault("padding", [16, 14, 16, 14])
        kwargs.setdefault("font_size", "15sp")
        kwargs.setdefault("font_name", FONT_UI)
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_active = ""
        self.bind(pos=self._redraw, size=self._redraw, focus=self._redraw, border_color=self._redraw)
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        from core_duel.palette import ACCENT_CYAN, SURFACE_ELEVATED

        border = ACCENT_CYAN if self.focus else self.border_color
        with self.canvas.before:
            Color(*SURFACE_ELEVATED)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[12])
            Color(*border)
            Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, 12),
                width=1.05,
            )


class PanelCard(BoxLayout):
    bg_color = ListProperty([0.067, 0.094, 0.153, 1])
    border_color = ListProperty(list(BORDER_CONDUIT))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, bg_color=self._redraw, border_color=self._redraw)
        self._redraw()

    def _redraw(self, *_args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.bg_color)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[18])
            Color(*self.border_color)
            Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, 18),
                width=1.05,
            )


class PasswordField(FloatLayout):
    text = StringProperty("")
    hint_text = StringProperty("Password")
    reveal = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.field = CyberInput(
            hint_text=self.hint_text,
            password=True,
            padding=[16, 14, 72, 14],
            font_name=FONT_UI,
        )
        self.field.bind(text=self._on_input)
        self.toggle = Button(
            text="SHOW",
            size_hint=(None, None),
            width=64,
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            color=TEXT_MUTED,
            font_name=FONT_MONO,
            font_size="11sp",
            bold=True,
        )
        self.toggle.bind(on_release=self._toggle)
        self.add_widget(self.field)
        self.add_widget(self.toggle)
        self.bind(pos=self._layout, size=self._layout, hint_text=self._sync_hint)
        self._layout()

    def _sync_hint(self, *_args):
        self.field.hint_text = self.hint_text

    def _on_input(self, _inst, value):
        self.text = value

    def _toggle(self, *_args):
        self.reveal = not self.reveal
        self.field.password = not self.reveal
        self.toggle.text = "HIDE" if self.reveal else "SHOW"

    def _layout(self, *_args):
        self.field.pos = self.pos
        self.field.size = self.size
        self.toggle.size = (64, self.height)
        self.toggle.pos = (self.x + self.width - 64, self.y)


class ArenaBackdrop(Widget):
    """Void + conduit grid + faint reactor glow."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *_args):
        self.canvas.clear()
        with self.canvas:
            Color(*BG_VOID)
            Rectangle(pos=self.pos, size=self.size)
            Color(*BORDER_CONDUIT[:3], 0.28)
            step = 64
            x0, y0 = self.x, self.y
            x1, y1 = self.x + self.width, self.y + self.height
            x = x0
            while x <= x1:
                Line(points=[x, y0, x, y1], width=1)
                x += step
            y = y0
            while y <= y1:
                Line(points=[x0, y, x1, y], width=1)
                y += step
            glow = min(self.width, self.height) * 0.72
            Color(*ACCENT_CYAN[:3], 0.045)
            Ellipse(
                pos=(self.center_x - glow / 2, self.center_y - glow / 2),
                size=(glow, glow),
            )
