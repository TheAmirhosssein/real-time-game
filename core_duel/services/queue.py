"""Server-side score-range queue polling and pairing."""

from __future__ import annotations

import time
import uuid
from datetime import datetime
from typing import Any, Optional

from core_duel.services.database import DatabaseManager
from core_duel.services.matchmaking import (
    ARENA_PRESETS,
    QueueStatus,
    search_range_for_elapsed,
)
from core_duel.services.models import Match, MatchmakingQueue


class MatchmakingService:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self._joined_at: dict[str, float] = {}

    def enqueue(self, user: dict[str, Any], arena_preset: str) -> None:
        if arena_preset not in ARENA_PRESETS:
            arena_preset = ARENA_PRESETS[0]
        self._joined_at[user["user_id"]] = time.monotonic()
        self.db.upsert_queue(user["user_id"], user["score"], arena_preset)

    def cancel(self, user_id: str) -> None:
        self._joined_at.pop(user_id, None)
        self.db.delete_queue(user_id)

    def poll(self, user_id: str) -> QueueStatus:
        row = self.db.get_queue(user_id)
        if row is None:
            user = self.db.get_user_by_id(user_id)
            score = user["score"] if user else 1000
            return QueueStatus(
                searching=False,
                elapsed=0.0,
                bracket_low=score,
                bracket_high=score,
                range_limit=100,
                matched=False,
                match_id=None,
                opponent_id=None,
                is_host=False,
                arena_preset=ARENA_PRESETS[0],
                room_endpoint=None,
            )

        elapsed = self._elapsed_seconds(row.user_id, row.joined_at)
        rng = search_range_for_elapsed(elapsed)
        score = int(row.score)

        if row.status == "MATCHED" and row.matched_room_id:
            return self._status_from_matched_row(row, elapsed, rng, score)

        self.db.try_pair(user_id, score, rng, row.arena_preset)
        row = self.db.get_queue(user_id)
        if row and row.status == "MATCHED" and row.matched_room_id:
            return self._status_from_matched_row(row, elapsed, rng, score)

        return QueueStatus(
            searching=True,
            elapsed=elapsed,
            bracket_low=max(0, score - rng),
            bracket_high=score + rng,
            range_limit=rng,
            matched=False,
            match_id=None,
            opponent_id=None,
            is_host=False,
            arena_preset=row.arena_preset if row else ARENA_PRESETS[0],
            room_endpoint=None,
        )

    def _status_from_matched_row(
        self, row: MatchmakingQueue, elapsed: float, rng: int, score: int
    ) -> QueueStatus:
        raw = str(row.matched_room_id)
        match_id, _, endpoint = raw.partition("@")
        match: Optional[Match] = self.db.get_match(match_id)
        opponent_id = None
        is_host = False
        if match:
            if match.player1_id == row.user_id:
                opponent_id = match.player2_id
                is_host = True
            else:
                opponent_id = match.player1_id
                is_host = False
        return QueueStatus(
            searching=False,
            elapsed=elapsed,
            bracket_low=max(0, score - rng),
            bracket_high=score + rng,
            range_limit=rng,
            matched=True,
            match_id=match_id,
            opponent_id=opponent_id,
            is_host=is_host,
            arena_preset=row.arena_preset,
            room_endpoint=endpoint or None,
        )

    def _elapsed_seconds(self, user_id: str, joined_at: datetime | str | None) -> float:
        started = self._joined_at.get(user_id)
        if started is not None:
            return max(0.0, time.monotonic() - started)
        if isinstance(joined_at, datetime):
            return max(0.0, time.time() - joined_at.timestamp())
        return 0.0

    def create_local_match(
        self, user: dict[str, Any], rival: dict[str, Any], arena_preset: str
    ) -> str:
        match_id = str(uuid.uuid4())
        self.db.insert_match(
            match_id=match_id,
            player1_id=user["user_id"],
            player2_id=rival["user_id"],
            p1_score_before=user["score"],
            p2_score_before=rival["score"],
            arena_preset=arena_preset,
        )
        return match_id
