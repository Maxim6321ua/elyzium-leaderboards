"""PvP kills and deaths per player (the other boards read the economy and arena data)."""

import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS pvp (
    xuid        TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    kills       INTEGER NOT NULL DEFAULT 0,
    deaths      INTEGER NOT NULL DEFAULT 0,
    updated_at  INTEGER NOT NULL DEFAULT 0
);
"""


class Stats:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.executescript(SCHEMA)
        self.db.commit()

    def close(self) -> None:
        self.db.commit()
        self.db.close()

    def add(self, xuid: str, name: str, kills: int = 0, deaths: int = 0) -> None:
        self.db.execute(
            "INSERT INTO pvp(xuid, name, kills, deaths, updated_at) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT(xuid) DO UPDATE SET name = excluded.name, kills = kills + excluded.kills,"
            " deaths = deaths + excluded.deaths, updated_at = excluded.updated_at",
            (xuid, name, int(kills), int(deaths), int(time.time())),
        )
        self.db.commit()

    def top_kills(self, limit: int = 10) -> list[tuple[str, int, int]]:
        """[(name, kills, deaths)]: most kills first, fewer deaths wins a tie."""
        rows = self.db.execute(
            "SELECT name, kills, deaths FROM pvp WHERE kills > 0 ORDER BY kills DESC, deaths ASC, updated_at ASC LIMIT ?",
            (int(limit),),
        ).fetchall()
        return [(str(r[0]), int(r[1]), int(r[2])) for r in rows]

    def get(self, xuid: str) -> tuple[int, int]:
        row = self.db.execute("SELECT kills, deaths FROM pvp WHERE xuid = ?", (xuid,)).fetchone()
        return (int(row[0]), int(row[1])) if row else (0, 0)
