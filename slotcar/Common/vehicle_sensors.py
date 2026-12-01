"""MicroPython track-voltage and battery-voltage inputs."""

import machine

TRACK_DIVIDER_RATIO = 5.7
BATTERY_DIVIDER_RATIO = 2.0


class VehicleSensors:
    """Read track voltage and battery voltage."""

    def __init__(self, track_pin, battery_pin):
        self._track = machine.ADC(machine.Pin(track_pin))
        self._battery = machine.ADC(machine.Pin(battery_pin))
        for adc in (self._track, self._battery):
            adc.atten(machine.ADC.ATTN_11DB)

    @staticmethod
    def _volts(adc, ratio):
        return adc.read_uv() / 1000000 * ratio      # factory-calibrated

    def read(self):
        return {
            "track_v": self._volts(self._track, TRACK_DIVIDER_RATIO),
            "battery_v": self._volts(self._battery, BATTERY_DIVIDER_RATIO),
        }

    def deinit(self):
        self._track = None
        self._battery = None
