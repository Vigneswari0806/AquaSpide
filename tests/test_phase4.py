import tempfile
from pathlib import Path

from core.settings import Settings
from data.database import Database
from data.hydration import HydrationTracker
from dialogue.manager import DialogueManager


def main() -> None:
    dm = DialogueManager()

    last = None
    for _ in range(40):
        text, mood = dm.next_reminder(True)
        assert text and mood
        assert text != last, "same line twice in a row"
        last = text

    flirty = set(dm.messages_for("flirty"))
    assert flirty, "flirty messages missing"
    for _ in range(60):
        text, _mood = dm.next_reminder(False)
        assert text not in flirty, "flirty line shown while disabled"

    for kind in ("drank", "snooze", "dismiss"):
        text, mood = dm.reaction(kind)
        assert text and mood

    tmp = tempfile.TemporaryDirectory()
    db = Database(Path(tmp.name) / "t.db")
    tracker = HydrationTracker(db, Settings(db))
    assert tracker.today() == (0, 0)
    tracker.log_drink()        # default 250 ml
    tracker.log_drink(300)
    assert tracker.today() == (2, 550), tracker.today()
    db.close()
    tmp.cleanup()
    print("Phase 4 logic OK")


if __name__ == "__main__":
    main()