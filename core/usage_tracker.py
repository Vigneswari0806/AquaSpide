import ctypes
import logging
import time
from ctypes import wintypes
from datetime import date

from PySide6.QtCore import QObject, Qt, QTimer, Signal

from core.settings import Settings
from data.database import Database

log = logging.getLogger(__name__)

TICK_MS = 1000
SAVE_EVERY_S = 60
MAX_GAP_S = 3  # longer gap between ticks = sleep/hibernate/clock jump

DESKTOP_SWITCHDESKTOP = 0x0100

_user32 = ctypes.windll.user32
_kernel32 = ctypes.windll.kernel32
_kernel32.GetTickCount.restype = wintypes.DWORD
_user32.OpenInputDesktop.restype = wintypes.HANDLE
_user32.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_user32.CloseDesktop.argtypes = [wintypes.HANDLE]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def idle_seconds() -> float:
    """Seconds since the last keyboard/mouse input."""
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not _user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    return ((_kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000.0


def is_session_locked() -> bool:
    """When the PC is locked, Windows won't let us open the input desktop."""
    hdesk = _user32.OpenInputDesktop(0, False, DESKTOP_SWITCHDESKTOP)
    if not hdesk:
        return True
    _user32.CloseDesktop(hdesk)
    return False


class UsageTracker(QObject):
    """Counts real active computer time.

    Signals:
        active_time_added(float): seconds just counted as active.
        state_changed(str): "active", "idle" or "locked".
    """

    active_time_added = Signal(float)
    state_changed = Signal(str)

    def __init__(self, db: Database, settings: Settings, parent=None):
        super().__init__(parent)
        self._db = db
        self._settings = settings

        self._day = date.today().isoformat()
        rows = db.query(
            "SELECT active_seconds FROM usage_daily WHERE day = ?", (self._day,)
        )
        self._today_seconds = float(rows[0]["active_seconds"]) if rows else 0.0
        self._unsaved = 0.0

        self._state = ""
        self._last_mono = time.monotonic()
        self._last_wall = time.time()

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.CoarseTimer)
        self._timer.setInterval(TICK_MS)
        self._timer.timeout.connect(self._tick)

    @property
    def today_seconds(self) -> float:
        return self._today_seconds

    @property
    def state(self) -> str:
        return self._state

    def start(self) -> None:
        self._last_mono = time.monotonic()
        self._last_wall = time.time()
        self._timer.start()
        log.info("Usage tracker started (today: %.0fs)", self._today_seconds)

    def stop(self) -> None:
        self._timer.stop()
        self._flush()

    def _current_state(self) -> str:
        if is_session_locked():
            return "locked"
        if idle_seconds() >= self._settings.get("idle_threshold_seconds"):
            return "idle"
        return "active"

    def _set_state(self, state: str) -> None:
        if state != self._state:
            self._state = state
            self.state_changed.emit(state)

    def _tick(self) -> None:
        now_mono, now_wall = time.monotonic(), time.time()
        d_mono = now_mono - self._last_mono
        d_wall = now_wall - self._last_wall
        self._last_mono, self._last_wall = now_mono, now_wall

        self._check_new_day()

        state = self._current_state()
        self._set_state(state)

        gap = d_mono > MAX_GAP_S or d_wall > MAX_GAP_S or d_wall < 0
        if state != "active" or gap:
            return

        self._today_seconds += d_mono
        self._unsaved += d_mono
        self.active_time_added.emit(d_mono)

        if self._unsaved >= SAVE_EVERY_S:
            self._flush()

    def _check_new_day(self) -> None:
        today = date.today().isoformat()
        if today != self._day:
            self._flush()
            self._day = today
            self._today_seconds = 0.0

    def _flush(self) -> None:
        self._db.execute(
            "INSERT INTO usage_daily (day, active_seconds) VALUES (?, ?) "
            "ON CONFLICT(day) DO UPDATE SET active_seconds = excluded.active_seconds",
            (self._day, int(self._today_seconds)),
        )
        self._unsaved = 0.0