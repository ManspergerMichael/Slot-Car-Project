"""Shared vehicle safety limits."""

TRACK_OK_V = 9.0
CRASH_HOLD_MS = 500
CRASH_DPS = 450.0          # turning this fast for CRASH_CONFIRM readings = spinning off (clean S8 laps reach 407)
BATT_PIT_V = 3.5
BATT_STOP_V = 3.3
DEFAULT_THROTTLE_CAP = 0.90
RECOVERY_THROTTLE = 0.60   # 30 % does not move the car
RISE_PER_S = 0.25          # gentle speed-up, independent of the loop rate
FALL_PER_S = 0.80          # gentle slow-down; a request of exactly 0 still brakes at once
DIP_RESUME = 0.8           # after a short power dip, carry on from this share of the old throttle
DIP_FLOOR = 0.60           # ... but not less than this: many dips in a row stalled the car (2026-11-30, S7b)
CRASH_CONFIRM = 3          # side-g readings in a row that count as a crash (one spike doesn't)
RECOVER_MAX_MS = 3000      # recovery also ends after this long, not only at a marker

BOOT = "BOOT"
CALIBRATE = "CALIBRATE"
WAIT = "WAIT"
RACE = "RACE"
CRASH = "CRASH"
RECOVER = "RECOVER"


class VehicleController:
    """Read vehicle sensors, enforce safety limits, and control the motor."""

    def __init__(self, monitor, motor):
        self.monitor = monitor
        self.motor = motor
        self.state = BOOT
        self.throttle_cap = DEFAULT_THROTTLE_CAP
        self._lost_since_ms = None
        self._last_ms = None
        self._held = None
        self._spikes = 0
        self._recover_ms = None
        self.throttle_command = 0.0
        self.motor.brake()

    def calibrate(self):
        """Calibrate sensors and then wait for track power."""
        if self.state != BOOT:
            raise RuntimeError("Calibration can only begin from BOOT")
        self.state = CALIBRATE
        self.monitor.calibrate()
        self.state = WAIT

    def read(self):
        """Read a unified sensor sample from the configured monitor."""
        return self.monitor.read()

    def _safety_cap(self, sample, limp=False):
        cap = max(0.0, min(1.0, self.throttle_cap))
        if sample.get("imu_valid", True) is False and not limp:
            return 0.0
        if sample["track_v"] < TRACK_OK_V:
            return 0.0
        if sample["battery_v"] < BATT_STOP_V:
            return 0.0
        return cap

    def update(self, now_ms, sample, requested_throttle, limp=False):
        """Check a throttle request against current sensors and apply it."""
        events = []
        track_v = sample["track_v"]
        requested_throttle = max(0.0, min(1.0, requested_throttle))
        dt = 0.05 if self._last_ms is None else max(0.0, min(0.2, (now_ms - self._last_ms) / 1000.0))
        self._last_ms = now_ms

        if self.state == CRASH and track_v >= TRACK_OK_V:
            self._lost_since_ms = None
            self._recover_ms = now_ms
            self.state = RECOVER
            events.append("STATE -> RECOVER")
        elif self.state == WAIT and track_v > TRACK_OK_V:
            self.state = RACE
            events.append("STATE -> RACE (track power detected)")

        if self.state in (RACE, RECOVER):
            if track_v < TRACK_OK_V:
                if self._lost_since_ms is None:
                    self._lost_since_ms = now_ms
                elif now_ms - self._lost_since_ms > CRASH_HOLD_MS:
                    self.state = CRASH
                    events.append("STATE -> CRASH (track power lost)")
            elif self._lost_since_ms is not None:
                events.append(
                    "Short dip {:.0f} ms, still racing".format(
                        now_ms - self._lost_since_ms
                    )
                )
                self._lost_since_ms = None

        gyro = sample.get("gyro_dps")
        if gyro is not None and abs(gyro[2]) > CRASH_DPS:
            self._spikes += 1
        else:
            self._spikes = 0
        if self.state == RACE and self._spikes >= CRASH_CONFIRM:
            self.state = CRASH
            events.append("STATE -> CRASH (spinning)")
        elif self.state == RECOVER and (
            sample["new_landmark"]
            or (self._recover_ms is not None and now_ms - self._recover_ms > RECOVER_MAX_MS)
        ):
            self.state = RACE
            events.append("STATE -> RACE (recovered)")

        cap = self._safety_cap(sample, limp)
        if self.state == RACE:
            target_throttle = min(requested_throttle, cap)
        elif self.state == RECOVER:
            # never more than requested (STOP works here too); limp may exceed RECOVERY_THROTTLE
            target_throttle = min(requested_throttle, cap if limp else RECOVERY_THROTTLE, cap)
        else:
            target_throttle = 0.0

        dip = (
            self.state in (RACE, RECOVER) and track_v < TRACK_OK_V and requested_throttle > 0
            and sample["battery_v"] >= BATT_STOP_V
        )
        if dip:
            # short power loss (dirty rail, joint): roll on instead of braking
            if self._held is None:
                self._held = self.throttle_command
            self.throttle_command = 0.0
            self.motor.stop()
        else:
            if self._held is not None:
                if target_throttle > 0 and self.state in (RACE, RECOVER):
                    self.throttle_command = min(target_throttle, self._held, max(self._held * DIP_RESUME, DIP_FLOOR))
                self._held = None
            elif target_throttle > self.throttle_command:
                self.throttle_command = min(target_throttle, self.throttle_command + RISE_PER_S * dt)
            elif target_throttle == 0:
                self.throttle_command = 0.0
            else:
                self.throttle_command = max(target_throttle, self.throttle_command - FALL_PER_S * dt)
            if self.throttle_command == 0:
                self.motor.brake()
            else:
                self.motor.set_speed(self.throttle_command)

        return {
            "state": self.state,
            "safety_cap": cap,
            "target_throttle": target_throttle,
            "throttle_command": self.throttle_command,
            "events": events,
        }

    def deinit(self):
        """Stop the motor and release the monitor and motor resources."""
        try:
            self.motor.brake()
        finally:
            try:
                self.monitor.deinit()
            finally:
                self.motor.deinit()
