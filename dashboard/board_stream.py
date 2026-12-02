"""Stream MSR Car 1 sensor readings to the laptop dashboard over USB.

The dashboard pastes this script into the car's MicroPython REPL. It runs in
RAM only; reset the board or press Ctrl-C in the REPL to stop the stream.
The motor-driver inputs stay low, so this script does not drive the motor.
"""
import time, math, json, gc, struct

from machine import Pin, I2C, ADC

# Keep both motor-driver inputs low (coast) throughout sensor monitoring.
IN1 = Pin(27, Pin.OUT, value=0)            # DRV8871 IN1, held low
IN2 = Pin(33, Pin.OUT, value=0)            # DRV8871 IN2, held low
Pin(2, Pin.OUT, value=1)                   # Feather V2: power to STEMMA QT + NeoPixel
time.sleep_ms(100)
# Discover connected I2C devices once; later initialization uses these addresses.
i2c = I2C(0, scl=Pin(20), sda=Pin(22), freq=400000)
found = i2c.scan()

def s16be(b, i):
    """Decode a signed 16-bit, big-endian value starting at byte index i."""
    v = b[i] << 8 | b[i + 1]
    return v - 65536 if v > 32767 else v

def s16le(b, i):
    """Decode a signed 16-bit, little-endian value starting at byte index i."""
    v = b[i + 1] << 8 | b[i]
    return v - 65536 if v > 32767 else v

# ---------------- ICM-20948 inertial sensor (0x69) ----------------
IMU = 0x69
imu_ok = IMU in found
if imu_ok:
    try:
        # Select register banks and wake the chip with its gyroscope enabled.
        i2c.writeto_mem(IMU, 0x7F, b"\x00")   # register bank 0
        i2c.writeto_mem(IMU, 0x06, b"\x01")   # PWR_MGMT_1: wake, auto clock
        i2c.writeto_mem(IMU, 0x07, b"\x00")   # PWR_MGMT_2: accel + gyro on
        i2c.writeto_mem(IMU, 0x7F, bytes([0x20]))
        i2c.writeto_mem(IMU, 0x01, bytes([0x07]))   # gyro +/-2000 deg/s
        i2c.writeto_mem(IMU, 0x7F, bytes([0]))
        time.sleep_ms(50)
        time.sleep_ms(20)
    except OSError:
        imu_ok = False

# ---------------- MAX17048 battery fuel gauge (0x36) ----------------
GAUGE = 0x36
gauge_ok = GAUGE in found

# ---------------- VL53L4CD time-of-flight distance sensor (0x29) ----------------
TOF = 0x29
# ST ULD's default configuration bytes for registers 0x2D through 0x87.
TOF_CFG = bytes((
    0x12, 0x00, 0x00, 0x11, 0x02, 0x00, 0x02, 0x08, 0x00, 0x08, 0x10, 0x01, 0x01, 0x00, 0x00, 0x00,
    0x00, 0xff, 0x00, 0x0F, 0x00, 0x00, 0x00, 0x00, 0x00, 0x20, 0x0b, 0x00, 0x00, 0x02, 0x14, 0x21,
    0x00, 0x00, 0x05, 0x00, 0x00, 0x00, 0x00, 0xc8, 0x00, 0x00, 0x38, 0xff, 0x01, 0x00, 0x08, 0x00,
    0x00, 0x01, 0xcc, 0x07, 0x01, 0xf1, 0x05, 0x00, 0xa0, 0x00, 0x80, 0x08, 0x38, 0x00, 0x00, 0x00,
    0x00, 0x0f, 0x89, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x07, 0x05, 0x06, 0x06, 0x00,
    0x00, 0x02, 0xc7, 0xff, 0x9B, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00))   # registers 0x2D..0x87 (ST ULD default)
TOF_STATUS = (255, 255, 255, 5, 2, 4, 1, 7, 3, 0, 255, 255, 9, 13, 255, 255, 255, 255, 10, 6, 255, 255, 11, 12)

def tw(reg, data):
    """Write bytes to a 16-bit-addressed time-of-flight sensor register."""
    i2c.writeto_mem(TOF, reg, data, addrsize=16)

def tr(reg, n):
    """Read n bytes from a 16-bit-addressed time-of-flight sensor register."""
    return i2c.readfrom_mem(TOF, reg, n, addrsize=16)

def tof_ready():
    """Return whether the sensor's data-ready flag matches its active polarity."""
    pol = 0 if (tr(0x0030, 1)[0] & 0x10) else 1
    return (tr(0x0031, 1)[0] & 1) == pol

tof_ok = False
tof_err = ""
if TOF in found:
    try:
        for _ in range(100):                   # wait for the sensor to boot
            if tr(0x00E5, 1)[0] == 3:
                break
            time.sleep_ms(1)
        tw(0x002D, TOF_CFG)
        tw(0x0087, b"\x40")                    # start one ranging to run VHV
        t0 = time.ticks_ms()
        while not tof_ready():
            if time.ticks_diff(time.ticks_ms(), t0) > 1000:
                raise OSError("VHV timeout")
            time.sleep_ms(1)
        tw(0x0086, b"\x01")                    # clear interrupt
        tw(0x0087, b"\x00")                    # stop
        tw(0x0008, b"\x09")                    # VHV config
        tw(0x000B, b"\x00")
        tw(0x0024, bytes((5, 0)))
        # Convert the 33 ms timing budget into the sensor's encoded timeout values.
        osc = int.from_bytes(tr(0x0006, 2), "big")
        macro = int(2304 * (1073741824.0 / osc)) >> 6
        tb = (33000 - 2500) << 12
        tw(0x006C, b"\x00\x00\x00\x00")        # intermeasurement 0 = back-to-back ranging
        for reg, mult in ((0x005E, 16), (0x0061, 12)):
            tmp = (macro * mult) >> 6
            ls = (tb + (tmp >> 1)) // tmp - 1
            ms = 0
            while ls & 0xFFFFFF00:
                ls >>= 1
                ms += 1
            tw(reg, bytes((ms, ls & 0xFF)))
        tw(0x0087, b"\x21")                    # start continuous ranging
        tof_ok = True
    except OSError as e:
        tof_err = str(e)

