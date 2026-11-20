"""FastAPI cloud server: auth, matchmaking, and authoritative 1v1 rooms."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Optional

from fastapi import (
    Depends,
    FastAPI,
    Header,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from core_duel.core.entities import MATCH_SECONDS
from core_duel.server.rooms import RoomHub
from core_duel.services.auth_service import AuthService
from core_duel.services.database import DatabaseManager
from core_duel.services.errors import AuthError
from core_duel.services.matchmaking import ARENA_PRESETS, elo_deltas
from core_duel.services.queue import MatchmakingService

app = FastAPI(title="Core Duel API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db = DatabaseManager()
auth = AuthService(db)
matchmaking = MatchmakingService(db)
hub = RoomHub(db)
SESSIONS: dict[str, str] = {}


def _issue_token(user: dict[str, Any]) -> dict[str, Any]:
    import secrets

    token = secrets.token_urlsafe(32)
    SESSIONS[token] = user["user_id"]
    return {"token": token, "user": user}


def current_user(authorization: Optional[str] = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Sign in required.")
    token = authorization.split(" ", 1)[1].strip()
    user_id = SESSIONS.get(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Session expired. Sign in again.")
    user = db.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Unknown pilot.")
    return user


class RegisterIn(BaseModel):
    callsign: str
    email: str
    password: str
    confirm: str


class LoginIn(BaseModel):
    username: str
    password: str


class QueueIn(BaseModel):
    arena_preset: str = "Standard Containment"


class PracticeIn(BaseModel):
    kind: str = Field(pattern="^(local|bot)$")
    arena_preset: str = "Standard Containment"


class CompleteIn(BaseModel):
    winner_id: Optional[str] = None
    duration_seconds: float = 0.0


class LogsIn(BaseModel):
    rows: list[dict[str, Any]]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/auth/register")
def register(body: RegisterIn) -> dict[str, Any]:
    try:
        user = auth.register(body.callsign, body.email, body.password, body.confirm)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _issue_token(user)


@app.post("/auth/login")
def login(body: LoginIn) -> dict[str, Any]:
    try:
        user = auth.login(body.username, body.password)
    except AuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return _issue_token(user)


@app.post("/auth/guest")
def guest() -> dict[str, Any]:
    try:
        user = auth.continue_as_guest()
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _issue_token(user)


@app.get("/auth/me")
def me(user: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
    fresh = db.get_user_by_id(user["user_id"])
    return fresh or user


@app.get("/users/{user_id}")
def get_user(user_id: str, _: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
    found = db.get_user_by_id(user_id)
    if not found:
        raise HTTPException(status_code=404, detail="Pilot not found.")
    return found


@app.post("/queue")
def enqueue(
    body: QueueIn, user: dict[str, Any] = Depends(current_user)
) -> dict[str, str]:
    matchmaking.enqueue(user, body.arena_preset)
    return {"status": "SEARCHING"}


@app.delete("/queue")
def cancel_queue(user: dict[str, Any] = Depends(current_user)) -> dict[str, str]:
    matchmaking.cancel(user["user_id"])
    return {"status": "IDLE"}


@app.get("/queue")
def queue_status(user: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
    status = matchmaking.poll(user["user_id"])
    return asdict(status)


@app.post("/matches/practice")
def practice(
    body: PracticeIn, user: dict[str, Any] = Depends(current_user)
) -> dict[str, Any]:
    if body.arena_preset not in ARENA_PRESETS:
        preset = ARENA_PRESETS[0]
    else:
        preset = body.arena_preset
    matchmaking.cancel(user["user_id"])
    if body.kind == "bot":
        rival = db.ensure_named_guest("TRAINING_DRONE", score=980)
    else:
        rival = db.ensure_named_guest("Local_Rival", score=1000)
    match_id = matchmaking.create_local_match(user, rival, preset)
    return {
        "match_id": match_id,
        "opponent": rival,
        "arena_preset": preset,
        "kind": body.kind,
    }


@app.get("/matches/{match_id}")
def get_match(
    match_id: str, _: dict[str, Any] = Depends(current_user)
) -> dict[str, Any]:
    match = db.get_match(match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found.")
    return {
        "match_id": match.match_id,
        "player1_id": match.player1_id,
        "player2_id": match.player2_id,
        "winner_id": match.winner_id,
        "p1_score_delta": match.p1_score_delta,
        "p2_score_delta": match.p2_score_delta,
        "duration_seconds": match.duration_seconds,
        "arena_preset": match.arena_preset,
    }


@app.post("/matches/{match_id}/complete")
def complete_match(
    match_id: str, body: CompleteIn, user: dict[str, Any] = Depends(current_user)
) -> dict[str, Any]:
    match = db.get_match(match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found.")
    if user["user_id"] not in (match.player1_id, match.player2_id):
        raise HTTPException(status_code=403, detail="Not your match.")
    if match.winner_id is not None or match.p1_score_delta is not None:
        return get_match(match_id, user)
    p1 = db.get_user_by_id(match.player1_id)
    p2 = db.get_user_by_id(match.player2_id)
    if not p1 or not p2:
        raise HTTPException(status_code=404, detail="Pilot not found.")
    p1_delta = p2_delta = 0
    winner_id = body.winner_id
    if winner_id == p1["user_id"]:
        p1_delta, p2_delta = elo_deltas(p1["score"], p2["score"])
        db.apply_match_result(p1["user_id"], p2["user_id"], p1_delta, p2_delta)
    elif winner_id == p2["user_id"]:
        p2_delta, p1_delta = elo_deltas(p2["score"], p1["score"])
        db.apply_match_result(p2["user_id"], p1["user_id"], p2_delta, p1_delta)
    duration = body.duration_seconds or MATCH_SECONDS
    db.finalize_match(match_id, winner_id, p1_delta, p2_delta, duration)
    return get_match(match_id, user)


@app.post("/matches/{match_id}/logs")
def post_logs(
    match_id: str, body: LogsIn, user: dict[str, Any] = Depends(current_user)
) -> dict[str, str]:
    match = db.get_match(match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found.")
    if user["user_id"] not in (match.player1_id, match.player2_id):
        raise HTTPException(status_code=403, detail="Not your match.")
    rows = [
        (
            row.get("match_id", match_id),
            row["user_id"],
            int(row["tick"]),
            int(row["timestamp_ms"]),
            float(row["pos_x"]),
            float(row["pos_y"]),
            float(row["vel_x"]),
            float(row["vel_y"]),
            float(row["angle"]),
            row.get("action_flags"),
        )
        for row in body.rows
    ]
    db.insert_movement_logs(rows)
    return {"status": "ok"}


@app.websocket("/ws/match/{match_id}")
async def match_socket(websocket: WebSocket, match_id: str, token: str = "") -> None:
    user_id = SESSIONS.get(token)
    if not user_id:
        await websocket.close(code=4401)
        return
    user = db.get_user_by_id(user_id)
    match = db.get_match(match_id)
    if not user or not match or user_id not in (match.player1_id, match.player2_id):
        await websocket.close(code=4403)
        return
    await websocket.accept()
    room = hub.ensure(match_id)
    if room is None:
        await websocket.close(code=4404)
        return
    await room.attach(user_id, websocket)
    try:
        while True:
            message = await websocket.receive_json()
            kind = message.get("type")
            if kind == "input":
                room.set_input(user_id, message.get("i") or {})
            elif kind == "forfeit":
                await room.forfeit(user_id)
    except WebSocketDisconnect:
        await room.detach(user_id)
