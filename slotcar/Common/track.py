"""Where the car is on the track, from the gyro and the ToF markers. Plain logic, tested on real laps.

Markers are told apart by how far the car turned since the last one: about 90 degrees from
the start bar to the overpass, about 500 from the overpass to the start bar (logged 2026-11-30:
85 to 97 and 411 to 604). Sections follow the signed turn since the start bar (left is +).
"""

SECTIONS = ("S2", "S3", "S4", "S5", "S6", "S7a", "S7b", "S8")
S2, S3, S4, S5, S6, S7A, S7B, S8 = range(8)
OVER_MIN, OVER_MAX = 55.0, 150.0
START_MIN, START_MAX = 380.0, 555.0
MISS_MAX = 680.0          # 555 to 680: one marker was missed, so it is the same kind as the last one
S7_SPLIT = 0.40           # S7b (the run down to S8) starts at this share of the usual S7 time
MAX_LAP_S = 20.0
S6_END = -125.0           # end of S6 (logged full turn: -143 to -216; -150 was missed once at 72 %)
LATE = 1.4                # this many times the usual section time without moving on: not trusted
LATE_S = 0.3


class Tracker:
    def __init__(self):
        self.known = False        # True once the start bar has been recognised this lap
        self.section = None
        self.clean = False        # every check passed so far this lap
        self.laps = 0
        self.lap_s = None         # last full lap time
        self.why = "waiting for the start bar"
        self._since = 0.0         # absolute turn since the last marker
        self._kind = None         # last marker: "S", "O" or None (not sure)
        self._yaw = 0.0           # signed turn since the start bar
        self._peak = 0.0
        self._low = 0.0
        self._t = 0.0             # time since the start bar
        self._sec_t = 0.0
        self._over = False
        self._s7 = 2.0            # usual S7 time, learned
        self._times = {}
        self._usual = {}

    def lose(self, why):
        self.known = False
        self.clean = False
        self.section = None
        self.why = why

    def trusted(self):
        """The section, or None when unknown or overdue (then the car drives at its slowest value)."""
        if not self.known:
            return None
        usual = self._usual.get(self.section)
        if usual is not None and self.section != S8 and self._sec_t > LATE * usual + LATE_S:
            return None
        return self.section

    def _start(self, full):
        done = None
        if self.known and full:
            ok = self.clean and self._over and self.section == S8
            self.lap_s = self._t
            if ok:
                self.laps += 1
                for k in self._times:
                    u = self._usual.get(k)
                    self._usual[k] = self._times[k] if u is None else u + 0.3 * (min(self._times[k], 2 * u) - u)
                t7 = self._times.get(S7A, 0.0) + self._times.get(S7B, 0.0)
                if 0.5 < t7 < 6.0:
                    self._s7 += 0.3 * (t7 - self._s7)
            done = {"clean": ok, "lap_s": self._t, "times": self._times}
        self.known = True
        self.clean = True
        self.why = ""
        self.section = S2
        self._yaw = self._peak = self._low = 0.0
        self._t = self._sec_t = 0.0
        self._over = False
        self._times = {}
        return done

    def _go(self, section):
        self._times[self.section] = self._sec_t
        self.section = section
        self._sec_t = 0.0

    def update(self, dt, rate, marker):
        """rate: corrected yaw rate, deg/s. Returns a finished-lap dict at the start bar, else None."""
        done = None
        self._since += abs(rate) * dt
        self._t += dt
        self._sec_t += dt
        self._yaw += rate * dt
        if marker:
            turned, last = self._since, self._kind
            kind = None
            if last == "S":
                kind = "O" if OVER_MIN <= turned <= OVER_MAX else "S" if START_MAX < turned <= MISS_MAX else None
            elif last == "O":
                kind = "S" if START_MIN <= turned <= START_MAX else "O" if START_MAX < turned <= MISS_MAX else None
            elif turned <= OVER_MAX and turned >= OVER_MIN:
                kind = "O"
            elif START_MIN <= turned <= START_MAX:
                kind = "S"
            if turned < 8.0 and last is not None:
                pass                                     # same marker seen twice
            elif kind == "S":
                self._since = 0.0
                if self.section is not None:
                    self._times[self.section] = self._sec_t
                done = self._start(last == "O")
                self._kind = "S"
            elif kind == "O":
                self._since = 0.0
                self._kind = "O"
                if last == "S" and self.known:
                    self._over = True
                elif last == "O":                        # the start bar was missed: we know where we are
                    self._start(False)
                    self.clean = False
                    self.why = "missed the start bar"
                    self._over = True
                    self._yaw = self._peak = 90.0
                    self.section = S3
                else:
                    self._start(False)
                    self.clean = False
                    self.why = "starting up"
                    self._over = True
                    self._yaw = self._peak = 90.0
                    self.section = S3
            else:
                if last is not None:
                    self.lose("unexpected marker")
                self._since = 0.0
                self._kind = None
        if not self.known:
            return done
        if self._t > MAX_LAP_S or self._since > MISS_MAX + 40.0:
            self.lose("missed the start bar")
            return done
        y, s = self._yaw, self.section
        self._peak = max(self._peak, y)
        if s == S2 and y > 70.0:
            self._go(S3)
        elif s == S3 and y < self._peak - 20.0:
            self._go(S4)
        elif s == S4 and y < 15.0:
            self._go(S5)
        elif s == S5 and y < -20.0:
            self._go(S6)
        elif s == S6:
            if y < S6_END:
                self._low = y
                self._go(S7A)
        elif s in (S7A, S7B):
            self._low = min(self._low, y)
            if s == S7A and self._sec_t > S7_SPLIT * self._s7:
                self._go(S7B)
            elif s == S7B and y > self._low + 25.0 and rate > 60.0:
                self._go(S8)
        if s == S4 and not self._over:
            self.clean = False
            self.why = "missed the overpass"
        return done
