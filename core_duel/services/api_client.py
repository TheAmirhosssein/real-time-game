"""HTTP + WebSocket client for the Core Duel cloud server."""

from __future__ import annotations

import json
import queue
import threading
from typing import Any, Optional
from urllib.parse import urlparse

import httpx

from core_duel.services.errors import AuthError, GameAPIError
from core_duel.services.matchmaking import ARENA_PRESETS, QueueStatus
from core_duel.settings import API_URL


def _ws_base(http_url: str) -> str:
    parsed = urlparse(http_url)
    scheme = "wss" if parsed.scheme == "https" else "ws"
    return f"{scheme}://{parsed.netloc}"


class GameAPI:
    def __init__(self, base_url: Optional[str] = None) -> None:
        self.base_url = (base_url or API_URL).rstrip("/")
        self.token: Optional[str] = None
        self._http = httpx.Client(base_url=self.base_url, timeout=8.0)

    def _headers(self) -> dict[str, str]:
        if not self.token:
            return {}
        return {"Authorization": f"Bearer {self.token}"}

    def _request(self, method: str, path: str, **kwargs) -> Any:
        try:
            response = self._http.request(method, path, headers=self._headers(), **kwargs)
        except httpx.HTTPError as exc:
            raise GameAPIError("Cannot reach Core Duel server. Is the API running?") from exc
        if response.status_code >= 400:
            detail = "Request failed."
            try:
                payload = response.json()
                detail = str(payload.get("detail", detail))
            except Exception:
                detail = response.text or detail
            if response.status_code in (401, 403):
                raise AuthError(detail)
            raise GameAPIError(detail)
        if response.status_code == 204 or not response.content:
            return None
        return response.json()

    def register(self, callsign: str, email: str, password: str, confirm: str) -> dict[str, Any]:
        data = self._request(
            "POST",
            "/auth/register",
            json={
                "callsign": callsign,
                "email": email,
                "password": password,
                "confirm": confirm,
            },
        )
        self.token = data["token"]
        return data["user"]

    def login(self, username: str, password: str) -> dict[str, Any]:
        data = self._request(
            "POST", "/auth/login", json={"username": username, "password": password}
        )
        self.token = data["token"]
        return data["user"]

    def guest(self) -> dict[str, Any]:
        data = self._request("POST", "/auth/guest")
        self.token = data["token"]
        return data["user"]

    def me(self) -> Optional[dict[str, Any]]:
        try:
            return self._request("GET", "/auth/me")
        except (AuthError, GameAPIError):
            return None

    def get_user(self, user_id: str) -> Optional[dict[str, Any]]:
        try:
            return self._request("GET", f"/users/{user_id}")
        except GameAPIError:
            return None

    def enqueue(self, arena_preset: str) -> None:
        self._request("POST", "/queue", json={"arena_preset": arena_preset})

    def cancel_queue(self) -> None:
        try:
            self._request("DELETE", "/queue")
        except GameAPIError:
            pass

    def queue_status(self) -> dict[str, Any]:
        return self._request("GET", "/queue")

    def practice(self, kind: str, arena_preset: str) -> dict[str, Any]:
        return self._request(
            "POST", "/matches/practice", json={"kind": kind, "arena_preset": arena_preset}
        )

    def get_match(self, match_id: str) -> dict[str, Any]:
        return self._request("GET", f"/matches/{match_id}")

    def complete_match(
        self, match_id: str, winner_id: Optional[str], duration_seconds: float
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/matches/{match_id}/complete",
            json={"winner_id": winner_id, "duration_seconds": duration_seconds},
        )

    def post_logs(self, match_id: str, rows: list[tuple]) -> None:
        if not rows:
            return
        payload = [
            {
                "match_id": r[0],
                "user_id": r[1],
                "tick": r[2],
                "timestamp_ms": r[3],
                "pos_x": r[4],
                "pos_y": r[5],
                "vel_x": r[6],
                "vel_y": r[7],
                "angle": r[8],
                "action_flags": r[9],
            }
            for r in rows
        ]
        self._request("POST", f"/matches/{match_id}/logs", json={"rows": payload})

    def ws_match_url(self, match_id: str) -> str:
        token = self.token or ""
        return f"{_ws_base(self.base_url)}/ws/match/{match_id}?token={token}"


