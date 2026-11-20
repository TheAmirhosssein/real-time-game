import re

from kivy.app import App
from kivy.clock import Clock
from kivy.properties import ListProperty, StringProperty
from kivy.uix.screenmanager import Screen

from core_duel.palette import STATE_ERROR, STATE_SUCCESS
from core_duel.services.errors import AuthError

CALLSIGN_RE = re.compile(r"^[A-Za-z0-9_]{3,16}$")


class LoginScreen(Screen):
    status_text = StringProperty("")
    status_color = ListProperty(list(STATE_ERROR))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._enter_ev = None

    def on_pre_enter(self, *args):
        self._cancel_enter()
        self.status_text = ""
        self.status_color = list(STATE_ERROR)
        if hasattr(self.ids, "password"):
            self.ids.password.text = ""
            if hasattr(self.ids.password, "field"):
                self.ids.password.field.text = ""
                self.ids.password.reveal = False
                self.ids.password.field.password = True
                self.ids.password.toggle.text = "SHOW"

    def on_leave(self, *args):
        self._cancel_enter()

    def _auth(self):
        return App.get_running_app().auth

    def _cancel_enter(self):
        if self._enter_ev is not None:
            self._enter_ev.cancel()
            self._enter_ev = None

    def _set_status(self, message: str, ok: bool = False) -> None:
        self.status_color = list(STATE_SUCCESS if ok else STATE_ERROR)
        self.status_text = message

    def _validate_credentials(self) -> bool:
        callsign = self.ids.callsign.text.strip()
        password = self.ids.password.text
        if not callsign:
            self._set_status("Enter a callsign to authenticate.")
            return False
        if not CALLSIGN_RE.match(callsign):
            self._set_status("Callsign must be 3–16 letters, numbers, or underscores.")
            return False
        if not password:
            self._set_status("Password required.")
            return False
        return True

    def do_login(self):
        self._cancel_enter()
        if not self._validate_credentials():
            return
        try:
            user = self._auth().login(self.ids.callsign.text, self.ids.password.text)
        except AuthError as exc:
            self._set_status(str(exc))
            return
        self._set_status(
            f"Welcome back, [font=JetBrainsMono]{user['username']}[/font].",
            ok=True,
        )
        self._enter_ev = Clock.schedule_once(
            lambda _dt, u=user: App.get_running_app().enter_lobby(u), 0.45
        )

    def do_guest(self):
        self._cancel_enter()
        try:
            user = self._auth().continue_as_guest()
        except AuthError as exc:
            self._set_status(str(exc))
            return
        self._set_status(
            f"Guest session [font=JetBrainsMono]{user['username']}[/font] online.",
            ok=True,
        )
        self._enter_ev = Clock.schedule_once(
            lambda _dt, u=user: App.get_running_app().enter_lobby(u), 0.7
        )

    def go_register(self):
        self._cancel_enter()
        self.manager.current = "register_screen"