tof_mm = None
tof_st = None
def tof_read():
    """Refresh the latest distance (mm) and decoded range status when ready."""
    global tof_mm, tof_st
    if not tof_ok:
        return
    try:
        if tof_ready():
            raw = tr(0x0089, 1)[0] & 0x1F
            tof_st = TOF_STATUS[raw] if raw < 24 else 255
            tof_mm = int.from_bytes(tr(0x0096, 2), "big")
            tw(0x0086, b"\x01")
    except OSError:
        pass

# ---------------- analog inputs and button ----------------
def adc(p):
    """Create an ADC input using the board's wide input attenuation range."""
    a = ADC(Pin(p))
    a.atten(ADC.ATTN_11DB)
    return a
a_track, a_batt = adc(34), adc(35)

button = Pin(38, Pin.IN)

def volts(a, n=4):
    """Return the average of n ADC readings in volts."""
    return sum(a.read_uv() for _ in range(n)) / n / 1e6

# ---------------- SD card presence check (no mount or writes) ----------------
sd_ok = False
try:
    import sys
    if "/lib" not in sys.path:
        sys.path.append("/lib")
    import sdcard
    from machine import SPI
    spi = SPI(2, baudrate=400000, sck=Pin(5), mosi=Pin(19), miso=Pin(21))
    sd = sdcard.SDCard(spi, Pin(4, Pin.OUT, value=1))
    sd_gb = sd.ioctl(4, 0) * 512 / 1e9
    sd_ok = True
    spi.deinit()
except Exception:
    sd_gb = 0

# Estimate stationary gyro offsets so subsequent angular-rate readings start
# near zero. The car should remain still during these 50 samples (about 0.5 s).
gbias = [0.0, 0.0, 0.0]
if imu_ok:
    try:
        for _ in range(50):
            b = i2c.readfrom_mem(IMU, 0x33, 6)
            for k in range(3):
                gbias[k] += s16be(b, 2 * k) / 16.4 / 50
            time.sleep_ms(10)
    except OSError:
        pass

# Send one startup record describing detected hardware and calibration.
info = json.dumps({"gbias": [round(g, 2) for g in gbias],"i2c": ["0x%02x" % a for a in found], "imu": imu_ok,
                          "gauge": gauge_ok, "tof": tof_ok, "tof_err": tof_err,
                          "sd": sd_ok, "sd_gb": round(sd_gb, 1), "link": "usb"})
print("I:" + info)

# ---------------- periodic telemetry stream ----------------
# Every record starts with "D:" and contains JSON for the dashboard parser.
# The loop maintains an approximately 100 ms period, including sensor reads.
PERIOD_MS = 100
yaw = 0.0
last = time.ticks_ms()
n = 0
while True:
    t = time.ticks_ms()
    dt = time.ticks_diff(t, last) / 1000
    last = t
    d = {"t": t}
    if imu_ok:
        try:
            # Acceleration is in g; angular rate is in degrees/second.
            b = i2c.readfrom_mem(IMU, 0x2D, 12)
            ax, ay, az = s16be(b, 0) / 16384, s16be(b, 2) / 16384, s16be(b, 4) / 16384
            gx = s16be(b, 6) / 16.4 - gbias[0]
            gy = s16be(b, 8) / 16.4 - gbias[1]
            gz = s16be(b, 10) / 16.4 - gbias[2]
            # Reorient the upside-down sensor axes into car coordinates:
            # forward, left, up; integrate corrected vertical rate for yaw.
            ax, ay, az = ay, ax, -az          # upside-down chip -> car frame (forward, left, up)
            gx, gy, gz = gy, gx, -gz
            yaw += gz * dt
            d["acc"] = (round(ax, 3), round(ay, 3), round(az, 3))
            d["gyr"] = (round(gx, 2), round(gy, 2), round(gz, 2))
            d["yaw"] = round(yaw, 1)
        except OSError:
            d["imu_err"] = 1
    if gauge_ok and n % 5 == 0:
        try:
            # Poll the battery gauge every fifth record to reduce I2C traffic.
            v = i2c.readfrom_mem(GAUGE, 0x02, 2)
            s = i2c.readfrom_mem(GAUGE, 0x04, 2)
            c = i2c.readfrom_mem(GAUGE, 0x16, 2)
            d["cell_v"] = round((v[0] << 8 | v[1]) * 78.125e-6, 3)
            d["soc"] = round(s[0] + s[1] / 256, 1)
            d["crate"] = round(s16be(c, 0) * 0.208, 2)    # % per hour, negative = discharging
        except OSError:
            pass
    tof_read()
    d["tof_mm"] = tof_mm
    d["tof_st"] = tof_st
    d["track_v"] = round(volts(a_track) * 5.7, 2)
    d["batt_v"] = round(volts(a_batt) * 2, 2)
    d["btn"] = 1 - button.value()
    if n % 10 == 0:
        # Reclaim temporary JSON/read buffers periodically and report free RAM.
        gc.collect()
        d["mem"] = gc.mem_free()
    print("D:" + json.dumps(d))
    n += 1
    IN1.value(0)
    IN2.value(0)
    time.sleep_ms(max(0, PERIOD_MS - time.ticks_diff(time.ticks_ms(), t)))
