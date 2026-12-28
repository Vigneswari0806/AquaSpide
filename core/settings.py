import json
import logging

from data.database import Database

log = logging.getLogger(__name__)

DEFAULTS: dict = {
    # Reminders
    "reminders_enabled": True,
    "interval_minutes": 120,
    "snooze_minutes": 10,
    "autostart": False,
    "idle_threshold_seconds": 300,
    # Character
    "animations_enabled": True,
    "flirty_enabled": True,
    # Appearance
    "overlay_scale": 100,
    "overlay_position": "top_right",
    # Sound
    "sounds_enabled": True,
    "sound_volume": 70,
    # Hydration
    "ml_per_tap": 250,
    "daily_goal_ml": 2000,
}


class Settings:
    def __init__(self, db: Database):
        self._db = db
        self._cache: dict = dict(DEFAULTS)
        self._load()

    def _load(self) -> None:
        for row in self._db.query("SELECT key, value FROM settings"):
            key = row["key"]
            if key not in DEFAULTS:
                continue
            try:
                self._cache[key] = self._coerce(key, json.loads(row["value"]))
            except (ValueError, TypeError):
                log.warning("Bad stored value for %s, using default", key)

    @staticmethod
    def _coerce(key: str, value):
        target = type(DEFAULTS[key])
        if target is bool:
            if isinstance(value, bool):
                return value
            raise TypeError(f"{key} must be a bool")
        return target(value)

    def get(self, key: str):
        if key not in DEFAULTS:
            raise KeyError(f"Unknown setting: {key}")
        return self._cache[key]

    def set(self, key: str, value) -> None:
        if key not in DEFAULTS:
            raise KeyError(f"Unknown setting: {key}")
        value = self._coerce(key, value)
        self._cache[key] = value
        self._db.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, json.dumps(value)),
        )

    def reset(self) -> None:
        self._db.execute("DELETE FROM settings")
        self._cache = dict(DEFAULTS)