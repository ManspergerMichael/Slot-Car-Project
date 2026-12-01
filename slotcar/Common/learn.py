"""Learned throttle for each track section. Plain logic, tested on real laps.

Starts every section at the base throttle. After a clean lap a few sections, never two next
to each other, go up by STEP. A problem lowers the section it happened in and the one before
it, and those may not go back above the level that failed. S7b and S8 (the run down to the
tight turn) may only go down from the base: at 70 % the car left the track there.
"""

from Common.track import S7B, S8

N = 8
STEP = 0.01
DROP = 0.02
FLOOR = 0.62              # from standstill it first moved between 60 and 65 %
BASE_DEFAULT = 0.65
CEIL_DEFAULT = 0.72
GROUPS = ((0, 2, 4), (1, 3, 5))      # sections raised together, never next to each other
SLIDE_DPS = 360.0         # clean S8 laps on 2026-11-30: third highest reading up to 337
SPIN_DPS = 380.0          # track power lost without turning this fast is a power cut, not a crash
SPIN_S = 2.0
CRASH_BACK_S = 0.8        # a crash is noticed late: blame the section the car was in this long before
SLIDE_READS = 3
EVENT_GAP_S = 1.5
CLEAN_LAPS = 2            # clean laps between steps


class Learner:
    def __init__(self, base=BASE_DEFAULT, ceiling=CEIL_DEFAULT):
        self.base = base
        self.ceiling = ceiling
        self.value = [base] * N
        self.limit = [1.0] * N       # never again at or above this
        self.manual = [False] * N
        self.events = 0
        self.last_event = ""
        self._group = 0
        self._good = 0
        self._bad_lap = False
        self._slide = 0
        self._gap = 99.0
        self._was_crashed = False
        self._spun = 99.0
        self._hist = []
        self.dirty = False

    def reset(self):
        self.__init__(self.base, self.ceiling)
        self.dirty = True

    def set_base(self, base):
        if abs(base - self.base) > 1e-6:
            self.base = base
            self.reset()

    def set_section_throttle(self, section, throttle, safety_cap):
        if not isinstance(section, int) or not 0 <= section < N:
            raise ValueError("section")
        if not 0.0 <= safety_cap <= 1.0 or not 0.0 <= throttle <= safety_cap:
            raise ValueError("throttle exceeds safety cap")
        if abs(self.value[section] - throttle) > 1e-6 or not self.manual[section]:
            self.value[section] = throttle
            self.manual[section] = True
            self.dirty = True

    def max_throttle(self, section):
        m = min(self.ceiling, self.limit[section])
        return min(m, self.base) if section in (S7B, S8) else m

    def throttle(self, section, unknown_throttle=None):
        """Use the supplied throttle when position is unknown, or the slowest learned value."""
        if section is None:
            if unknown_throttle is not None:
                return unknown_throttle
            return min(min(self.value), self.base)
        if self.manual[section]:
            # Manual values bypass learning ceilings; VehicleController still applies runtime safety.
            return max(0.0, min(self.value[section], 1.0))
        return max(0.0, min(self.value[section], self.max_throttle(section), self.ceiling))

    def _lower(self, section, why):
        self.events += 1
        self._gap = 0.0
        self._bad_lap = True
        self._good = 0
        self.last_event = why
        for s in (section, (section - 1) % N):
            self.limit[s] = min(self.limit[s], max(FLOOR, self.value[s] - STEP))
            self.value[s] = max(FLOOR, self.value[s] - DROP)
        self.dirty = True

    def watch(self, dt, section, rate, side_g, crashed, learning):
        """Call every loop. Returns a short text when a problem lowered something."""
        self._gap += dt
        self._slide = self._slide + 1 if abs(rate) > SLIDE_DPS else 0
        self._spun = 0.0 if abs(rate) > SPIN_DPS else self._spun + dt
        new = crashed and not self._was_crashed
        self._was_crashed = crashed
        for h in self._hist:
            h[0] += dt
        self._hist.append([0.0, section])
        while len(self._hist) > 1 and self._hist[1][0] >= CRASH_BACK_S:
            self._hist.pop(0)
        if new:                                          # once per crash, where it began
            section = self._hist[0][1]
            if not learning or section is None or self._spun > SPIN_S:
                return ""
            self._slide = 0
            self._lower(section, "crash")
            return "crash"
        if crashed:
            return ""
        if not learning or section is None or self._gap < EVENT_GAP_S:
            return ""
        why = "slide" if self._slide >= SLIDE_READS else ""
        if why:
            self._slide = 0
            self._lower(section, why)
        return why

    def lap(self, clean, learning):
        """Call when a lap finishes."""
        bad, self._bad_lap = self._bad_lap, False
        if not learning or not clean or bad:
            return
        self._good += 1
        if self._good < CLEAN_LAPS:
            return
        self._good = 0
        for s in GROUPS[self._group]:
            up = min(self.value[s] + STEP, self.max_throttle(s))
            if up > self.value[s]:
                self.value[s] = up
                self.dirty = True
        self._group = 1 - self._group

    def pack(self):
        return {"b": round(self.base, 3), "c": round(self.ceiling, 3),
                "v": [round(x, 3) for x in self.value], "l": [round(x, 3) for x in self.limit],
                "m": [1 if x else 0 for x in self.manual]}

    def load(self, d):
        try:
            b, c, v, l = float(d["b"]), float(d["c"]), [float(x) for x in d["v"]], [float(x) for x in d["l"]]
            manual = d.get("m", [0] * N)
            if (len(v) != N or len(l) != N or len(manual) != N
                    or not all(x in (0, 1, False, True) for x in manual)
                    or not all(0.0 <= x <= 1.0 for x in v + l + [b, c])):
                return False
        except (KeyError, TypeError, ValueError):
            return False
        self.base, self.ceiling, self.value, self.limit = b, c, v, l
        self.manual = [bool(x) for x in manual]
        self.dirty = False
        return True
