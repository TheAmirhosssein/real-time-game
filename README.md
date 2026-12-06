# Core Duel

A real-time 1v1 top-down arena game built with **Python**, **Kivy**, **FastAPI**, **WebSockets**, and **PostgreSQL**.

Players pilot glowing energy cores inside a cyber-arcade containment arena, competing in fast-paced 1v1 duels with dash mechanics, projectiles, arena presets, skill-based matchmaking (MMR), and full match telemetry.

---

## Features

- **Unified Identity System:** Register permanent pilot accounts or jump straight in with a one-click temporary **Guest** account.
- **Score-Based Matchmaking (MMR):** Expanding skill-rating queue that matches players with similarly rated opponents.
- **Online & Local 1v1 Modes:** Play over the network via WebSockets or test locally on the same keyboard (`LOCAL 1V1`).
- **60 FPS Real-Time Arena:** Frame-rate-independent delta-time simulation with multiple arena presets (`Standard Containment`, `Twin Pillars`, `Overclocked`), Sudden Death mode, and particle/trail effects.
- **Telemetry & Persistence:** Match outcomes, MMR updates, and player movement/event telemetry persisted in PostgreSQL via SQLAlchemy.
- **Cross-Platform Packaging:** Build scripts included for Linux, Windows, and Android (Buildozer).

---

## Tech Stack

- **Client:** Python 3.12, Kivy 2.3+, `httpx`, `websocket-client`
- **Server:** FastAPI, Uvicorn, WebSockets
- **Database:** PostgreSQL 16, SQLAlchemy 2.0, `psycopg`
- **Deployment & Packaging:** Docker, Docker Compose, PyInstaller, Buildozer (Android)

---

## Project Structure

```text
.
├── core_duel/
│   ├── core/           # Game simulation, entities, 60 FPS engine, telemetry
│   ├── server/         # FastAPI app, WebSocket rooms, matchmaking backend
│   ├── services/       # Auth, API client, networking, DB models, queue
│   ├── ui/             # Kivy screens (.py / .kv), HUD, custom widgets
│   ├── assets/         # Fonts and lobby artwork
│   ├── main.py         # Application entry point
│   └── settings.py     # Configuration and environment loading
├── packaging/          # Linux, Windows, and Android build scripts & specs
├── main.py             # Top-level entry point for PyInstaller / Buildozer
├── Dockerfile          # Backend API container image
├── docker-compose.yml  # PostgreSQL + FastAPI stack
├── buildozer.spec      # Android packaging configuration
├── requirements.txt    # Full client + server dependencies
└── requirements-server.txt
```

---

## Quick Start

### 1. Configure Environment

Copy the example environment file and adjust values if needed:

```bash
cp .env.example .env
```

Default `.env` values:

```env
POSTGRES_USER=coreduel
POSTGRES_PASSWORD=coreduel
POSTGRES_DB=coreduel
DATABASE_URL=postgresql+psycopg://coreduel:coreduel@db:5432/coreduel
CORE_DUEL_API=http://127.0.0.1:8000
```

### 2. Start the Backend (Docker Compose)

```bash
docker compose up --build -d
```

This starts:
- **PostgreSQL 16** on host port `54321`
- **FastAPI Server** on `http://127.0.0.1:8000`

### 3. Run the Game Client

Create a virtual environment, install dependencies, and launch the client:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

---

## Packaging & Builds

Build scripts are located in [`packaging/`](packaging/):

- **Linux:** `./packaging/build_linux.sh`
- **Windows:** `./packaging/build_windows.sh`
- **Android (APK):** `./packaging/build_android.sh` (uses `buildozer.spec`)

---

## Documentation

- [Architecture Decision Record (ADR)](architecture_decision_record_adr.md)
- [Presentation Slides](Core_Duel_Presentation.html)
- [Core Duel Guide (FA)](Core_Duel_Guide_FA.pdf)

---

## License

This project is licensed under the [MIT License](LICENSE).
