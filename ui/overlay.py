import math
import random

from PySide6.QtCore import (
    QAbstractAnimation, QEasingCurve, QPointF, QRect, QRectF, QTimer, Qt,
    QVariantAnimation, Signal,
)
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QGuiApplication, QPainter, QPainterPath, QPen,
)
from PySide6.QtWidgets import QWidget

from character.sprites import SpriteSet
from character.spider import EXPRESSIONS, HEART, _heart_path, draw_spider

INK = QColor("#1c0b0b")
BTN_YES = QColor("#1fa9d6")
BTN_LATER = QColor("#eceff3")

POSE = "dangle"      # "dangle" (upright, holding roses) or "hang" (upside down)


class OverlayWindow(QWidget):
    """Transparent always-on-top window: the hero hangs on a web and talks.

    Signals:
        answered(str): 'drank', 'snooze' or 'dismiss' (user clicked, or timeout)
        finished(): the character has left and the window is hidden
    """

    answered = Signal(str)
    finished = Signal()

    WIDTH = 560
    HEIGHT = 540
    ANCHOR_X = 480            # x of the web (hero hangs on the right side)
    MAX_DROP = 180            # how far the web line extends (pixels)
    SWAY_DEGREES = 6.0
    MARGIN = 24               # gap from the screen edge
    SPRITE_HEIGHT = 300

    BUBBLE_W = 270
    BUBBLE_GAP = 175          # space between the bubble and the web
    BUBBLE_TOP = 130
    PAD = 14
    IDLE_TIMEOUT_MS = 60_000  # no reply for this long = "remind me later"

    def __init__(self):
        super().__init__(
            None,
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool                      # no taskbar button
            | Qt.NoDropShadowWindowHint
            | Qt.WindowDoesNotAcceptFocus,  # clicking never steals focus
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.NoFocus)
        self.setMouseTracking(True)
        self.resize(self.WIDTH, self.HEIGHT)

        self._sprites = SpriteSet(self.SPRITE_HEIGHT)

        self._font = QFont("Segoe UI", 10)
        self._bold = QFont("Segoe UI", 9, QFont.Bold)
        self._small = QFont("Segoe UI", 8)

        self._drop = 0.0
        self._sway = 0.0
        self._phase = 0.0
        self._blink = 0.0
        self._expression = "normal"

        # speech bubble state
        self._text = ""
        self._buttons = False
        self._answered = False
        self._hover = ""
        self._bubble_alpha = 0.0
        self._bubble_rect = QRectF()
        self._text_rect = QRectF()
        self._rects = {"drank": QRectF(), "snooze": QRectF(), "dismiss": QRectF()}

        self._enter = QVariantAnimation(self)
        self._enter.setStartValue(0.0)
        self._enter.setEndValue(1.0)
        self._enter.setDuration(900)
        self._enter.setEasingCurve(QEasingCurve.OutBack)
        self._enter.valueChanged.connect(self._set_drop)
        self._enter.finished.connect(self._on_entered)

        self._swing = QVariantAnimation(self)
        self._swing.setStartValue(0.0)
        self._swing.setEndValue(2 * math.pi)
        self._swing.setDuration(2600)
        self._swing.setLoopCount(-1)
        self._swing.valueChanged.connect(self._set_sway)

        self._exit = QVariantAnimation(self)
        self._exit.setStartValue(1.0)
        self._exit.setEndValue(0.0)
        self._exit.setDuration(650)
        self._exit.setEasingCurve(QEasingCurve.InCubic)
        self._exit.valueChanged.connect(self._set_drop)
        self._exit.finished.connect(self._on_exit_done)

        self._bubble_anim = QVariantAnimation(self)
        self._bubble_anim.setStartValue(0.0)
        self._bubble_anim.setEndValue(1.0)
        self._bubble_anim.setDuration(220)
        self._bubble_anim.valueChanged.connect(self._set_bubble_alpha)

        self._blink_anim = QVariantAnimation(self)
        self._blink_anim.setStartValue(0.0)
        self._blink_anim.setKeyValueAt(0.5, 1.0)
        self._blink_anim.setEndValue(0.0)
        self._blink_anim.setDuration(170)
        self._blink_anim.valueChanged.connect(self._set_blink)
        self._blink_anim.finished.connect(self._schedule_blink)

        self._blink_timer = QTimer(self)
        self._blink_timer.setSingleShot(True)
        self._blink_timer.timeout.connect(self._blink_anim.start)

        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.timeout.connect(lambda: self._answer("snooze"))

    # ---- public API ----
    def show_reminder(self, text: str, expression: str) -> None:
        """Hero drops in and says `text` with the three buttons."""
        self._text = text
        self._buttons = True
        self._answered = False
        self._bubble_alpha = 0.0
        self.set_expression(expression)
        self._compute_layout()
        self.show_character()

    def show_reaction(self, text: str, expression: str) -> None:
        """Replace the bubble text with a reaction (no buttons)."""
        self._text = text
        self._buttons = False
        self.set_expression(expression)
        self._compute_layout()
        self.update()

    def show_character(self) -> None:
        self._exit.stop()
        self._drop = 0.0
        self._sway = 0.0
        self._move_to_corner()
        self.show()
        self._enter.start()
        self._schedule_blink()

    def hide_character(self) -> None:
        if not self.isVisible() or self._exit.state() == QAbstractAnimation.Running:
            return
        self._enter.stop()
        self._idle_timer.stop()
        self._exit.setStartValue(max(self._drop, 0.01))
        self._exit.start()

    def set_expression(self, name: str) -> None:
        self._expression = name if name in EXPRESSIONS else "normal"
        self.update()

    # ---- bubble layout ----
    def _compute_layout(self) -> None:
        fm = QFontMetrics(self._font)
        inner_w = self.BUBBLE_W - 2 * self.PAD
        text_h = fm.boundingRect(
            QRect(0, 0, inner_w, 2000), Qt.TextWordWrap, self._text
        ).height()

        x = self.ANCHOR_X - self.BUBBLE_GAP - self.BUBBLE_W
        y = self.BUBBLE_TOP
        self._text_rect = QRectF(x + self.PAD, y + self.PAD, inner_w, text_h)
        bottom = y + self.PAD + text_h

        rects = {"drank": QRectF(), "snooze": QRectF(), "dismiss": QRectF()}
        if self._buttons:
            row_y = bottom + 10
            bw = (inner_w - 10) / 2
            rects["drank"] = QRectF(x + self.PAD, row_y, bw, 32)
            rects["snooze"] = QRectF(x + self.PAD + bw + 10, row_y, bw, 32)
            rects["dismiss"] = QRectF(x + self.PAD, row_y + 38, inner_w, 18)
            bottom = row_y + 38 + 18
        self._rects = rects
        self._bubble_rect = QRectF(x, y, self.BUBBLE_W, bottom + self.PAD - y)

    def _interactive(self) -> bool:
        return self._buttons and not self._answered and self._bubble_alpha > 0.5

    def _hit(self, pos: QPointF) -> str:
        if not self._interactive():
            return ""
        for key, rect in self._rects.items():
            if rect.contains(pos):
                return key
        return ""

    # ---- answering ----
    def _answer(self, kind: str) -> None:
        if self._answered:
            return
        self._answered = True
        self._idle_timer.stop()
        self._hover = ""
        self.setCursor(Qt.ArrowCursor)
        self.answered.emit(kind)
        QTimer.singleShot(3200, self.hide_character)   # time to read the reaction

    def mouseMoveEvent(self, event) -> None:
        key = self._hit(event.position())
        if key != self._hover:
            self._hover = key
            self.setCursor(Qt.PointingHandCursor if key else Qt.ArrowCursor)
            self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            key = self._hit(event.position())
            if key:
                self._answer(key)

    def leaveEvent(self, event) -> None:
        if self._hover:
            self._hover = ""
            self.update()

    # ---- animation internals ----
    def _move_to_corner(self) -> None:
        screen = QGuiApplication.primaryScreen().availableGeometry()
        x = screen.right() - self.WIDTH - self.MARGIN
        y = screen.top()
        self.move(x, y)

    def _set_drop(self, value) -> None:
        self._drop = float(value)
        self.update()

    def _set_sway(self, angle) -> None:
        self._phase = float(angle)
        self._sway = self.SWAY_DEGREES * math.sin(self._phase)
        self.update()

    def _set_blink(self, value) -> None:
        self._blink = float(value)
        self.update()

    def _set_bubble_alpha(self, value) -> None:
        self._bubble_alpha = float(value)
        self.update()

    def _schedule_blink(self) -> None:
        if self.isVisible() and not self._sprites.available:
            self._blink_timer.start(random.randint(2500, 5000))

    def _on_entered(self) -> None:
        self._swing.start()
        if self._text:
            self._bubble_anim.start()
            if self._buttons:
                self._idle_timer.start(self.IDLE_TIMEOUT_MS)

    def _on_exit_done(self) -> None:
        self._swing.stop()
        self._blink_timer.stop()
        self._blink_anim.stop()
        self._bubble_anim.stop()
        self._idle_timer.stop()
        self._blink = 0.0
        self._bubble_alpha = 0.0
        self._text = ""
        self._buttons = False
        self._hover = ""
        self.setCursor(Qt.ArrowCursor)
        self.hide()
        self.finished.emit()

    # ---- painting ----
    def _draw_hearts(self, p: QPainter, base_y: float) -> None:
        cycle = self._phase / (2 * math.pi)
        for i in range(3):
            t = (cycle + i / 3) % 1.0
            x = (i - 1) * 28 + math.sin(t * 6 + i) * 6
            y = base_y - t * 70
            color = QColor(HEART)
            color.setAlpha(int(255 * (1 - t)))
            p.save()
            p.translate(QPointF(x, y))
            p.setPen(Qt.NoPen)
            p.setBrush(color)
            p.drawPath(_heart_path(5 + 3 * t))
            p.restore()

    def _draw_button(self, p: QPainter, rect: QRectF, label: str,
                     fill: QColor, fg: QColor, hover: bool) -> None:
        p.setPen(QPen(INK, 1.6))
        p.setBrush(fill.lighter(112) if hover else fill)
        p.drawRoundedRect(rect, 10, 10)
        p.setFont(self._bold)
        p.setPen(fg)
        p.drawText(rect, Qt.AlignCenter, label)

    def _paint_bubble(self, p: QPainter) -> None:
        if not self._text or self._bubble_alpha <= 0.0:
            return
        p.save()
        p.setOpacity(self._bubble_alpha)
        b = self._bubble_rect

        p.setPen(Qt.NoPen)                                   # soft shadow
        p.setBrush(QColor(0, 0, 0, 50))
        p.drawRoundedRect(b.translated(3, 4), 16, 16)

        body = QPainterPath()
        body.addRoundedRect(b, 16, 16)
        tail = QPainterPath()                                # points at the hero
        ty = b.top() + 46
        tail.moveTo(b.right() - 1, ty - 10)
        tail.lineTo(b.right() + 14, ty)
        tail.lineTo(b.right() - 1, ty + 10)
        tail.closeSubpath()
        p.setPen(QPen(INK, 2))
        p.setBrush(QColor("#ffffff"))
        p.drawPath(body.united(tail))

        p.setFont(self._font)
        p.setPen(INK)
        p.drawText(self._text_rect, Qt.TextWordWrap | Qt.AlignLeft, self._text)

        if self._buttons:
            self._draw_button(p, self._rects["drank"], "I Drank Water!",
                              BTN_YES, QColor("#ffffff"), self._hover == "drank")
            self._draw_button(p, self._rects["snooze"], "Remind Me Later",
                              BTN_LATER, INK, self._hover == "snooze")
            link = QFont(self._small)
            link.setUnderline(self._hover == "dismiss")
            p.setFont(link)
            p.setPen(QColor("#6b6b6b"))
            p.drawText(self._rects["dismiss"], Qt.AlignCenter, "Dismiss")
        p.restore()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setRenderHint(QPainter.TextAntialiasing)

        p.save()
        p.translate(QPointF(self.ANCHOR_X, 0))      # web is anchored at the top
        p.rotate(self._sway)
        length = self._drop * self.MAX_DROP

        p.setPen(QPen(QColor(0, 0, 0, 120), 3.5))   # web: dark outline + white core
        p.drawLine(QPointF(0, 0), QPointF(0, length))
        p.setPen(QPen(QColor(255, 255, 255, 230), 1.6))
        p.drawLine(QPointF(0, 0), QPointF(0, length))

        p.translate(QPointF(0, length))
        if self._sprites.available:
            sprite = self._sprites.get(self._expression)
            p.drawPixmap(QPointF(-sprite.width() / 2, 0), sprite)
            if self._expression == "love":
                self._draw_hearts(p, sprite.height() * 0.9)
        else:
            if POSE == "hang":
                p.rotate(180)       # drawn upright, so flip him upside down
            draw_spider(p, self._expression, math.sin(self._phase * 3),
                        self._blink, POSE)
        p.restore()

        self._paint_bubble(p)