from kivy.app import App
from kivy.clock import Clock
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.screenmanager import Screen

from core_duel.services.matchmaking import ARENA_PRESETS
from core_duel.ui.lobby_widgets import P2_ORANGE, SIGNAL_GREEN, SIGNAL_RED, STONE


BOT_FALLBACK_SECONDS = 22.0

ARENA_INFO = {
    "Standard Containment": (
        "Open Floor",
        "No cover. Pure movement, aim, and dash timing.",
    ),
    "Twin Pillars": (
        "2 Pillars",
        "Two central columns for cover, peeking, and flanks.",
    ),
    "Overclocked": (
        "4 Pylons  ·  Fast Fire",
        "Corner cover with faster weapon cooldowns.",
    ),
}


class LobbyScreen(Screen):
    callsign = StringProperty("—")
    badge = StringProperty("GUEST")
    badge_line = StringProperty("Guest account")
    mmr_value = StringProperty("1000")
    mmr_text = StringProperty("1000 MMR")
    record_text = StringProperty("0W – 0L")
    searching = BooleanProperty(False)
    opponent_locked = BooleanProperty(False)
    queue_error = BooleanProperty(False)
    selected_arena = StringProperty(ARENA_PRESETS[0])
    arena_tag = StringProperty(ARENA_INFO[ARENA_PRESETS[0]][0])
    arena_desc = StringProperty(ARENA_INFO[ARENA_PRESETS[0]][1])
    link_status = StringProperty("Online  ·  Ready to queue")
    link_color = ListProperty(list(SIGNAL_GREEN))
    queue_status = StringProperty("Pick an arena and start matchmaking.")
    queue_detail = StringProperty("MMR range widens automatically if no match is found.")
    slot1_name = StringProperty("—")
    slot1_meta = StringProperty("1000 MMR")
    slot2_name = StringProperty("Waiting for opponent")
    slot2_meta = StringProperty("Queue for ranked 1v1 or play locally")
    slot2_ready = StringProperty("OPEN")
    slot2_color = ListProperty(list(STONE))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._poll = None
        self._searching = False
        self._bot_armed = False

    def on_pre_enter(self, *args):
        self._refresh_user()
        self._reset_versus()
        if self.selected_arena not in ARENA_PRESETS:
            self.select_arena(ARENA_PRESETS[0])
        else:
            self.select_arena(self.selected_arena)

    def on_leave(self, *args):
        self._stop_poll()
        if self._searching:
            app = App.get_running_app()
            if app and app.current_user:
                app.matchmaking.cancel(app.current_user["user_id"])
            self._searching = False
        self.searching = False

    def _app(self):
        return App.get_running_app()

    def select_arena(self, preset: str):
        if preset not in ARENA_PRESETS or self._searching:
            return
        self.selected_arena = preset
        tag, desc = ARENA_INFO.get(preset, ("1v1 Arena", "Standard 1v1 match."))
        self.arena_tag = tag
        self.arena_desc = desc

    def on_arena_selected(self, preset: str):
        self.select_arena(preset)

    def _refresh_user(self):
        app = self._app()
        user = app.current_user
        if not user:
            return
        fresh = app.auth.refresh(user["user_id"]) or user
        app.current_user = fresh
        self.callsign = fresh["username"]
        self.badge = "GUEST" if fresh["is_guest"] else "RANKED"
        self.badge_line = "Guest account" if fresh["is_guest"] else "Ranked account"
        self.mmr_value = str(fresh["score"])
        self.mmr_text = f"{fresh['score']} MMR"
        self.record_text = f"{fresh['wins']}W – {fresh['losses']}L"
        self.slot1_name = fresh["username"]
        self.slot1_meta = f"{fresh['score']} MMR  ·  {fresh['wins']}W – {fresh['losses']}L"

    def _reset_versus(self):
        self.opponent_locked = False
        self.queue_error = False
        self.slot2_name = "Waiting for opponent"
        self.slot2_meta = "Queue for ranked 1v1 or play locally"
        self.slot2_ready = "OPEN"
        self.slot2_color = list(STONE)
        self.searching = False
        self.queue_status = "Pick an arena and start matchmaking."
        self.queue_detail = "MMR range widens automatically if no match is found."
        self.link_status = "Online  ·  Ready to queue"
        self.link_color = list(SIGNAL_GREEN)

    def _stop_poll(self):
        if self._poll is not None:
            Clock.unschedule(self._poll)
            self._poll = None

    def logout(self):
        self._stop_poll()
        self._searching = False
        self.searching = False
        app = self._app()
        if app.current_user:
            app.matchmaking.cancel(app.current_user["user_id"])
        app.current_user = None
        self.manager.current = "login_screen"

    def find_match(self):
        if self._searching:
            return
        app = self._app()
        user = app.current_user
        if not user:
            return
        self._refresh_user()
        user = app.current_user
        self._searching = True
        self._bot_armed = False
        self.opponent_locked = False
        self.queue_error = False
        preset = self.selected_arena
        try:
            app.matchmaking.enqueue(user, preset)
        except Exception as exc:
            self.queue_error = True
            self.queue_status = f"Could not join queue: {exc}"
            self.queue_detail = "Check your connection or start a Local 1v1 match."
            self.link_status = "Offline  ·  Server unreachable"
            self.link_color = list(SIGNAL_RED)
            self._searching = False
            self.searching = False
            return
        self.queue_status = f"Searching {preset}..."
        self.queue_detail = "0s elapsed  ·  ±100 MMR"
        self.slot2_name = "Searching..."
        self.slot2_meta = "Looking for a nearby opponent"
        self.slot2_ready = "SEARCHING"
        self.slot2_color = list(P2_ORANGE)
        self.searching = True
        self.link_status = f"In queue  ·  {preset}"
        self.link_color = list(P2_ORANGE)
        self._stop_poll()
        self._poll = Clock.schedule_interval(self._on_poll, 0.4)

    def cancel_search(self):
        app = self._app()
        if app.current_user:
            app.matchmaking.cancel(app.current_user["user_id"])
        self._searching = False
        self._stop_poll()
        self._reset_versus()

    def local_match(self):
        app = self._app()
        user = app.current_user
        if not user:
            return
        self.cancel_search()
        session = app.matchmaking.create_practice("local", self.selected_arena)
        app.start_match(
            match_id=session["match_id"],
            opponent=session["opponent"],
            mode="local",
            arena_preset=session["arena_preset"],
            is_host=True,
        )

    def _on_poll(self, _dt):
        app = self._app()
        user = app.current_user
        if not user or not self._searching:
            return
        try:
            status = app.matchmaking.poll(user["user_id"])
        except Exception as exc:
            self.queue_error = True
            self.queue_status = f"Connection hiccup: {exc}"
            self.link_status = "Reconnecting to queue..."
            self.link_color = list(SIGNAL_RED)
            return
        self.queue_error = False
        self.link_status = f"In queue  ·  {status.elapsed:0.0f}s  ({status.bracket_low}–{status.bracket_high} MMR)"
        self.link_color = list(P2_ORANGE)
        self.queue_detail = f"{status.elapsed:0.0f}s elapsed  ·  {status.bracket_low}–{status.bracket_high} MMR"
        self.queue_status = f"Searching {status.arena_preset} (±{status.range_limit})"
        self.slot2_meta = f"{status.bracket_low}–{status.bracket_high} MMR  ·  {status.elapsed:0.0f}s"

        if status.matched and status.opponent_id:
            opponent = app.api.get_user(status.opponent_id)
            if opponent:
                self._lock_opponent(opponent)
                self._stop_poll()
                self._searching = False
                app.start_match(
                    match_id=status.match_id,
                    opponent=opponent,
                    mode="net",
                    arena_preset=status.arena_preset,
                    is_host=status.is_host,
                    room_endpoint=status.room_endpoint,
                )
                return

        if status.elapsed >= BOT_FALLBACK_SECONDS and not self._bot_armed:
            self._bot_armed = True
            self._start_bot_fallback()

    def _lock_opponent(self, opponent):
        self.opponent_locked = True
        self.queue_error = False
        self.slot2_name = opponent["username"]
        self.slot2_meta = f"{opponent['score']} MMR"
        self.slot2_ready = "LOCKED"
        self.slot2_color = list(SIGNAL_GREEN)
        self.searching = False
        self.queue_status = f"Match found against {opponent['username']}."
        self.queue_detail = "Loading arena..."
        self.link_status = "Match ready  ·  Loading arena"
        self.link_color = list(SIGNAL_GREEN)

    def _start_bot_fallback(self):
        app = self._app()
        user = app.current_user
        if not user:
            return
        app.matchmaking.cancel(user["user_id"])
        session = app.matchmaking.create_practice("bot", self.selected_arena)
        self._lock_opponent(session["opponent"])
        self._searching = False
        self._stop_poll()
        app.start_match(
            match_id=session["match_id"],
            opponent=session["opponent"],
            mode="bot",
            arena_preset=session["arena_preset"],
            is_host=True,
        )
