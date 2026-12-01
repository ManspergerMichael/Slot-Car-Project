"""Drive modes: automatic, training, limp and stop. Plain logic, tested on the PC.

Rules, strongest first:
  1. STOP is latched. Only a mode command from the dashboard releases it.
  2. An update in progress or a fault puts the car in limp. It never speeds the car up
     from STOP or from a lower training throttle.
  3. TRAINING follows the dashboard. With no command for CMD_TIMEOUT_MS it requests 0,
     and it stays at 0 until the dashboard sends 0 again (so it can't jump).
  4. LIMP and AUTO keep running without the laptop (24 h race).
The controller still stops the car for no track power or a flat battery.
"""

import time

CMD_TIMEOUT_MS = 600
LIMP_DEFAULT = 0.65
AUTO_MAX_DEFAULT = 0.65
FAULT_HOLD_MS = 3000
MODES = ("auto", "training", "limp", "stop", "learn", "race")
LEARN_TIMEOUT_MS = 2000    # learning needs someone watching: no dashboard for this long = stop


def ticks_diff(a, b):
    return time.ticks_diff(a, b) if hasattr(time, "ticks_diff") else a - b


class DriveModes:
    def __init__(self, limp_power=LIMP_DEFAULT, auto_max=AUTO_MAX_DEFAULT, mode="auto"):
        self.mode = mode if mode in MODES else "stop"
        self.limp_power = limp_power
        self.auto_max = auto_max
        self.updating = False
        self.reason = ""
        self.effective = self.mode
        self._train = 0.0
        self._t_cmd = None
        self._armed = False
        self._t_fault = None
        self._last_fault = ""

    def command(self, text, now):
        """Apply one dashboard command. Returns "settings" when a stored setting changed."""
        if text == "STOP":
            self.mode = "stop"
            self._armed = False
        elif text in ("AUTO", "LIMP", "RACE"):
            self.mode = text.lower()
        elif text == "LEARN":
            self.mode = "learn"
            self._t_cmd = now
        elif text == "K":
            if self.mode == "learn":
                self._t_cmd = now
        elif text == "TRAIN":
            if self.mode != "training":
                self.mode = "training"
                self._train = 0.0
                self._armed = False
            self._t_cmd = now
        elif text[:2] == "T:":
            value = float(text[2:])
            if not 0.0 <= value <= 1.0:
                raise ValueError("throttle")
            self._link_check(now)
            self._t_cmd = now
            if value == 0.0:
                self._armed = True
            self._train = value if self._armed else 0.0
        elif text[:3] in ("LP:", "AM:"):
            value = float(text[3:])
            if not 0.0 <= value <= 1.0:
                raise ValueError("setting")
            if text[:2] == "LP":
                self.limp_power = value
            else:
                self.auto_max = value
            return "settings"
        else:
            raise ValueError("command")
        return None

    def _link_check(self, now):
        lost = self._t_cmd is None or ticks_diff(now, self._t_cmd) > CMD_TIMEOUT_MS
        if lost:
            self._armed = False
            self._train = 0.0
        return lost

    def request(self, auto_throttle, fault, now, learned=None):
        """Throttle to ask the controller for. fault is "" or a short description."""
        if fault:
            self._t_fault = now
            self._last_fault = fault
        holding = self._t_fault is not None and ticks_diff(now, self._t_fault) < FAULT_HOLD_MS
        limp = "update" if self.updating else (self._last_fault if (fault or holding) else "")
        self.reason = ""
        if self.mode == "stop":
            self.effective = "stop"
            return 0.0
        if self.mode == "training":
            lost = self._link_check(now)
            self.effective = "training-lost" if lost else "training"
            value = 0.0 if lost else self._train
            if limp:
                self.reason = limp
                if not lost:
                    self.effective = "limp"
                value = min(value, self.limp_power)
            return value
        if self.mode == "learn" and (self._t_cmd is None or ticks_diff(now, self._t_cmd) > LEARN_TIMEOUT_MS):
            self.mode = "stop"
            self.effective = "learn-lost"
            self.reason = "dashboard lost"
            return 0.0
        if limp or self.mode == "limp":
            self.effective = "limp"
            self.reason = limp or "selected"
            return self.limp_power
        if self.mode in ("learn", "race"):
            self.effective = self.mode
            return max(0.0, min(1.0, learned if learned is not None else 0.0))
        self.effective = "auto"
        return max(0.0, min(auto_throttle, self.auto_max))

    def status(self):
        return {"mode": self.mode, "eff": self.effective, "why": self.reason[:24],
                "lp": round(self.limp_power, 2), "am": round(self.auto_max, 2)}


MAX_RESTARTS = 5


def pack_state(mode, restarts, phase=""):
    """What is kept in RTC memory so a watchdog restart knows what the car was doing."""
    return (("MSR1:%s:%d" % (mode, restarts)) + (":" + phase if phase else "")).encode()


def unpack_state(raw):
    """Returns (mode, restarts), or None if nothing valid is stored (power was off)."""
    try:
        tag, mode, restarts = bytes(raw).decode().split(":")[:3]
        if tag == "MSR1" and mode in MODES:
            return mode, int(restarts)
    except (ValueError, UnicodeError):
        pass
    return None


def choose_start(saved, update_mode):
    """Returns (mode, restarts, note). saved is unpack_state(); update_mode comes from the launcher."""
    if update_mode is not None:
        stopped = update_mode in ("stop", "training", "learn") or (saved is not None and saved[0] == "stop")
        return ("stop" if stopped else "limp"), 0, ""
    if saved is None:
        return "auto", 0, ""                     # normal power-up
    mode, restarts = saved
    restarts += 1
    if restarts > MAX_RESTARTS:
        return "stop", restarts, "too many restarts"
    # never speeds up or starts moving by itself: STOP and training come back stopped
    return ("stop" if mode in ("stop", "training", "learn") else "limp"), restarts, "restarted after a fault"


class FaultWatch:
    """Turn sensor readings into one fault description ("" = healthy)."""

    IMU_BAD_READS = 5
    TOF_SILENT_MS = 1500
    BATT_LOW_V = 3.5
    BATT_OK_V = 3.6

    def __init__(self):
        self._imu_bad = 0
        self._t_tof = None
        self._low = False

    def update(self, sample, tof_fresh, now):
        if self._t_tof is None or tof_fresh:
            self._t_tof = now
        self._imu_bad = 0 if sample.get("imu_valid") else self._imu_bad + 1
        v = sample.get("battery_v") or 0.0
        self._low = v < (self.BATT_OK_V if self._low else self.BATT_LOW_V)
        if self._imu_bad >= self.IMU_BAD_READS:
            return "IMU"
        if ticks_diff(now, self._t_tof) > self.TOF_SILENT_MS:
            return "ToF"
        if self._low:
            return "battery low"
        return ""
