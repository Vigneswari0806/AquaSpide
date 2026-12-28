import tempfile
from pathlib import Path

from core.settings import Settings
from data.database import Database


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"

        db = Database(path)
        s = Settings(db)
        assert s.get("interval_minutes") == 120
        s.set("interval_minutes", "90")
        s.set("flirty_enabled", False)
        db.close()

        db = Database(path)
        s = Settings(db)
        assert s.get("interval_minutes") == 90
        assert s.get("flirty_enabled") is False

        try:
            s.get("nope")
            raise SystemExit("FAIL: unknown key should raise")
        except KeyError:
            pass

        db.close()
    print("Step 2 OK")


if __name__ == "__main__":
    main()