"""Score-range helpers, queue status, and ELO (K=32)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

ARENA_PRESETS = (
    "Standard Containment",
    "Twin Pillars",
    "Overclocked",
)

ELO_K = 32


@dataclass
class QueueStatus:
    searching: bool
    elapsed: float
    bracket_low: int
    bracket_high: int
    range_limit: int
    matched: bool
    match_id: Optional[str]
    opponent_id: Optional[str]
    is_host: bool
    arena_preset: str
    room_endpoint: Optional[str]


def elo_deltas(winner_score: int, loser_score: int, k: int = ELO_K) -> tuple[int, int]:
    expected = 1.0 / (1.0 + 10 ** ((loser_score - winner_score) / 400.0))
    win_delta = int(round(k * (1.0 - expected)))
    lose_delta = -win_delta
    return win_delta, lose_delta


def search_range_for_elapsed(elapsed: float) -> int:
    if elapsed < 5.0:
        return 100
    if elapsed < 15.0:
        return 250
    return 500
