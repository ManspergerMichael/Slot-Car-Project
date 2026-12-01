"""Unified readings and lap markers for the car's sensors (IMU, ToF, fuel gauge, voltages)."""

from Common.clock import monotonic
from Common.fuel_gauge import FuelGauge
from Common.imu import IMU
from Common.section_classifier import SectionClassifier
from Common.tof_sensor import TOFSensor
from Common.vehicle_sensors import VehicleSensors


class Monitor:
    """Read all vehicle sensors and count overhead markers (start bar and overpass)."""

    def __init__(self, i2c, track_pin, battery_pin, tof_address=0x29,
                 fuel_gauge_address=0x36, imu_address=0x69):
        self._imu = IMU(i2c, address=imu_address)
        self._tof = TOFSensor(i2c, address=tof_address)
        self._fuel_gauge = FuelGauge(i2c, address=fuel_gauge_address)
        self._vehicle = VehicleSensors(track_pin, battery_pin)
        self.landmark_count = 0
        self.lap_id = 0
        self._section_classifier = SectionClassifier()
        self._last_sample_time = monotonic()

    def calibrate(self):
        """Calibrate gyro bias and level-track pitch while stationary."""
        bias = self._imu.calibrate_gyro_bias()
        self._section_classifier.calibrate(self._imu.accel_pitch_baseline_rad)
        return bias

    def read(self):
        """Return one combined sensor sample and update the marker count."""
        now = monotonic()
        sample = self._vehicle.read()
        imu = self._imu.read()
        tof = self._tof.read()
        fuel = self._fuel_gauge.read()
        elapsed_s = max(now - self._last_sample_time, 0.001)
        self._last_sample_time = now
        new_landmark = False
        if tof is not None:
            new_landmark = self._tof.new_overhead(tof["distance_cm"], tof["range_status"])
            if new_landmark:
                self.landmark_count += 1
                if self.landmark_count % 2 == 0:
                    self.lap_id += 1
        sample.update(imu)
        sample.update(self._section_classifier.update(imu, elapsed_s))
        sample["fuel_gauge_voltage_v"] = fuel["voltage_v"]
        sample["fuel_percent"] = fuel["percent"]
        sample["lap_id"] = self.lap_id
        sample["tof_fresh"] = tof is not None
        sample["distance_cm"] = tof["distance_cm"] if tof is not None else None
        sample["range_status"] = tof["range_status"] if tof is not None else None
        sample["new_landmark"] = new_landmark
        sample["landmark_count"] = self.landmark_count
        return sample

    def deinit(self):
        self._tof.deinit()
        self._vehicle.deinit()
