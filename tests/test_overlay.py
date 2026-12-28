import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from ui.overlay import OverlayWindow

EXPRESSIONS = ["normal", "happy", "wink", "blush", "love", "sad"]


def main() -> None:
    app = QApplication(sys.argv)
    overlay = OverlayWindow()
    overlay.finished.connect(app.quit)

    overlay.show_character()
    for i, name in enumerate(EXPRESSIONS):
        def change(n=name):
            print("expression:", n)
            overlay.set_expression(n)
        QTimer.singleShot(1500 + i * 1800, change)

    QTimer.singleShot(1500 + len(EXPRESSIONS) * 1800 + 1000, overlay.hide_character)
    app.exec()
    print("Overlay OK")


if __name__ == "__main__":
    main()