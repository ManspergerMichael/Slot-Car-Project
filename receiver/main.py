# receiver_stream.py - MSR laptop receiver: radio (ESP-NOW) <-> USB serial. Saved as main.py on the receiver.
# To the laptop:  D: sample   I: car info   S: car status   V: update reply   L: link quality   R: receiver info
# From the laptop, one line each:
#   STOP  AUTO  LIMP  TRAIN  LEARN  RACE  K (still watching)  LB:/LC: (learn base/limit)  LS:<section>:<percent> (section throttle)  LZ (forget)  T:0.250 (training throttle)  LP:0.38 (limp power)  AM:0.30 (automatic limit)
#   U:<base64>  one update packet for the car
# The car only listens to this receiver's radio address.

import time, json, struct, sys, select, binascii, network, espnow, neopixel
from machine import Pin

PKT = "<4sHI3h3hfHBHHhHHB"               # must match Common/telemetry.py
PKT_LEN = struct.calcsize(PKT)
CAR_MAC = bytes((0x8C, 0x94, 0xDF, 0x31, 0x39, 0xB8))
WORDS = ("STOP", "AUTO", "LIMP", "TRAIN", "LEARN", "RACE", "K", "LZ")

Pin(2, Pin.OUT, value=1)
np = neopixel.NeoPixel(Pin(0), 1)

def wheel(h):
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

sta = network.WLAN(network.STA_IF)
sta.active(True)
sta.disconnect()
en = espnow.ESPNow()
en.active(True)
en.add_peer(CAR_MAC)
print("R:" + json.dumps({"mac": ":".join("%02x" % b for b in sta.config("mac")), "v": 2}))

def forward(line):
    """Check one laptop line and send it to the car."""
    if line[:2] == "U:":
        en.send(CAR_MAC, b"MSRU" + binascii.a2b_base64(line[2:]), False)
    elif line[:3] == "LS:":
        parts = line.split(":")
        if len(parts) == 3 and 0 <= int(parts[1]) < 8 and 0 <= int(parts[2]) <= 100:
            en.send(CAR_MAC, b"MSRC" + line.encode(), False)
    elif line in WORDS or (line[:2] == "T:" or line[:3] in ("LP:", "AM:", "LB:", "LC:")) and 0.0 <= float(line[line.index(":") + 1:]) <= 1.0:
        en.send(CAR_MAC, b"MSRC" + line.encode(), False)

poll = select.poll()
poll.register(sys.stdin, select.POLLIN)
buf = ""
got = lost = 0
last_seq = None
t_stat = t_ack = time.ticks_ms()
t_rx = None
while True:
    host, msg = en.recv(5)
    if msg and host == CAR_MAC:
        t_rx = time.ticks_ms()
        kind = msg[:4]
        if kind == b"MSR2" and len(msg) == PKT_LEN:
            f = struct.unpack(PKT, msg)
            if last_seq is not None:
                gap = (f[1] - last_seq - 1) & 0xFFFF
                if gap < 1000:
                    lost += gap
            last_seq = f[1]
            got += 1
            d = {"t": f[2], "yaw": round(f[9], 1), "seq": f[1], "batt_v": f[15] / 1000, "track_v": f[16] / 100,
                 "btn": f[17] & 1, "tof_mm": None if f[10] == 65535 else f[10], "tof_st": None if f[11] == 255 else f[11]}
            if f[17] & 2:
                d["acc"] = (f[3] / 1000, f[4] / 1000, f[5] / 1000)
                d["gyr"] = (f[6] / 10, f[7] / 10, f[8] / 10)
            if f[17] & 4:
                d["cell_v"] = f[12] / 1000
                d["soc"] = f[13] / 10
                d["crate"] = f[14] / 100
            print("D:" + json.dumps(d))
        elif kind in (b"MSRS", b"MSRI", b"MSRV"):
            print({b"MSRS": "S:", b"MSRI": "I:", b"MSRV": "V:"}[kind] + msg[4:].decode())
    while poll.poll(0):
        ch = sys.stdin.read(1)
        if ch in (chr(10), chr(13)):
            line, buf = buf.strip(), ""
            if line:
                try:
                    forward(line)
                except (OSError, ValueError):
                    pass
        elif len(buf) < 240:
            buf += ch
    now = time.ticks_ms()
    linked = t_rx is not None and time.ticks_diff(now, t_rx) < 1500
    np[0] = wheel(now // 12) if linked else (0, 0, 0)
    np.write()
    if time.ticks_diff(now, t_ack) >= 500:
        t_ack = now
        try:
            en.send(CAR_MAC, b"MSRA", False)
        except OSError:
            pass
    if time.ticks_diff(now, t_stat) >= 1000:
        try:
            rssi = en.peers_table[CAR_MAC][0] if linked else None
        except KeyError:
            rssi = None
        print("L:" + json.dumps({"pps": got, "lost": lost, "rssi": rssi, "car": ":".join("%02x" % b for b in CAR_MAC)}))
        got = lost = 0
        t_stat = now
