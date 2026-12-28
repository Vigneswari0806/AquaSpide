import logging

from PySide6.QtCore import QObject, Signal

from core.settings import Settings
from data.database import Database

log = logging.getLogger(__name__)

SAVE_EVERY_S = 30


class ReminderScheduler(QObject):
    """Counts active seconds toward the next reminder.

    Connect UsageTracker.active_time_added -> add_active_seconds.
    Signals:
        reminder_due(): emitted once; call complete() or snooze() afterwards.
    """

    reminder_due = Signal()

    def __init__(self, db: Database, settings: Settings, parent=None):
        super().__init__(parent)
        self._db = db
        self._settings = settings

        self._elapsed = 0.0
        self._snooze_target = 0.0   # 0 = use the normal interval
        self._pending = False       # a reminder is on screen, waiting for a reply
        self._paused = False
        self._unsaved = 0.0
        self._load_state()

    # ---- public API ----
    @property
    def remaining_seconds(self) -> float:
        return max(0.0, self._target_seconds() - self._elapsed)

    @property
    def is_paused(self) -> bool:
        return self._paused

    @property
    def is_pending(self) -> bool:
        return self._pending

    def add_active_seconds(self, seconds: float) -> None:
        if self._paused or self._pending:
            return
        if not self._settings.get("reminders_enabled"):
            return

        self._elapsed += seconds
        if self._elapsed >= self._target_seconds():
            self._fire()
            return

        self._unsaved += seconds
        if self._unsaved >= SAVE_EVERY_S:
            self._save_state()

    def complete(self) -> None:
        """User drank water or dismissed: start a full interval."""
        self._pending = False
        self._snooze_target = 0.0
        self._elapsed = 0.0
        self._save_state()

    def snooze(self) -> None:
        """User asked to be reminded later."""
        self._pending = False
        self._snooze_target = self._settings.get("snooze_minutes") * 60.0
        self._elapsed = 0.0
        self._save_state()

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    def stop(self) -> None:
        self._save_state()

    # ---- internals ----
    def _target_seconds(self) -> float:
        if self._snooze_target > 0:
            return self._snooze_target
        return self._settings.get("interval_minutes") * 60.0

    def _fire(self) -> None:
        self._pending = True
        self._save_state()
        log.info("Reminder due")
        self.reminder_due.emit()

    def _save_state(self) -> None:
        for key, value in (
            ("sched_elapsed", self._elapsed),
            ("sched_snooze_target", self._snooze_target),
        ):
            self._db.execute(
                "INSERT INTO app_state (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )
        self._unsaved = 0.0

    def _load_state(self) -> None:
        rows = {r["key"]: r["value"] for r in self._db.query("SELECT key, value FROM app_state")}
        try:
            self._elapsed = float(rows.get("sched_elapsed", 0))
            self._snooze_target = float(rows.get("sched_snooze_target", 0))
        except ValueError:
            self._elapsed = 0.0
            self._snooze_target = 0.0