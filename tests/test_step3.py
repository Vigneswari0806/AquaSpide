import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QTimer

from core.settings import Settings
from core.usage_tracker import UsageTracker
from data.database import Database


def main() -> None:
    app = QCoreApplication(sys.argv)
    tmp = tempfile.TemporaryDirectory()
    db = Database(Path(tmp.name) / "t.db")
    settings = Settings(db)
    settings.set("idle_threshold_seconds", 5)  # short, for testing

    tracker = UsageTracker(db, settings)
    tracker.state_changed.connect(lambda s: print(f"  -> state: {s}"))
    tracker.start()

    report = QTimer()
    report.setInterval(5000)
    report.timeout.connect(
        lambda: print(f"active so far: {tracker.today_seconds:.0f}s ({tracker.state})")
    )
    report.start()

    QTimer.singleShot(60_000, app.quit)
    print("Running for 60s. Try: move the mouse, stop touching it, press Win+L.")
    app.exec()

    tracker.stop()
    print(f"Done. Total active: {tracker.today_seconds:.0f}s")
    db.close()
    tmp.cleanup()


if __name__ == "__main__":
    main()