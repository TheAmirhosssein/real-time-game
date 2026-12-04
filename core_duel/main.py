"""Core Duel entry point — ScreenManager, theme tokens, cloud client wiring."""

from __future__ import annotations

from pathlib import Path

from kivy.config import Config

Config.set("graphics", "width", "1280")
Config.set("graphics", "height", "720")
Config.set("graphics", "minimum_width", "960")
Config.set("graphics", "minimum_height", "540")
Config.set("input", "mouse", "mouse,disable_multitouch")

from kivy.app import App
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.uix.screenmanager import FadeTransition, ScreenManager

from core_duel.core.engine import GameEngine
from core_duel.core.entities import PlayerCore
from core_duel.core.telemetry import TelemetryBuffer
from core_duel.palette import THEME
from core_duel.services.api_client import CloudSocket, GameAPI, RemoteAuth, RemoteMatchmaking
from core_duel.ui.game_screen import GameScreen
from core_duel.ui.lobby_screen import LobbyScreen
from core_duel.ui.login_screen import LoginScreen
from core_duel.ui.register_screen import RegisterScreen
from core_duel.ui.fonts import register_fonts
from core_duel.ui.lobby_widgets import (
    ArenaMapPreview,
    ArenaTab,
    EmberBackdrop,
    HexPortrait,
    Keycap,
    LcdReadout,
    LogoutArcade,
    NeonPanel,
    PixelSprite,
    RadarSweep,
    StatusPill,
    TacticalButton,
    TacticalSpinner,
    TacticalSpinnerOption,
)
from core_duel.ui.widgets import ArenaBackdrop, CyberButton, CyberInput, PanelCard, PasswordField

register_fonts()
Factory.register("CyberButton", cls=CyberButton)
Factory.register("CyberInput", cls=CyberInput)
Factory.register("PanelCard", cls=PanelCard)
Factory.register("PasswordField", cls=PasswordField)
Factory.register("ArenaBackdrop", cls=ArenaBackdrop)
Factory.register("ArenaMapPreview", cls=ArenaMapPreview)
Factory.register("ArenaTab", cls=ArenaTab)
Factory.register("EmberBackdrop", cls=EmberBackdrop)
Factory.register("HexPortrait", cls=HexPortrait)
Factory.register("Keycap", cls=Keycap)
Factory.register("LcdReadout", cls=LcdReadout)
Factory.register("LogoutArcade", cls=LogoutArcade)
Factory.register("NeonPanel", cls=NeonPanel)
Factory.register("PixelSprite", cls=PixelSprite)
Factory.register("RadarSweep", cls=RadarSweep)
Factory.register("StatusPill", cls=StatusPill)
Factory.register("TacticalButton", cls=TacticalButton)
Factory.register("TacticalSpinner", cls=TacticalSpinner)
Factory.register("TacticalSpinnerOption", cls=TacticalSpinnerOption)

UI_DIR = Path(__file__).resolve().parent / "ui"


class CoreDuelApp(App):
    title = "CORE DUEL // 1V1"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.theme = THEME
        self.api = GameAPI()
        self.auth = RemoteAuth(self.api)
        self.matchmaking = RemoteMatchmaking(self.api)
        self.current_user = None
        self.match_session = None
        self._sm = None

    def build(self):
        for name in (
            "theme.kv",
            "login_screen.kv",
            "register_screen.kv",
            "lobby_screen.kv",
        ):
            Builder.load_file(str(UI_DIR / name))
        sm = ScreenManager(transition=FadeTransition(duration=0.18))
        sm.add_widget(LoginScreen(name="login_screen"))
        sm.add_widget(RegisterScreen(name="register_screen"))
        sm.add_widget(LobbyScreen(name="lobby_screen"))
        sm.add_widget(GameScreen(name="game_screen"))
        self._sm = sm
        return sm

    def enter_lobby(self, user: dict):
        self.current_user = user
        if self._sm:
            self._sm.current = "lobby_screen"

    def start_match(
        self,
        match_id: str,
        opponent: dict,
        mode: str,
        arena_preset: str,
        is_host: bool,
        room_endpoint: str | None = None,
    ) -> None:
        me = self.current_user
        assert me is not None
        if mode in ("local", "bot") or is_host:
            left, right = me, opponent
        else:
            left, right = opponent, me
        p1 = PlayerCore(
            user_id=left["user_id"],
            callsign=left["username"],
            x=220,
            y=360,
            score=left["score"],
        )
        p2 = PlayerCore(
            user_id=right["user_id"],
            callsign=right["username"],
            x=1060,
            y=360,
            score=right["score"],
        )
        engine = GameEngine(
            p1,
            p2,
            arena_preset=arena_preset,
            bot_controlled_p2=(mode == "bot"),
        )
        engine.reset_positions()
        telemetry = TelemetryBuffer(
            match_id,
            flush_rows=lambda rows: self.api.post_logs(match_id, rows),
        )
        net = None
        if mode == "net":
            net = CloudSocket()
            net.connect(self.api.ws_match_url(match_id))

        self.match_session = {
            "engine": engine,
            "telemetry": telemetry,
            "mode": mode,
            "match_id": match_id,
            "is_host": is_host,
            "net": net,
        }
        if self._sm:
            self._sm.current = "game_screen"

    def on_stop(self):
        if self.current_user:
            self.matchmaking.cancel(self.current_user["user_id"])


def main() -> None:
    CoreDuelApp().run()


if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    main()
