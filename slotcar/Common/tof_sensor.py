"""MicroPython driver for the VL53L4CD time-of-flight sensor (lap-bar detector).

Port of the parts of ST's VL53L4CD ULD driver the car needs: load the default
configuration, run the VHV calibration, set a 33 ms timing budget and range
continuously. Readings are only reported when the sensor has a fresh result, and
lap bars are only counted from valid readings (range status 0) that stay under the
threshold for CONFIRM_READINGS results in a row. After a bar, CLEAR_READINGS far
or out-of-range results in a row are needed before another bar can count.

The sensor's range is about 1.3 m. Anything farther (a high ceiling) comes back
with a non-zero range status and is ignored.
"""

import time

OBJECT_THRESHOLD_CM = 30.0
OBJECT_CLEAR_THRESHOLD_CM = 35.0
CONFIRM_READINGS = 1        # valid near readings in a row before a bar counts (a bar at speed may give only one)
CLEAR_READINGS = 3          # far or out-of-range readings in a row before the next bar can count
TIMING_BUDGET_MS = 33

# Registers 0x2D..0x87, ST ULD VL53L4CD_DEFAULT_CONFIGURATION
_DEFAULT_CONFIG = bytes((
    0x12, 0x00, 0x00, 0x11, 0x02, 0x00, 0x02, 0x08, 0x00, 0x08, 0x10, 0x01, 0x01, 0x00, 0x00, 0x00,
    0x00, 0xff, 0x00, 0x0F, 0x00, 0x00, 0x00, 0x00, 0x00, 0x20, 0x0b, 0x00, 0x00, 0x02, 0x14, 0x21,
    0x00, 0x00, 0x05, 0x00, 0x00, 0x00, 0x00, 0xc8, 0x00, 0x00, 0x38, 0xff, 0x01, 0x00, 0x08, 0x00,
    0x00, 0x01, 0xcc, 0x07, 0x01, 0xf1, 0x05, 0x00, 0xa0, 0x00, 0x80, 0x08, 0x38, 0x00, 0x00, 0x00,
    0x00, 0x0f, 0x89, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x07, 0x05, 0x06, 0x06, 0x00,
    0x00, 0x02, 0xc7, 0xff, 0x9B, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00))
# Raw range status -> ST status (0 = valid)
_STATUS = (255, 255, 255, 5, 2, 4, 1, 7, 3, 0, 255, 255, 9, 13, 255, 255, 255, 255, 10, 6, 255, 255, 11, 12)


class TOFSensor:
    """Read the distance to whatever is above the car from a VL53L4CD on I2C."""

    def __init__(self, i2c, address=0x29):
        self._i2c = i2c
        self._address = address
        self._overhead_detected = False
        self._near_count = 0
        self._far_count = 0
        self.ready = False
        self.error = ""
        try:
            self._start()
            self.ready = True
        except (OSError, RuntimeError) as error:
            self.error = str(error)
            print("ToF not ready:", error)

    # ---- low level ----
    def _w(self, register, data):
        self._i2c.writeto_mem(self._address, register, data, addrsize=16)

    def _r(self, register, count):
        return self._i2c.readfrom_mem(self._address, register, count, addrsize=16)

    def _data_ready(self):
        polarity = 0 if (self._r(0x0030, 1)[0] & 0x10) else 1
        return (self._r(0x0031, 1)[0] & 1) == polarity

    def _start(self):
        for _ in range(100):                     # wait for the sensor to boot
            if self._r(0x00E5, 1)[0] == 3:
                break
            time.sleep_ms(1)
        else:
            raise RuntimeError("VL53L4CD did not boot")
        self._w(0x002D, _DEFAULT_CONFIG)
        self._w(0x0087, b"\x40")                 # one ranging to run VHV calibration
        start = time.ticks_ms()
        while not self._data_ready():
            if time.ticks_diff(time.ticks_ms(), start) > 1000:
                raise RuntimeError("VL53L4CD VHV timeout")
            time.sleep_ms(1)
        self._w(0x0086, b"\x01")                 # clear interrupt
        self._w(0x0087, b"\x00")                 # stop
        self._w(0x0008, b"\x09")
        self._w(0x000B, b"\x00")
        self._w(0x0024, bytes((5, 0)))
        # timing budget, continuous ranging (ST SetRangeTiming(TIMING_BUDGET_MS, 0))
        osc = int.from_bytes(self._r(0x0006, 2), "big")
        macro = int(2304 * (1073741824.0 / osc)) >> 6
        budget_us = (TIMING_BUDGET_MS * 1000 - 2500) << 12
        self._w(0x006C, b"\x00\x00\x00\x00")
        for register, mult in ((0x005E, 16), (0x0061, 12)):
            tmp = (macro * mult) >> 6
            ls = (budget_us + (tmp >> 1)) // tmp - 1
            ms = 0
            while ls & 0xFFFFFF00:
                ls >>= 1
                ms += 1
            self._w(register, bytes((ms, ls & 0xFF)))
        self._w(0x0087, b"\x21")                 # start continuous ranging

    # ---- public ----
    def read(self):
        """Return a fresh {"distance_cm", "range_status"}, or None if no new result."""
        if not self.ready:
            return None
        try:
            if not self._data_ready():
                return None
            raw = self._r(0x0089, 1)[0] & 0x1F
            status = _STATUS[raw] if raw < len(_STATUS) else 255
            distance_mm = int.from_bytes(self._r(0x0096, 2), "big")
            self._w(0x0086, b"\x01")             # clear interrupt for the next result
            return {"distance_cm": distance_mm / 10.0, "range_status": status}
        except OSError:
            return None

    def new_overhead(self, distance_cm, range_status):
        """Return True once when a valid object stays inside the threshold."""
        if OBJECT_THRESHOLD_CM <= 0 or OBJECT_CLEAR_THRESHOLD_CM <= OBJECT_THRESHOLD_CM:
            raise ValueError(
                "Clear threshold must be greater than a positive detection threshold"
            )

        valid = range_status == 0
        if self._overhead_detected:
            # clear after CLEAR_READINGS far (or out-of-range) readings in a row
            if not valid or distance_cm >= OBJECT_CLEAR_THRESHOLD_CM:
                self._far_count += 1
            else:
                self._far_count = 0
            if self._far_count >= CLEAR_READINGS:
                self._overhead_detected = False
                self._near_count = 0
                self._far_count = 0
            return False

        if valid and distance_cm <= OBJECT_THRESHOLD_CM:
            self._near_count += 1
            if self._near_count >= CONFIRM_READINGS:
                self._overhead_detected = True
                return True
        else:
            self._near_count = 0
        return False

    def deinit(self):
        """Stop ranging and release the sensor handle."""
        try:
            if self.ready:
                self._w(0x0087, b"\x00")
        except OSError:
            pass
        self._i2c = None
