import logging
import signal
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import QApplication, QMenu, QStyle, QSystemTrayIcon

from core.scheduler import ReminderScheduler
from core.settings import Settings
from core.usage_tracker import UsageTracker
from data.database import Database, app_data_dir
from data.hydration import HydrationTracker
from dialogue.manager import DialogueManager
from ui.overlay import OverlayWindow

log = logging.getLogger("aquaspide")


def fmt_duration(seconds: float) -> str:
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    hours, minutes = divmod(seconds // 60, 60)
    return f"{hours}h {minutes}m" if hours else f"{minutes}m"


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")

    app = QApplication(sys.argv)
    signal.signal(signal.SIGINT, signal.SIG_DFL)  # Ctrl+C kills the app
    app.setQuitOnLastWindowClosed(False)  # tray-only app

    # Only one AquaSpide at a time
    lock = QLockFile(str(app_data_dir() / "aquaspide.lock"))
    if not lock.tryLock(100):
        print("AquaSpide is already running.")
        return 0

    fast = "--fast" in sys.argv
    if fast:
        db = Database(Path(tempfile.mkdtemp()) / "fast.db")  # throwaway DB
        settings = Settings(db)
        settings.set("interval_minutes", 1)
        settings.set("snooze_minutes", 1)
        settings.set("idle_threshold_seconds", 15)
        log.info("FAST TEST MODE: 1-minute interval, temporary database")
    else:
        db = Database()
        settings = Settings(db)

    tracker = UsageTracker(db, settings)
    scheduler = ReminderScheduler(db, settings)
    hydration = HydrationTracker(db, settings)
    dialogue = DialogueManager()
    overlay = OverlayWindow()
    tracker.active_time_added.connect(scheduler.add_active_seconds)

    # ---- tray ----
    tray = QSystemTrayIcon(app.style().standardIcon(QStyle.SP_ComputerIcon))
    tray.setToolTip("AquaSpide is running")

    menu = QMenu()
    state_action = menu.addAction("Status: starting")
    today_action = menu.addAction("Active today: 0m")
    water_action = menu.addAction("Water today: 0")
    next_action = menu.addAction("Next reminder: --")
    for action in (state_action, today_action, water_action, next_action):
        action.setEnabled(False)
    menu.addSeparator()
    pause_action = menu.addAction("Pause reminders")
    test_action = menu.addAction("Show hero now (test)")
    menu.addSeparator()
    menu.addAction("Quit", app.quit)

    def refresh_status() -> None:
        state_action.setText(f"Status: {tracker.state or 'starting'}")
        today_action.setText(f"Active today: {fmt_duration(tracker.today_seconds)}")
        drinks, ml = hydration.today()
        water_action.setText(f"Water today: {drinks} drink(s), {ml} ml")
        if scheduler.is_paused:
            next_action.setText("Next reminder: paused")
        else:
            next_action.setText(
                f"Next reminder in {fmt_duration(scheduler.remaining_seconds)} of active use"
            )

    def toggle_pause() -> None:
        if scheduler.is_paused:
            scheduler.resume()
            pause_action.setText("Pause reminders")
        else:
            scheduler.pause()
            pause_action.setText("Resume reminders")

    menu.aboutToShow.connect(refresh_status)
    pause_action.triggered.connect(toggle_pause)
    tray.setContextMenu(menu)
    tray.show()

    # ---- the hero talks ----
    def show_hero() -> None:
        if overlay.isVisible():
            return
        text, mood = dialogue.next_reminder(allow_flirty=settings.get("flirty_enabled"))
        overlay.show_reminder(text, mood)

    def on_answered(kind: str) -> None:
        if scheduler.is_pending:                 # a real reminder, not a test
            if kind == "drank":
                ml = hydration.log_drink()
                log.info("Drink logged: %d ml", ml)
                scheduler.complete()
            elif kind == "snooze":
                scheduler.snooze()
            else:
                scheduler.complete()
        text, mood = dialogue.reaction(kind)
        overlay.show_reaction(text, mood)

    def on_hero_left() -> None:
        if scheduler.is_pending:                 # safety net: never stay stuck
            scheduler.snooze()

    scheduler.reminder_due.connect(show_hero)
    overlay.answered.connect(on_answered)
    overlay.finished.connect(on_hero_left)
    test_action.triggered.connect(show_hero)

    # ---- clean shutdown ----
    def shutdown() -> None:
        tracker.stop()
        scheduler.stop()
        db.close()
        lock.unlock()
        log.info("AquaSpide stopped")

    app.aboutToQuit.connect(shutdown)

    tracker.start()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())