class RemoteAuth:
    def __init__(self, api: GameAPI) -> None:
        self.api = api

    def register(self, callsign: str, email: str, password: str, confirm: str) -> dict[str, Any]:
        try:
            return self.api.register(callsign, email, password, confirm)
        except GameAPIError as exc:
            raise AuthError(str(exc)) from exc

    def login(self, username: str, password: str) -> dict[str, Any]:
        if not username.strip() or not password:
            raise AuthError("Enter callsign and password.")
        try:
            return self.api.login(username, password)
        except GameAPIError as exc:
            raise AuthError(str(exc)) from exc

    def continue_as_guest(self) -> dict[str, Any]:
        try:
            return self.api.guest()
        except GameAPIError as exc:
            raise AuthError(str(exc)) from exc

    def refresh(self, _user_id: str) -> Optional[dict[str, Any]]:
        return self.api.me()


class RemoteMatchmaking:
    def __init__(self, api: GameAPI) -> None:
        self.api = api

    def enqueue(self, _user: dict[str, Any], arena_preset: str) -> None:
        if arena_preset not in ARENA_PRESETS:
            arena_preset = ARENA_PRESETS[0]
        self.api.enqueue(arena_preset)

    def cancel(self, _user_id: str) -> None:
        self.api.cancel_queue()

    def poll(self, _user_id: str) -> QueueStatus:
        data = self.api.queue_status()
        return QueueStatus(
            searching=bool(data.get("searching")),
            elapsed=float(data.get("elapsed") or 0),
            bracket_low=int(data.get("bracket_low") or 0),
            bracket_high=int(data.get("bracket_high") or 0),
            range_limit=int(data.get("range_limit") or 100),
            matched=bool(data.get("matched")),
            match_id=data.get("match_id"),
            opponent_id=data.get("opponent_id"),
            is_host=bool(data.get("is_host")),
            arena_preset=data.get("arena_preset") or ARENA_PRESETS[0],
            room_endpoint=data.get("room_endpoint"),
        )

    def create_practice(self, kind: str, arena_preset: str) -> dict[str, Any]:
        return self.api.practice(kind, arena_preset)


class CloudSocket:
    """Threaded WebSocket with the same drain/send surface as MatchSocket."""

    def __init__(self) -> None:
        self.incoming: queue.Queue[dict[str, Any]] = queue.Queue()
        self.connected = threading.Event()
        self.error: Optional[str] = None
        self._app = None
        self._thread: Optional[threading.Thread] = None

    def connect(self, url: str) -> None:
        from websocket import WebSocketApp

        def on_open(_ws):
            self.connected.set()

        def on_message(_ws, message: str):
            try:
                self.incoming.put(json.loads(message))
            except json.JSONDecodeError:
                pass

        def on_error(_ws, err):
            self.error = str(err)

        def on_close(_ws, _code, _msg):
            self.error = self.error or "peer_disconnected"
            self.connected.clear()

        self._app = WebSocketApp(
            url,
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close,
        )
        self._thread = threading.Thread(
            target=self._app.run_forever, kwargs={"ping_interval": 20}, daemon=True
        )
        self._thread.start()

    def send(self, payload: dict[str, Any]) -> None:
        if self._app is None:
            return
        try:
            self._app.send(json.dumps(payload, separators=(",", ":")))
        except Exception:
            self.error = "peer_disconnected"

    def drain(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        while True:
            try:
                items.append(self.incoming.get_nowait())
            except queue.Empty:
                break
        return items

    def close(self) -> None:
        if self._app is not None:
            try:
                self._app.close()
            except Exception:
                pass
        self.connected.clear()
