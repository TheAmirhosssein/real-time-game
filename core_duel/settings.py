"""Runtime configuration. Load DATABASE_URL from the environment or .env."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://coreduel:coreduel@localhost:5432/coreduel",
)
API_URL = os.getenv("CORE_DUEL_API", "http://127.0.0.1:8000")
API_HOST = os.getenv("CORE_DUEL_API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("CORE_DUEL_API_PORT", "8000"))
