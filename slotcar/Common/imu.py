"""MicroPython ICM-20948 IMU wrapper."""

import math
import time


class IMU:
    """Read motion data from an ICM-20948 on an existing I2C bus.

    The chip is mounted upside down in the body: chip Y points forward, chip X points
    left and chip Z points down. Accel and gyro are returned in the car's frame:
    X forward, Y left, Z up, so (forward, left, up) = (chip Y, chip X, -chip Z).
    The gyro runs at +/-2000 deg/s; the default 250 clips in fast corners.
    """

    GYRO_LSB_PER_DPS = 16.4

    def __init__(self, i2c, address=0x69):
        self._i2c = i2c
        self._address = address
        self._gyro_z_bias_rad_s = 0.0
        self.accel_pitch_baseline_rad = None
        self._range_ok = False
        self._set_gyro_range()

    def _set_gyro_range(self):
        """Select +/-2000 deg/s and check it; readings stay invalid until this works."""
        try:
            self._i2c.writeto_mem(self._address, 0x06, bytes([0x01]))   # wake
            time.sleep(0.03)
            self._i2c.writeto_mem(self._address, 0x7F, bytes([0x20]))   # bank 2
            try:
                self._i2c.writeto_mem(self._address, 0x01, bytes([0x07]))
                self._range_ok = self._i2c.readfrom_mem(self._address, 0x01, 1)[0] & 0x07 == 0x07
            finally:
                self._i2c.writeto_mem(self._address, 0x7F, bytes([0x00]))
            time.sleep(0.03)
        except (AttributeError, OSError):
            self._range_ok = False

    @staticmethod
    def _to_car(words):
        return None if words is None else [words[1], words[0], -words[2]]

    def _read_words(self, register, count, address=None):
        target = self._address if address is None else address
        try:
            payload = self._i2c.readfrom_mem(target, register, count * 2)
            # MicroPython's int.from_bytes() has no signed= argument, so convert by hand
            words = []
            for index in range(0, len(payload), 2):
                value = (payload[index] << 8) | payload[index + 1]
                words.append(value - 65536 if value > 32767 else value)
            return words
        except (AttributeError, OSError, ValueError):
            return None

    def calibrate_gyro_bias(self, samples=100, interval_s=0.02):
        """Average stationary yaw readings and return the Z-axis bias in rad/s."""
        if samples <= 0 or interval_s < 0:
            raise ValueError(
                "Calibration samples must be positive and interval nonnegative"
            )

        for _ in range(4):                        # moving car: try again, then use no offset at all
            if self._calibrate_once(samples, interval_s):
                return self._gyro_z_bias_rad_s
        self._gyro_z_bias_rad_s = 0.0
        self.accel_pitch_baseline_rad = 0.0
        return 0.0

    MAX_SPREAD = math.radians(4.0)                # a still gyro stays within this
    MAX_BIAS = math.radians(10.0)

    def _calibrate_once(self, samples, interval_s):
        bias_sum = 0.0
        pitch_sum = 0.0
        pitch_samples = 0
        low = high = None
        for _ in range(samples):
            sample = self.read()
            gyro = sample["gyro_raw_rad_s"]
            if gyro is None:
                raise RuntimeError("ICM-20948 gyro data unavailable during calibration")
            bias_sum += gyro[2]
            low = gyro[2] if low is None else min(low, gyro[2])
            high = gyro[2] if high is None else max(high, gyro[2])
            acceleration = sample["acceleration_m_s2"]
            if acceleration is not None:
                pitch_sum += math.atan2(
                    acceleration[0],
                    math.sqrt(acceleration[1] ** 2 + acceleration[2] ** 2),
                )
                pitch_samples += 1
            time.sleep(interval_s)
        if pitch_samples == 0:
            raise RuntimeError(
                "ICM-20948 accelerometer data unavailable during calibration"
            )
        if high - low > self.MAX_SPREAD or abs(bias_sum / samples) > self.MAX_BIAS:
            return False
        self._gyro_z_bias_rad_s = bias_sum / samples
        self.accel_pitch_baseline_rad = pitch_sum / pitch_samples
        return True

    def read(self):
        """Return motion and environment readings in documented units."""
        accel_raw = self._to_car(self._read_words(0x2D, 3)) if self._range_ok else None
        gyro_raw = self._to_car(self._read_words(0x33, 3)) if self._range_ok else None

        acceleration = (
            tuple(value / 16384.0 * 9.80665 for value in accel_raw)
            if accel_raw is not None
            else None
        )
        raw_gyro_rad_s = (
            tuple(value / self.GYRO_LSB_PER_DPS * math.pi / 180.0 for value in gyro_raw)
            if gyro_raw is not None
            else None
        )
        gyro_rad_s = (
            (raw_gyro_rad_s[0], raw_gyro_rad_s[1], raw_gyro_rad_s[2] - self._gyro_z_bias_rad_s)
            if raw_gyro_rad_s is not None
            else None
        )
        gyro_dps = tuple(math.degrees(value) for value in gyro_rad_s) if gyro_rad_s is not None else None
        acceleration_g = (
            tuple(value / 9.80665 for value in acceleration)
            if acceleration is not None
            else None
        )
        return {
            "acceleration_m_s2": acceleration,
            "acceleration_g": acceleration_g,
            "gyro_raw_rad_s": raw_gyro_rad_s,
            "gyro_rad_s": gyro_rad_s,
            "gyro_dps": gyro_dps,
            "imu_valid": acceleration is not None and gyro_dps is not None,
        }
