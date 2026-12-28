from datetime import date, datetime, time, timedelta

from core.settings import Settings
from data.database import Database


class HydrationTracker:
    """Records drinks the user confirms. Nothing is measured automatically."""

    def __init__(self, db: Database, settings: Settings):
        self._db = db
        self._settings = settings

    def log_drink(self, amount_ml: int | None = None) -> int:
        amount = int(amount_ml or self._settings.get("ml_per_tap"))
        self._db.execute(
            "INSERT INTO hydration_log (drank_at, amount_ml) VALUES (?, ?)",
            (datetime.now().isoformat(timespec="seconds"), amount),
        )
        return amount

    def today(self) -> tuple[int, int]:
        """Returns (number of drinks, total ml) for today."""
        start = datetime.combine(date.today(), time.min)
        end = start + timedelta(days=1)
        rows = self._db.query(
            "SELECT COUNT(*) AS n, COALESCE(SUM(amount_ml), 0) AS ml "
            "FROM hydration_log WHERE drank_at >= ? AND drank_at < ?",
            (start.isoformat(timespec="seconds"), end.isoformat(timespec="seconds")),
        )
        return int(rows[0]["n"]), int(rows[0]["ml"])