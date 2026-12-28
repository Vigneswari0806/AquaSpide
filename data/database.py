import logging
import os
import sqlite3
from pathlib import Path

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS hydration_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    drank_at   TEXT NOT NULL,
    amount_ml  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS usage_daily (
    day             TEXT PRIMARY KEY,
    active_seconds  INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS app_state (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def app_data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / "AquaSpide"
    path.mkdir(parents=True, exist_ok=True)
    return path


class Database:
    """Thin wrapper around one SQLite connection (use from the Qt main thread)."""

    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else app_data_dir() / "aquaspide.db"
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(SCHEMA)
        log.info("Database ready at %s", self.path)

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        with self._conn:  # commits on success, rolls back on error
            return self._conn.execute(sql, params)

    def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        return self._conn.execute(sql, params).fetchall()

    def close(self) -> None:
        self._conn.close()