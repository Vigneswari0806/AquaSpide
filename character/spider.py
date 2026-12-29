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
SHADOW = QColor(70, 0, 10, 80)
CHEEK = QColor(255, 150, 160, 140)
HEART = QColor("#ff3d6e")
ROSE = QColor("#ff3b5c")
ROSE_DARK = QColor("#c2183a")
LEAF = QColor("#3aa655")
WRAP = QColor("#fff1dc")

EXPRESSIONS = ("normal", "happy", "wink", "blush", "love", "sad")

SCALE = 1.6
HEAD = QPointF(0, -88)
HEAD_RX, HEAD_RY = 47, 43
LENS_K = 1.25                 # eye size multiplier
HAND = QPointF(56, -100)      # raised hand: where the web attaches (dangle pose)

# The hero is drawn UPRIGHT with the origin at the feet.
#  pose "dangle": hangs from the web by one raised hand, holding roses.
#  pose "hang":   hangs upside down by the boots (overlay flips it 180 degrees).


def draw_spider(p: QPainter, expression: str = "normal", wave: float = 0.0,
                blink: float = 0.0, pose: str = "dangle") -> None:
    """wave: -1..1 (swing/wave), blink: 0 (open) .. 1 (closed)."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(SCALE, SCALE)
    if pose == "dangle":
        _draw_dangling(p, expression, wave, blink)
    else:
        _draw_hanging(p, expression, wave, blink)
    p.restore()


def _draw_hanging(p: QPainter, expression: str, wave: float, blink: float) -> None:
    _draw_web_y(p)
    _draw_legs(p)
    _draw_torso(p)
    _draw_arms(p, wave)
    _draw_head(p)
    _draw_face(p, expression, blink)


def _draw_dangling(p: QPainter, expression: str, wave: float, blink: float) -> None:
    p.translate(-HAND.x(), -HAND.y())       # the raised hand becomes the origin
    p.save()
    p.translate(0, -24)                     # legs swing from the hips
    p.rotate(wave * 8)
    p.translate(0, 24)
    _draw_legs(p)
    p.restore()
    _draw_torso(p)
    _draw_raised_arm(p)
    _draw_head(p)
    _draw_face(p, expression, blink)
    _draw_bouquet_arm(p)
    _draw_raised_glove(p)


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
    p.setPen(_pen(NAVY, width + 4))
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


def _glove(p: QPainter, c: QPointF, r: float) -> None:
    g = QPainterPath()
    g.addEllipse(c, r, r)
    p.setPen(_pen(NAVY, 2.0, False))
    p.setBrush(WHITE)
    p.drawPath(g)
    _cel(p, g, 2.5, 2.0)


# ---------- body (tiny, the head is the star) ----------
def _draw_web_y(p: QPainter) -> None:
    for sx in (-1, 1):
        a, b = QPointF(sx * 7, -6), QPointF(0, 0)
        p.setPen(_pen(QColor(0, 0, 0, 120), 3.0))
        p.drawLine(a, b)
        p.setPen(_pen(QColor(255, 255, 255, 230), 1.4))
        p.drawLine(a, b)


def _draw_legs(p: QPainter) -> None:
    for sx in (-1, 1):
        _limb(p, QPointF(sx * 7, -22), QPointF(sx * 8, -9), 11, SUIT)
        boot = QPainterPath()
        boot.addEllipse(QRectF(sx * 8 - 9.5, -11, 19, 11))
        p.setPen(_pen(NAVY, 2.2, False))
        p.setBrush(NAVY)
        p.drawPath(boot)
        p.setPen(_pen(GOLD, 1.8))
        p.drawLine(QPointF(sx * 8 - 6, -11), QPointF(sx * 8 + 6, -11))


def _draw_torso(p: QPainter) -> None:
    body = QPainterPath()
    body.addRoundedRect(QRectF(-14, -52, 28, 32), 12, 12)
    p.setPen(_pen(NAVY, 2.4, False))
    p.setBrush(SUIT)
    p.drawPath(body)
    _cel(p, body, 5.0, 4.0)
    _web_texture(p, body, QPointF(0, -36), 22)

    # Belt
    p.setPen(_pen(NAVY, 1.8, False))
    p.setBrush(NAVY)
    p.drawRect(QRectF(-14, -26, 28, 4.5))
    p.setBrush(GOLD)
    p.drawRoundedRect(QRectF(-3, -26, 6, 4.5), 1.5, 1.5)

    # Water-drop emblem
    drop = QPainterPath()
    drop.addEllipse(QPointF(0, -34), 4.2, 4.2)
    tip = QPainterPath()
    tip.moveTo(-3.6, -36.5)
    tip.lineTo(0, -44)
    tip.lineTo(3.6, -36.5)
    tip.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(WHITE)
    p.drawPath(drop.united(tip))


# ---------- arms: hanging pose ----------
def _arm(p: QPainter, sx: int, upper_deg: float, fore_deg: float) -> None:
    r1, r2 = math.radians(upper_deg), math.radians(fore_deg)
    shoulder = QPointF(sx * 13, -44)
    elbow = QPointF(shoulder.x() + sx * 13 * math.sin(r1),
                    shoulder.y() - 13 * math.cos(r1))
    hand = QPointF(elbow.x() + sx * 12 * math.sin(r2),
                   elbow.y() - 12 * math.cos(r2))

    _limb(p, shoulder, elbow, 9, SUIT)
    _limb(p, elbow, hand, 8, SUIT)

    wrist = QPointF(elbow.x() + (hand.x() - elbow.x()) * 0.5,
                    elbow.y() + (hand.y() - elbow.y()) * 0.5)
    p.setPen(_pen(NAVY, 1.6, False))
    p.setBrush(GOLD)
    p.drawEllipse(wrist, 4.4, 4.4)                       # web-shooter band
    _glove(p, hand, 7)


def _draw_arms(p: QPainter, wave: float) -> None:
    _arm(p, -1, 75, 85)
    _arm(p, 1, 65, 55 + 40 * wave)


# ---------- arms: dangle pose ----------
def _draw_raised_arm(p: QPainter) -> None:
    """The arm that holds the web (drawn behind the head)."""
    shoulder, elbow = QPointF(13, -46), QPointF(53, -58)
    _limb(p, shoulder, elbow, 9, SUIT)
    _limb(p, elbow, HAND, 8, SUIT)
    band = QPointF(elbow.x() + (HAND.x() - elbow.x()) * 0.55,
                   elbow.y() + (HAND.y() - elbow.y()) * 0.55)
    p.setPen(_pen(NAVY, 1.6, False))
    p.setBrush(GOLD)
    p.drawEllipse(band, 4.4, 4.4)                        # web-shooter band


def _draw_raised_glove(p: QPainter) -> None:
    """Glove and the web wrapped around it (drawn in front of the head)."""
    _glove(p, HAND, 7.5)
    p.setBrush(Qt.NoBrush)
    for color, width in ((QColor(0, 0, 0, 120), 3.6), (QColor(255, 255, 255, 235), 1.8)):
        p.setPen(_pen(color, width))
        p.drawEllipse(QPointF(HAND.x(), HAND.y() + 1), 9.5, 4.6)
    p.setPen(Qt.NoPen)
    p.setBrush(WHITE)
    p.drawEllipse(QPointF(HAND.x(), HAND.y() - 8), 2.6, 2.6)   # knot


def _rose(p: QPainter, cx: float, cy: float, r: float) -> None:
    p.setPen(_pen(NAVY, 1.6, False))
    p.setBrush(ROSE)
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.setPen(_pen(ROSE_DARK, 1.2, False))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(cx, cy), r * 0.62, r * 0.62)
    p.setPen(Qt.NoPen)
    p.setBrush(ROSE_DARK)
    p.drawEllipse(QPointF(cx + r * 0.12, cy), r * 0.25, r * 0.25)


def _draw_bouquet(p: QPainter) -> None:
    """Drawn in local coordinates: origin = the hand, bouquet points up."""
    p.setPen(_pen(NAVY, 1.4, False))                     # leaves
    p.setBrush(LEAF)
    for sx in (-1, 1):
        p.save()
        p.translate(sx * 13, -29)
        p.rotate(sx * 35)
        p.drawEllipse(QPointF(0, 0), 8, 3.6)
        p.restore()

    wrap = QPainterPath()                                # paper cone
    wrap.moveTo(0, 4)
    wrap.lineTo(-14, -29)
    wrap.quadTo(0, -36, 14, -29)
    wrap.closeSubpath()
    p.setPen(_pen(NAVY, 1.8, False))
    p.setBrush(WRAP)
    p.drawPath(wrap)

    p.setPen(_pen(GOLD, 3))                              # ribbon
    p.drawLine(QPointF(-7, -12), QPointF(7, -12))

    for cx, cy in ((-8, -36), (6, -37), (-1, -44)):      # roses
        _rose(p, cx, cy, 7)


def _draw_bouquet_arm(p: QPainter) -> None:
    shoulder, hand = QPointF(-13, -46), QPointF(-18, -24)
    _limb(p, shoulder, hand, 9, SUIT)
    p.save()
    p.translate(hand)
    p.rotate(-30)                                        # tilt the bouquet outward
    _draw_bouquet(p)
    p.restore()
    _glove(p, hand, 7)


# ---------- head and face (big and round) ----------
def _draw_head(p: QPainter) -> None:
    head = QPainterPath()
    head.addEllipse(HEAD, HEAD_RX, HEAD_RY)
    p.setPen(_pen(NAVY, 2.6, False))
    p.setBrush(SUIT)
    p.drawPath(head)
    _cel(p, head, 9.0, 8.0)
    _web_texture(p, head, HEAD, 54)
    _shine(p, HEAD.x() + 28, HEAD.y() + 24, 9, 5, -35, 80)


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
    p.scale(sx * LENS_K, LENS_K)     # mirror for the right eye, and make it big
    if sad:
        p.rotate(-24)                # inner corners tilt up: worried
    p.scale(1.0, openness)

    glow = QRadialGradient(QPointF(-3, -3), 18)
    glow.setColorAt(0.0, LENS_LIGHT)
    glow.setColorAt(0.6, LENS)
    glow.setColorAt(1.0, LENS_EDGE)
    p.setPen(_pen(NAVY, 2.2, False))
    p.setBrush(QBrush(glow))
    p.drawPath(_lens_path())

    p.setPen(Qt.NoPen)
    if mode == "heart":
        p.setBrush(HEART)
        p.save()
        p.translate(1, 0)
        p.drawPath(_heart_path(4.5))
        p.restore()
    elif openness > 0.5:
        p.setBrush(QColor(255, 255, 255, 225))
        p.drawEllipse(QPointF(-3, -4), 5.5, 3.2)             # big shine
        p.drawEllipse(QPointF(7, 3), 1.5, 1.5)               # tiny shine
    p.restore()


def _draw_happy_eye(p: QPainter, c: QPointF) -> None:
    arc = QPainterPath()
    arc.moveTo(c.x() - 13, c.y() + 5)
    arc.quadTo(c.x(), c.y() - 16, c.x() + 13, c.y() + 5)
    p.setBrush(Qt.NoBrush)
    for color, width in ((NAVY, 7), (LENS, 4)):
        p.setPen(_pen(color, width))
        p.drawPath(arc)


def _draw_face(p: QPainter, expr: str, blink: float) -> None:
    if expr not in EXPRESSIONS:
        expr = "normal"

    if expr in ("blush", "love", "happy"):
        p.setPen(Qt.NoPen)
        p.setBrush(CHEEK)
        for sx in (-1, 1):
            p.drawEllipse(QPointF(sx * 35, -70), 7, 4.5)

    sad = expr == "sad"
    openness = max(0.15, 1.0 - blink) * (0.85 if sad else 1.0)

    for sx in (-1, 1):
        center = QPointF(sx * 22, -86)
        if expr == "happy" or (expr == "wink" and sx == 1):
            _draw_happy_eye(p, center)
            continue
        mode = "heart" if expr == "love" else "open"
        _draw_lens(p, center, sx, openness, mode, sad)