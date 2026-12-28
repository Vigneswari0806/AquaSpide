import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush, QColor, QPainter, QPainterPath, QPen, QRadialGradient,
)

# ---- Colours: change these to restyle the hero ----
SUIT_LIGHT = QColor("#ff6b6b")
SUIT = QColor("#d62828")
SUIT_DARK = QColor("#8f1414")
NAVY = QColor("#1c0b0b")      # near-black: outlines and dark panels
GOLD = QColor("#e9b949")      # trim: web-shooters, belt, boots
WHITE = QColor("#ffffff")
LENS_LIGHT = QColor("#fff4cf")
LENS = QColor("#ffe29a")      # warm amber glow
LENS_EDGE = QColor("#f0a830")
SHADOW = QColor(70, 0, 10, 95)
CHEEK = QColor(255, 150, 160, 140)
HEART = QColor("#ff3d6e")

EXPRESSIONS = ("normal", "happy", "wink", "blush", "love", "sad")

SCALE = 1.6
HEAD = QPointF(0, -110)

# The hero is drawn UPRIGHT with the origin at the feet (where the web
# attaches). The overlay rotates the painter 180 degrees to hang him, so
# shading is placed to look lit from the upper-left AFTER that rotation.


def draw_spider(p: QPainter, expression: str = "normal",
                wave: float = 0.0, blink: float = 0.0) -> None:
    """wave: -1..1 (waving arm), blink: 0 (open) .. 1 (closed)."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(SCALE, SCALE)
    _draw_web_y(p)
    _draw_legs(p)
    _draw_torso(p)
    _draw_arms(p, wave)
    _draw_head(p)
    _draw_face(p, expression, blink)
    p.restore()


# ---------- helpers ----------
def _pen(color: QColor, width: float, round_cap: bool = True) -> QPen:
    pen = QPen(color, width)
    if round_cap:
        pen.setCapStyle(Qt.RoundCap)
    return pen


def _cel(p: QPainter, path: QPainterPath, dx: float = 6.0, dy: float = 5.0) -> None:
    """Flat cartoon shadow along one edge of a shape."""
    p.save()
    p.setClipPath(path)
    p.setPen(Qt.NoPen)
    p.setBrush(SHADOW)
    p.drawPath(path.subtracted(path.translated(dx, dy)))
    p.restore()


def _shine(p: QPainter, x: float, y: float, rx: float, ry: float,
           angle: float = -25, alpha: int = 90) -> None:
    p.save()
    p.translate(x, y)
    p.rotate(angle)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, alpha))
    p.drawEllipse(QPointF(0, 0), rx, ry)
    p.restore()


def _limb(p: QPainter, a: QPointF, b: QPointF, width: float, fill: QColor) -> None:
    p.setBrush(Qt.NoBrush)
    p.setPen(_pen(NAVY, width + 4.5))
    p.drawLine(a, b)
    p.setPen(_pen(fill, width))
    p.drawLine(a, b)
    off = QPointF(width * 0.2, 0)
    highlight = QColor(SUIT_LIGHT)
    highlight.setAlpha(150)
    p.setPen(_pen(highlight, max(1.5, width * 0.28)))
    p.drawLine(a + off, b + off)


def _web_texture(p: QPainter, clip: QPainterPath, center: QPointF, reach: float) -> None:
    p.save()
    p.setClipPath(clip)
    p.setPen(QPen(QColor(28, 11, 11, 120), 1.1))
    p.setBrush(Qt.NoBrush)
    for deg in range(0, 360, 30):
        r = math.radians(deg)
        p.drawLine(center, QPointF(center.x() + reach * math.cos(r),
                                   center.y() + reach * math.sin(r)))
    for radius in (reach * 0.3, reach * 0.55, reach * 0.8):
        p.drawEllipse(center, radius, radius)
    p.restore()


def _heart_path(s: float) -> QPainterPath:
    path = QPainterPath()
    path.moveTo(0, s * 0.9)
    path.cubicTo(-s * 1.6, -s * 0.2, -s * 0.7, -s * 1.3, 0, -s * 0.5)
    path.cubicTo(s * 0.7, -s * 1.3, s * 1.6, -s * 0.2, 0, s * 0.9)
    return path


# ---------- body ----------
def _draw_web_y(p: QPainter) -> None:
    for sx in (-1, 1):
        a, b = QPointF(sx * 7, -6), QPointF(0, 0)
        p.setPen(_pen(QColor(0, 0, 0, 120), 3.0))
        p.drawLine(a, b)
        p.setPen(_pen(QColor(255, 255, 255, 230), 1.4))
        p.drawLine(a, b)


def _draw_legs(p: QPainter) -> None:
    for sx in (-1, 1):
        hip, knee, ankle = QPointF(sx * 7, -34), QPointF(sx * 8, -20), QPointF(sx * 7, -7)
        _limb(p, hip, knee, 11, SUIT)
        _limb(p, knee, ankle, 10, SUIT)
        boot = QPainterPath()
        boot.addEllipse(QRectF(sx * 7 - 9.5, -10, 19, 11))
        p.setPen(_pen(NAVY, 2.2, False))
        p.setBrush(NAVY)
        p.drawPath(boot)
        p.setPen(_pen(GOLD, 1.8))
        p.drawLine(QPointF(sx * 7 - 6, -10), QPointF(sx * 7 + 6, -10))


def _draw_torso(p: QPainter) -> None:
    body = QPainterPath()
    body.addRoundedRect(QRectF(-15, -70, 30, 38), 12, 12)
    p.setPen(_pen(NAVY, 2.6, False))
    p.setBrush(SUIT)
    p.drawPath(body)
    _cel(p, body)
    _web_texture(p, body, QPointF(0, -52), 26)

    # Dark side panels
    p.setBrush(Qt.NoBrush)
    p.setPen(_pen(NAVY, 2.6))
    for sx in (-1, 1):
        p.drawLine(QPointF(sx * 11, -62), QPointF(sx * 10, -40))

    # Belt
    p.setPen(_pen(NAVY, 2, False))
    p.setBrush(NAVY)
    p.drawRect(QRectF(-15, -37, 30, 5))
    p.setBrush(GOLD)
    p.drawRoundedRect(QRectF(-3.5, -37, 7, 5), 1.5, 1.5)

    # Water-drop emblem
    drop = QPainterPath()
    drop.addEllipse(QPointF(0, -52), 5.2, 5.2)
    tip = QPainterPath()
    tip.moveTo(-4.5, -55)
    tip.lineTo(0, -65)
    tip.lineTo(4.5, -55)
    tip.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(WHITE)
    p.drawPath(drop.united(tip))


def _arm(p: QPainter, sx: int, upper_deg: float, fore_deg: float,
         point: bool = False) -> None:
    r1, r2 = math.radians(upper_deg), math.radians(fore_deg)
    shoulder = QPointF(sx * 15, -64)
    elbow = QPointF(shoulder.x() + sx * 16 * math.sin(r1),
                    shoulder.y() - 16 * math.cos(r1))
    hand = QPointF(elbow.x() + sx * 15 * math.sin(r2),
                   elbow.y() - 15 * math.cos(r2))

    _limb(p, shoulder, elbow, 11, SUIT)
    _limb(p, elbow, hand, 9.5, SUIT)

    # Gold web-shooter band on the wrist
    wrist = QPointF(elbow.x() + (hand.x() - elbow.x()) * 0.6,
                    elbow.y() + (hand.y() - elbow.y()) * 0.6)
    p.setPen(_pen(NAVY, 1.8, False))
    p.setBrush(GOLD)
    p.drawEllipse(wrist, 5.2, 5.2)

    if point:                                            # pointing finger
        d = QPointF(sx * math.sin(r2), -math.cos(r2))
        tip = QPointF(hand.x() + d.x() * 14, hand.y() + d.y() * 14)
        p.setBrush(Qt.NoBrush)
        p.setPen(_pen(NAVY, 9))
        p.drawLine(hand, tip)
        p.setPen(_pen(WHITE, 5.4))
        p.drawLine(hand, tip)

    glove = QPainterPath()
    glove.addEllipse(hand, 8.5, 8.5)
    p.setPen(_pen(NAVY, 2.2, False))
    p.setBrush(WHITE)
    p.drawPath(glove)
    _cel(p, glove, 3.0, 2.5)


def _draw_arms(p: QPainter, wave: float) -> None:
    _arm(p, -1, 45, 85, point=True)
    _arm(p, 1, 55, 70 + 40 * wave)


# ---------- head and face ----------
def _draw_head(p: QPainter) -> None:
    head = QPainterPath()
    head.addEllipse(HEAD, 40, 37)
    p.setPen(_pen(NAVY, 2.8, False))
    p.setBrush(SUIT)
    p.drawPath(head)
    _cel(p, head, 8.0, 7.0)
    _web_texture(p, head, HEAD, 44)
    _shine(p, HEAD.x() + 25, HEAD.y() + 20, 8, 4.5, -35, 80)


def _lens_path() -> QPainterPath:
    path = QPainterPath()
    path.moveTo(-13, -6)
    path.cubicTo(-9, -12, 9, -10, 15, 3)
    path.cubicTo(12, 10, -6, 11, -13, -6)
    path.closeSubpath()
    return path


def _draw_lens(p: QPainter, c: QPointF, sx: int, openness: float,
               mode: str, sad: bool) -> None:
    p.save()
    p.translate(c)
    p.scale(sx, 1.0)                 # mirror for the right eye
    if sad:
        p.rotate(-24)                # inner corners tilt up: worried
    p.scale(1.0, openness)

    glow = QRadialGradient(QPointF(-3, -3), 18)
    glow.setColorAt(0.0, LENS_LIGHT)
    glow.setColorAt(0.6, LENS)
    glow.setColorAt(1.0, LENS_EDGE)
    p.setPen(_pen(NAVY, 2.4, False))
    p.setBrush(QBrush(glow))
    p.drawPath(_lens_path())

    p.setPen(Qt.NoPen)
    if mode == "heart":
        p.setBrush(HEART)
        p.save()
        p.translate(1, 0)
        p.drawPath(_heart_path(5.5))
        p.restore()
    elif openness > 0.5:
        p.setBrush(QColor(255, 255, 255, 225))
        p.drawEllipse(QPointF(-3, -4), 5.5, 3.2)             # big shine
        p.drawEllipse(QPointF(7, 3), 1.5, 1.5)               # tiny shine
    p.restore()


def _draw_happy_eye(p: QPainter, c: QPointF) -> None:
    arc = QPainterPath()
    arc.moveTo(c.x() - 10, c.y() + 4)
    arc.quadTo(c.x(), c.y() - 13, c.x() + 10, c.y() + 4)
    p.setBrush(Qt.NoBrush)
    for color, width in ((NAVY, 6.5), (LENS, 3.6)):
        p.setPen(_pen(color, width))
        p.drawPath(arc)


def _draw_face(p: QPainter, expr: str, blink: float) -> None:
    if expr not in EXPRESSIONS:
        expr = "normal"

    if expr in ("blush", "love", "happy"):
        p.setPen(Qt.NoPen)
        p.setBrush(CHEEK)
        for sx in (-1, 1):
            p.drawEllipse(QPointF(sx * 28, -98), 6.5, 4)

    sad = expr == "sad"
    openness = max(0.15, 1.0 - blink) * (0.85 if sad else 1.0)

    for sx in (-1, 1):
        center = QPointF(sx * 17, -108)
        if expr == "happy" or (expr == "wink" and sx == 1):
            _draw_happy_eye(p, center)
            continue
        mode = "heart" if expr == "love" else "open"
        _draw_lens(p, center, sx, openness, mode, sad)