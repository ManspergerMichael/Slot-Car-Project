"""Drive assist for the automatic throttle: climb boost and stall rescue.

Why: on the track the car stalled climbing the overpass and in the tight S8 turn at
low throttle, and only got going again when the lap-bar count (hand over the ToF)
raised the throttle. The car can't measure speed, so this
uses the IMU:

* Climb boost: the nose-up angle comes from the car-frame X axis (forward), see imu.py. Above CLIMB_DEG nose-up, add CLIMB_BOOST.
* Stall rescue: a moving car vibrates. If the throttle is on but the IMU has been
  "quiet" (no vibration, no rotation) for STALL_MS, add RESCUE_STEP every STEP_MS up to
  RESCUE_MAX. Once it moves again, the rescue fades out at RESCUE_DECAY per second.

The nose-up angle mixes gyro and accelerometer, so speeding up or braking doesn't look like
a hill. The boost fades in and out. Going downhill, and for HOLD_MS afterwards (the S8
entry), no boost is given and the throttle may not rise.

All numbers are first guesses to tune from the dashboard's Drive mode panel and the SD log.
The controller's safety cap still applies on top of this.
"""

import math
import time

CLIMB_DEG = 5.0           # nose-up angle that counts as climbing
CLIMB_BOOST = 0.10        # throttle added while climbing
STALL_MS = 600            # throttle on but no vibration for this long = stalled
STEP_MS = 400             # add a rescue step this often while stalled
RESCUE_STEP = 0.05
RESCUE_MAX = 0.25
RESCUE_DECAY = 0.05       # per second, once moving again
QUIET_ACC_G = 0.015       # accel magnitude spread below this = no vibration
QUIET_GYRO_DPS = 4.0      # rotation below this (after offset) = not turning
BOOST_UP_PER_S = 0.15
BOOST_DOWN_PER_S = 0.40
DESCENT_DEG = 4.0         # nose-down angle that counts as going downhill
HOLD_MS = 2000
ACC_WEIGHT = 0.03         # share of the accelerometer in the angle, per 50 ms
WINDOW = 12               # samples in the vibration window (about 0.5 s)


class DriveAssist:
    def __init__(self):
        self._level = None        # nose-up angle when level, learned while waiting
        self._gbias = None        # gyro offset, learned while waiting
        self._mags = []
        self._t_quiet = None
        self._t_step = 0
        self._t_last = time.ticks_ms()
        self.rescue = 0.0
        self.boost = 0.0
        self.hold = False
        self._t_down = None
        self._angle = None
        self.climb = False
        self.pitch = 0.0
        self.quiet = False

    def update(self, sample, state, throttle_command, manual=False):
        """Return the throttle to add to the automatic request (0 in manual drive)."""
        try:
            now = time.ticks_ms()
            dt = time.ticks_diff(now, self._t_last) / 1000.0
            self._t_last = now
            acc = sample.get("acceleration_g")
            gyr = sample.get("gyro_dps")
            if acc is None or gyr is None:
                return 0.0
            ax, ay, az = acc
            nose_up = math.degrees(math.atan2(ax, math.sqrt(ay * ay + az * az)))   # car frame: X forward
            if state == "WAIT":       # sitting still on the track: learn level and gyro offset
                self._level = nose_up if self._level is None else 0.95 * self._level + 0.05 * nose_up
                if self._gbias is None:
                    self._gbias = list(gyr)
                else:
                    self._gbias = [0.95 * b + 0.05 * g for b, g in zip(self._gbias, gyr)]
            level = self._level or 0.0
            gb = self._gbias or (0.0, 0.0, 0.0)
            mag = math.sqrt(ax * ax + ay * ay + az * az)
            if self._angle is None or state == "WAIT":
                self._angle = nose_up
            else:
                self._angle -= (gyr[1] - gb[1]) * dt          # nose up is a negative turn about the left axis
                if abs(mag - 1.0) < 0.15:
                    self._angle += min(1.0, ACC_WEIGHT * dt / 0.05) * (nose_up - self._angle)
            self.pitch = self._angle - level
            self.climb = self.pitch > CLIMB_DEG
            if self.pitch < -DESCENT_DEG:
                self._t_down = now
            self.hold = self._t_down is not None and time.ticks_diff(now, self._t_down) < HOLD_MS

            self._mags.append(mag)
            if len(self._mags) > WINDOW:
                self._mags.pop(0)
            spread = max(self._mags) - min(self._mags)
            rot = max(abs(g - b) for g, b in zip(gyr, gb))
            self.quiet = len(self._mags) >= WINDOW and spread < QUIET_ACC_G and rot < QUIET_GYRO_DPS

            if manual or state not in ("RACE", "RECOVER"):
                self.rescue = 0.0
                self.boost = 0.0
                self._t_quiet = None
                return 0.0
            if throttle_command > 0 and self.quiet:
                if self._t_quiet is None:
                    self._t_quiet = now
                if time.ticks_diff(now, self._t_quiet) > STALL_MS and time.ticks_diff(now, self._t_step) > STEP_MS:
                    self.rescue = min(RESCUE_MAX, self.rescue + RESCUE_STEP)
                    self._t_step = now
            else:
                self._t_quiet = None
                self.rescue = max(0.0, self.rescue - RESCUE_DECAY * dt)
            want = CLIMB_BOOST if self.climb and not self.hold else 0.0
            if want > self.boost:
                self.boost = min(want, self.boost + BOOST_UP_PER_S * dt)
            else:
                self.boost = max(want, self.boost - BOOST_DOWN_PER_S * dt)
            return self.rescue + self.boost
        except Exception:
            return 0.0

    def status(self):
        return {"pitch": round(self.pitch, 1), "climb": self.climb, "hold": self.hold, "quiet": self.quiet,
                "rescue": round(self.rescue, 2)}
