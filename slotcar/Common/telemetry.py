"""ESP-NOW link to the laptop receiver: telemetry out, dashboard commands and updates in.

Packets (v2): "MSR2" sample, "MSRI" info, "MSRS" status, "MSRV" update reply.
From the receiver: "MSRA" link, "MSRC"+text command, "MSRU"+bytes update.
Commands and updates are accepted only from RECEIVER_MAC. Radio faults never stop the car.
"""

import json
import struct
import time

import machine

PKT = "<4sHI3h3hfHBHHhHHB"           # 43 bytes, see receiver_stream.py
BCAST = bytes([255] * 6)
RECEIVER_MAC = bytes((0x8C, 0x94, 0xDF, 0x2F, 0xAF, 0xF0))
SEND_MS = 100
STATUS_MS = 200
INFO_MS = 2000
LINK_TIMEOUT_MS = 1500


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else int(v)


def _wheel(h):
    h &= 255
    if h < 85:
        c = (255 - h * 3, h * 3, 0)
    elif h < 170:
        h -= 85
        c = (0, 255 - h * 3, h * 3)
    else:
        h -= 170
        c = (h * 3, 0, 255 - h * 3)
    return (c[0] // 8, c[1] // 8, c[2] // 8)


class Telemetry:
    def __init__(self, i2c, on_command, on_update):
        import network
        import espnow
        import neopixel

        self._sta = network.WLAN(network.STA_IF)
        self._sta.active(True)
        self._sta.disconnect()           # stay on channel 1, same as the receiver
        self._en = espnow.ESPNow()
        self._en.active(True)
        self._en.add_peer(BCAST)
        self._en.add_peer(RECEIVER_MAC)
        self._np = neopixel.NeoPixel(machine.Pin(0), 1)
        self._btn = machine.Pin(38, machine.Pin.IN)
        self._i2c = i2c
        self._on_command = on_command
        self._on_update = on_update
        self._crate = 0.0
        self._seq = 0
        self._half = False
        self._yaw = 0.0
        now = time.ticks_ms()
        self._t_last = self._t_send = self._t_status = self._t_info = self._t_crate = now
        self._t_ack = None
        found = i2c.scan()
        self._info = {"i2c": ["0x%02x" % a for a in found], "imu": 0x69 in found,
                      "gauge": 0x36 in found, "tof": 0x29 in found, "link": "car", "v": 2}
        print("Telemetry: ESP-NOW on, MAC", ":".join("%02x" % b for b in self._sta.config("mac")))

    @property
    def linked(self):
        return self._t_ack is not None and time.ticks_diff(time.ticks_ms(), self._t_ack) < LINK_TIMEOUT_MS

    def poll(self):
        """Handle everything the receiver has sent. Call this every loop pass."""
        try:
            for _ in range(8):
                if not self._en.any():
                    break
                host, msg = self._en.recv(0)
                if host != RECEIVER_MAC or not msg:
                    continue
                kind = msg[:4]
                if kind == b"MSRA":
                    self._t_ack = time.ticks_ms()
                elif kind == b"MSRC":
                    try:
                        reply = self._on_command(msg[4:].decode(), time.ticks_ms())
                        if reply:
                            self.reply(reply)
                    except ValueError:
                        pass
                elif kind == b"MSRU":
                    reply = self._on_update(msg[4:])
                    if reply:
                        self.reply(reply)
        except OSError:
            pass

    def reply(self, data):
        try:
            self._en.send(BCAST, b"MSRV" + json.dumps(data).encode(), False)
        except OSError:
            pass

    def update(self, sample, control_data, status, sd_on, extra=None):
        now = time.ticks_ms()
        gyr = sample.get("gyro_dps")
        if gyr is not None:
            self._yaw += gyr[2] * time.ticks_diff(now, self._t_last) / 1000.0
        self._t_last = now
        try:
            self._np[0] = _wheel(now // 12) if self.linked else (0, 0, 0)
            self._np.write()
            if time.ticks_diff(now, self._t_status) >= STATUS_MS:
                self._t_status = now
                status["st"] = control_data["state"]
                status["thr"] = round(control_data["throttle_command"], 2)
                status["cap"] = round(control_data["safety_cap"], 2)
                data = b"MSRS" + json.dumps(status).encode()
                if len(data) > 250:              # radio limit: never lose the status over a long note
                    status.pop("note", None)
                    data = b"MSRS" + json.dumps(status).encode()
                self._en.send(BCAST, data, False)
                self._half = not self._half
                if extra is not None and self._half:
                    self._en.send(BCAST, b"MSRS" + json.dumps(extra).encode(), False)
            if time.ticks_diff(now, self._t_info) >= INFO_MS:
                self._t_info = now
                self._info["sd"] = sd_on
                self._en.send(BCAST, b"MSRI" + json.dumps(self._info).encode(), False)
            if time.ticks_diff(now, self._t_send) >= SEND_MS:
                self._t_send = now
                self._send(sample, now)
        except (OSError, ValueError):
            pass

    def _charge_rate(self, now):
        if time.ticks_diff(now, self._t_crate) >= 1000:
            self._t_crate = now
            try:
                b = self._i2c.readfrom_mem(0x36, 0x16, 2)
                v = (b[0] << 8) | b[1]
                self._crate = (v - 65536 if v > 32767 else v) * 0.208
            except OSError:
                pass
        return self._crate

    def _send(self, s, now):
        acc = s.get("acceleration_g")
        gyr = s.get("gyro_dps")
        dist = s.get("distance_cm")
        rs = s.get("range_status")
        cell = s.get("fuel_gauge_voltage_v") or 0.0
        flags = (1 - self._btn.value()) & 1
        if acc is not None and gyr is not None:
            flags |= 2
        if cell > 0:
            flags |= 4
        acc = acc or (0, 0, 0)
        gyr = gyr or (0, 0, 0)
        self._en.send(BCAST, struct.pack(
            PKT, b"MSR2", self._seq & 0xFFFF, now & 0xFFFFFFFF,
            *[_clamp(a * 1000, -32768, 32767) for a in acc],
            *[_clamp(g * 10, -32768, 32767) for g in gyr], self._yaw,
            65535 if dist is None else _clamp(dist * 10, 0, 65534),
            255 if rs is None else _clamp(rs, 0, 254),
            _clamp(cell * 1000, 0, 65535), _clamp((s.get("fuel_percent") or 0) * 10, 0, 65535),
            _clamp(self._charge_rate(now) * 100, -32768, 32767),
            _clamp((s.get("battery_v") or 0) * 1000, 0, 65535),
            _clamp((s.get("track_v") or 0) * 100, 0, 65535), flags), False)
        self._seq += 1
