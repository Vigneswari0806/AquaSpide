import logging
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap

from character.spider import EXPRESSIONS

log = logging.getLogger(__name__)

ASSET_DIR = Path(__file__).resolve().parent.parent / "assets" / "character"


class SpriteSet:
    """Realistic PNG poses. Missing expression files fall back to 'normal'.

    Each PNG shows the hero hanging upside down, with the feet at the top
    centre of the image (that point is where the web attaches).
    """

    def __init__(self, target_height: int = 300):
        self._sprites: dict[str, QPixmap] = {}
        base = self._load("hang_normal.png", target_height)
        if base is None:
            log.info("No PNG artwork found; using the built-in vector hero")
            return
        self._sprites["normal"] = base
        for name in EXPRESSIONS:
            if name == "normal":
                continue
            pixmap = self._load(f"hang_{name}.png", target_height)
            if pixmap is not None:
                self._sprites[name] = pixmap

    @property
    def available(self) -> bool:
        return "normal" in self._sprites

    def get(self, expression: str) -> QPixmap:
        return self._sprites.get(expression) or self._sprites["normal"]

    @staticmethod
    def _load(filename: str, height: int) -> QPixmap | None:
        path = ASSET_DIR / filename
        if not path.exists():
            return None
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            log.warning("Could not read image %s", path)
            return None
        return pixmap.scaledToHeight(height, Qt.SmoothTransformation)