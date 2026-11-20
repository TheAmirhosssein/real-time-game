"""In-memory authoritative arenas ticked by the API process."""

from __future__ import annotations

import asyncio
from typing import Optional

from fastapi import WebSocket

from core_duel.core.engine import GameEngine
from core_duel.core.entities import MATCH_SECONDS, InputState, PlayerCore
from core_duel.core.telemetry import TelemetryBuffer
from core_duel.services.database import DatabaseManager
from core_duel.services.matchmaking import elo_deltas

TICK_HZ = 30.0


class GameRoom:
    def __init__(
        self,
        match_id: str,
        p1: dict,
        p2: dict,
        arena_preset: str,
        db: DatabaseManager,
        bot: bool = False,
    ) -> None:
        self.match_id = match_id
        self.db = db
        self.p1_id = p1["user_id"]
        self.p2_id = p2["user_id"]
        engine = GameEngine(
            PlayerCore(
                user_id=p1["user_id"],
                callsign=p1["username"],
                x=220,
                y=360,
                score=p1["score"],
            ),
            PlayerCore(
                user_id=p2["user_id"],
                callsign=p2["username"],
                x=1060,
                y=360,
                score=p2["score"],
            ),
            arena_preset=arena_preset,
            bot_controlled_p2=bot,
        )
        engine.reset_positions()
        self.engine = engine
        self.inputs: dict[str, InputState] = {
            self.p1_id: InputState(),
            self.p2_id: InputState(),
        }
        self.sockets: dict[str, WebSocket] = {}
        self.telemetry = TelemetryBuffer(match_id, flush_rows=db.insert_movement_logs)
        self.task: Optional[asyncio.Task] = None
        self.lock = asyncio.Lock()
        self.finished = False
        self.p1_delta = 0
        self.p2_delta = 0

    def set_input(self, user_id: str, data: dict) -> None:
        self.inputs[user_id] = InputState(
            move_x=float(data.get("mx") or 0),
            move_y=float(data.get("my") or 0),
            fire=bool(data.get("f")),
            dash=bool(data.get("d")),
            aim_x=data.get("ax"),
            aim_y=data.get("ay"),
        )

    def snapshot(self) -> dict:
        state = self.engine.to_net_state()
        state["p1n"] = self.engine.p1.callsign
        state["p2n"] = self.engine.p2.callsign
        state["p1d"] = self.p1_delta
        state["p2d"] = self.p2_delta
        return state

    async def attach(self, user_id: str, ws: WebSocket) -> None:
        async with self.lock:
            self.sockets[user_id] = ws
            ready = len(self.sockets) >= 2 or self.engine.bot_p2
            should_start = ready and self.task is None and not self.engine.over
        if not ready:
            await ws.send_json({"type": "waiting"})
            return
        await ws.send_json({"type": "state", "s": self.snapshot()})
        if should_start:
            self.task = asyncio.create_task(self.run())

    async def detach(self, user_id: str) -> None:
        async with self.lock:
            self.sockets.pop(user_id, None)

    async def broadcast(self, payload: dict) -> None:
        async with self.lock:
            targets = list(self.sockets.items())
        dead: list[str] = []
        for uid, ws in targets:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(uid)
        for uid in dead:
            await self.detach(uid)

    async def forfeit(self, user_id: str) -> None:
        if self.engine.over:
            return
        self.engine.over = True
        self.engine.winner_id = self.p2_id if user_id == self.p1_id else self.p1_id
        await self._finish()

    async def run(self) -> None:
        dt = 1.0 / TICK_HZ
        try:
            while not self.engine.over:
                p1 = self.inputs.get(self.p1_id, InputState())
                p2 = self.inputs.get(self.p2_id, InputState())
                self.engine.step(dt, p1, p2)
                self.telemetry.record_tick(
                    self.engine.tick,
                    self.engine.p1,
                    self.engine.p2,
                    p1,
                    p2,
                    self.engine.last_events,
                    self.p1_id,
                )
                await self.broadcast({"type": "state", "s": self.snapshot()})
                if self.engine.over:
                    break
                await asyncio.sleep(dt)
            await self._finish()
        finally:
            self.telemetry.flush()

    async def _finish(self) -> None:
        if self.finished:
            return
        self.finished = True
        engine = self.engine
        winner_id = engine.winner_id
        p1, p2 = engine.p1, engine.p2
        if winner_id == p1.user_id:
            self.p1_delta, self.p2_delta = elo_deltas(p1.score, p2.score)
            self.db.apply_match_result(
                p1.user_id, p2.user_id, self.p1_delta, self.p2_delta
            )
        elif winner_id == p2.user_id:
            self.p2_delta, self.p1_delta = elo_deltas(p2.score, p1.score)
            self.db.apply_match_result(
                p2.user_id, p1.user_id, self.p2_delta, self.p1_delta
            )
        duration = (
            MATCH_SECONDS - engine.time_left
            if not engine.sudden_death
            else MATCH_SECONDS
        )
        self.db.finalize_match(
            self.match_id, winner_id, self.p1_delta, self.p2_delta, max(0.0, duration)
        )
        self.telemetry.flush()
        await self.broadcast({"type": "state", "s": self.snapshot(), "final": True})


class RoomHub:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.rooms: dict[str, GameRoom] = {}

    def get(self, match_id: str) -> Optional[GameRoom]:
        return self.rooms.get(match_id)

    def ensure(self, match_id: str, bot: bool = False) -> Optional[GameRoom]:
        if match_id in self.rooms:
            return self.rooms[match_id]
        match = self.db.get_match(match_id)
        if match is None:
            return None
        p1 = self.db.get_user_by_id(match.player1_id)
        p2 = self.db.get_user_by_id(match.player2_id)
        if not p1 or not p2:
            return None
        room = GameRoom(
            match_id,
            p1,
            p2,
            match.arena_preset or "Standard Containment",
            self.db,
            bot=bot,
        )
        self.rooms[match_id] = room
        return room
