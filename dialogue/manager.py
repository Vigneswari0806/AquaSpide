import json
import logging
import random
from collections import deque
from pathlib import Path

log = logging.getLogger(__name__)

MESSAGES_FILE = Path(__file__).resolve().parent / "messages" / "messages.json"

STYLE_MOODS = {
    "flirty": ["wink", "blush", "love"],
    "funny": ["happy", "wink"],
    "friendly": ["happy", "normal"],
    "sarcastic": ["wink", "normal"],
}
REACTION_MOODS = {
    "drank": ["happy", "love", "blush"],
    "snooze": ["wink", "sad"],
    "dismiss": ["normal", "sad"],
}

# Used only if the JSON file is missing or broken, so the app never crashes
FALLBACK = {
    "reminders": {"friendly": ["Hey! Time for a hydration break!"]},
    "reactions": {
        "drank": ["Good job!"],
        "snooze": ["Okay, I'll be back!"],
        "dismiss": ["See you later!"],
    },
}


class DialogueManager:
    """Picks random lines without repeating the last few."""

    def __init__(self, path: Path | str | None = None, remember: int = 8):
        try:
            text = Path(path or MESSAGES_FILE).read_text(encoding="utf-8")
            data = json.loads(text)
            self._reminders: dict[str, list[str]] = data["reminders"]
            self._reactions: dict[str, list[str]] = data["reactions"]
        except (OSError, ValueError, KeyError) as exc:
            log.warning("Could not load messages (%s); using fallback", exc)
            self._reminders = FALLBACK["reminders"]
            self._reactions = FALLBACK["reactions"]
        self._recent: deque[str] = deque(maxlen=remember)

    def messages_for(self, style: str) -> list[str]:
        return list(self._reminders.get(style, []))

    def next_reminder(self, allow_flirty: bool = True) -> tuple[str, str]:
        """Returns (text, mood)."""
        styles = [s for s, lines in self._reminders.items()
                  if lines and (allow_flirty or s != "flirty")]
        if not styles:
            styles = list(self._reminders)
        style = random.choice(styles)
        text = self._pick(self._reminders[style])
        return text, random.choice(STYLE_MOODS.get(style, ["normal"]))

    def reaction(self, kind: str) -> tuple[str, str]:
        """kind: 'drank', 'snooze' or 'dismiss'. Returns (text, mood)."""
        lines = self._reactions.get(kind) or self._reactions["dismiss"]
        return self._pick(lines), random.choice(REACTION_MOODS.get(kind, ["normal"]))

    def _pick(self, lines: list[str]) -> str:
        fresh = [m for m in lines if m not in self._recent] or lines
        choice = random.choice(fresh)
        self._recent.append(choice)
        return choice