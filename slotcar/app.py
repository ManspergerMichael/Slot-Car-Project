"""MSR car program: read sensors, choose the throttle for the drive mode, log, talk to the laptop.

Started by main.py (the launcher). This file and /Common can be updated over the radio.
"""

import json
import os
import random
import time

import machine

from Common import ota
from Common.clock import monotonic
from Common.control import BATT_PIT_V, CRASH, VehicleController
from Common.drive_assist import DriveAssist
from Common.learn import Learner
from Common.track import Tracker, SECTIONS
from Common.modes import LIMP_DEFAULT, AUTO_MAX_DEFAULT, DriveModes, FaultWatch, choose_start, pack_state, unpack_state
from Common.monitor import Monitor
from Common.motor_driver import MotorDriver
from Common.pins import (BATT_V, I2C_SCL, I2C_SDA, LED, MOTOR_IN1, MOTOR_IN2, SD_CS, SD_MISO,
                         SD_MOSI, SD_SCK, TRACK_V)
from Common.sd_logger import SDCardCSVLogger
from Common.telemetry import Telemetry

LOG_FILE = "/sd/data_v2.csv"
SETTINGS = "/settings.json"
LEARNED = "/learned.json"
BOOT_LOG = "/boot_log.txt"           # why the car restarted
LOOP_PERIOD_S = 0.02
LOG_FLUSH_INTERVAL_S = 1.0
INITIAL_THROTTLE = 0.05           # automatic: +5 % per 2 markers, up to the automatic limit
THROTTLE_INCREMENT = 0.05
LANDMARKS_PER_INCREMENT = 2
CONFIRM_MS = 10000                # an update is kept after running this long
WATCHDOG_MS = 2500                # no finished loop for this long: the chip restarts
HEALTHY_MS = 60000                # this long without a fault clears the restart count
UPDATE_SILENT_MS = 15000          # an update with no packets for this long is dropped

CSV_HEADER = ("run_id,lap_id,elapsed_s,landmark_count,turn_type,grade_type,"
              "accel_x_m_s2,accel_y_m_s2,accel_z_m_s2,accel_x_g,accel_y_g,accel_z_g,"
              "gyro_x_dps,gyro_y_dps,gyro_z_dps,imu_valid,"
              "track_v,battery_v,fuel_gauge_voltage_v,fuel_percent,"
              "distance_cm,range_status,new_landmark,crash_event,state,drive_mode,mode_reason,"
              "previous_throttle,requested_throttle,throttle_command,safety_cap" + chr(10))


def load_settings():
    try:
        with open(SETTINGS) as f:
            s = json.load(f)
        limp, auto = float(s["lp"]), float(s["am"])
        if 0.0 <= limp <= 1.0 and 0.0 <= auto <= 1.0:
            return limp, auto
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return LIMP_DEFAULT, AUTO_MAX_DEFAULT


def load_learned(learner):
    try:
        with open(LEARNED) as f:
            return learner.load(json.load(f))
    except (OSError, ValueError):
        return False


def vec(v):
    return ["", "", ""] if v is None else list(v)


def log_row(logger, s, c, modes, run_id, previous, requested, elapsed):
    row = [run_id, s["lap_id"], "{:.3f}".format(elapsed), s["landmark_count"], s["turn_type"], s["grade_type"]]
    row += vec(s["acceleration_m_s2"]) + vec(s["acceleration_g"]) + vec(s["gyro_dps"])
    row += [1 if s["imu_valid"] else 0, "{:.3f}".format(s["track_v"]), "{:.3f}".format(s["battery_v"]),
            "{:.3f}".format(s["fuel_gauge_voltage_v"]), "{:.1f}".format(s["fuel_percent"]),
            s["distance_cm"], s["range_status"], 1 if s["new_landmark"] else 0,
            1 if c["state"] == CRASH else 0, c["state"], modes.effective, modes.reason,
            "{:.2f}".format(previous), "{:.2f}".format(requested),
            "{:.2f}".format(c["throttle_command"]), "{:.2f}".format(c["safety_cap"])]
    logger.write_row(row)


def boot_note(text):
    try:
        size = os.stat(BOOT_LOG)[6]
    except OSError:
        size = 0
    try:
        with open(BOOT_LOG, "w" if size > 4000 else "a") as f:
            f.write(text + chr(10))
    except OSError:
        pass


def main(start_mode=None, note=""):
    try:
        _main(start_mode, note)
    except Exception as error:               # the motor is off by now; the launcher restarts the car
        boot_note("exception: " + repr(error))
        raise


def _main(start_mode=None, note=""):
    machine.Pin(2, machine.Pin.OUT, value=1)     # power to the STEMMA QT sensors and NeoPixel
    time.sleep_ms(100)
    i2c = machine.I2C(0, scl=machine.Pin(I2C_SCL), sda=machine.Pin(I2C_SDA), freq=400000)
    limp_power, auto_max = load_settings()
    rtc = machine.RTC()
    boot_note("start: reset_cause=%d saved=%s" % (machine.reset_cause(), bytes(rtc.memory())))
    mode, restarts, why = choose_start(unpack_state(rtc.memory()), start_mode)
    note = note or why
    if why:
        print("Start:", why, "-> mode", mode, "restarts", restarts)
    rtc.memory(pack_state(mode, restarts))
    modes = DriveModes(limp_power, auto_max, mode)
    faults = FaultWatch()
    learner = Learner()
    load_learned(learner)
    tracker = Tracker()
    updater = ota.Updater()
    t_packet = [0]
    commit = [False]
    save = [False]

    def on_command(text, now):
        if text[:3] == "LS:":
            section = percent = -1
            try:
                parts = text.split(":")
                if len(parts) != 3:
                    raise ValueError("invalid section throttle")
                section, percent = int(parts[1]), int(parts[2])
                learner.set_section_throttle(section, percent / 100.0, controller.throttle_cap)
            except ValueError as error:
                return {"op": "LS", "ok": 0, "s": section, "v": percent, "err": str(error)[:40]}
            return {"op": "LS", "ok": 1, "s": section, "v": percent}
        if text[:3] in ("LB:", "LC:") or text == "LZ":
            if text == "LZ":
                learner.reset()
            else:
                value = float(text[3:])
                if not 0.0 <= value <= 1.0:
                    raise ValueError("setting")
                if text[:2] == "LB":
                    learner.set_base(value)
                else:
                    learner.ceiling = value
                    learner.dirty = True
            return
        if modes.command(text, now) == "settings":
            save[0] = True

    def on_update(data):
        t_packet[0] = time.ticks_ms()
        reply = updater.handle(data)
        commit[0] = bool(reply.get("commit"))
        return reply

    motor = MotorDriver(MOTOR_IN1, MOTOR_IN2)
    motor.brake()
    controller = monitor = logger = spi = telemetry = None
    led = machine.Pin(LED, machine.Pin.OUT, value=0)
    try:
        try:
            telemetry = Telemetry(i2c, on_command, on_update)
        except Exception as error:               # radio problems must not stop the car
            print("Telemetry off:", error)
        monitor = Monitor(i2c, TRACK_V, BATT_V)
        controller = VehicleController(monitor, motor)
        imu_note = ""
        try:
            controller.calibrate()
        except RuntimeError as error:            # no IMU: carry on in limp
            print("IMU calibration failed:", error)
            controller.state = "WAIT"
        assist = DriveAssist()
        spi = machine.SPI(1, sck=machine.Pin(SD_SCK), mosi=machine.Pin(SD_MOSI), miso=machine.Pin(SD_MISO))
        try:
            logger = SDCardCSVLogger(spi, SD_CS, LOG_FILE, CSV_HEADER)
        except Exception as error:
            print("SD logging OFF, car keeps running:", error)
        start = monotonic()
        t_start = time.ticks_ms()
        run_id = "{:08x}".format(random.getrandbits(32))
        last_flush = last_print = start
        previous = 0.0
        yaw_bias = 0.0
        still = 0.0
        t_prev = None
        base = INITIAL_THROTTLE
        on_trial = start_mode is not None and note == "update on trial"
        loops = 0
        slowest = 0
        packed = {}
        packed_for = [None, None]

        def step(name):                      # only builds the text when the mode changes: 0.5 ms otherwise
            if packed_for[0] != modes.mode or packed_for[1] != restarts:
                packed_for[0], packed_for[1] = modes.mode, restarts
                packed.clear()
            data = packed.get(name)
            if data is None:
                data = packed[name] = pack_state(modes.mode, restarts, name)
            rtc.memory(data)

        # from here the chip restarts by itself if the loop stops; the motor is off while it does
        wdt = machine.WDT(timeout=WATCHDOG_MS)

        while True:
            t = monotonic()
            now = time.ticks_ms()
            wdt.feed()
            step("radio")      # names the step if the car restarts
            if telemetry is not None:
                telemetry.poll()
            if updater.active and time.ticks_diff(now, t_packet[0]) > UPDATE_SILENT_MS:
                updater.abort()
            modes.updating = updater.active
            if restarts and time.ticks_diff(now, t_start) > HEALTHY_MS:
                restarts = 0
            step("sensors")
            sample = controller.read()
            step("control")
            fault = faults.update(sample, sample["tof_fresh"], now)
            markers = sample["landmark_count"]
            if not assist.hold:                  # markers can't raise the speed downhill or into S8
                base = INITIAL_THROTTLE + (markers // LANDMARKS_PER_INCREMENT) * THROTTLE_INCREMENT
            auto = base + assist.update(sample, controller.state, controller.throttle_command, modes.effective != "auto")
            # where the car is on the track; the turn-rate offset is relearned while it sits still
            dt = 0.0 if t_prev is None else min(0.25, t - t_prev)
            t_prev = t
            gyr, acc = sample["gyro_dps"], sample["acceleration_g"]
            rate = side = 0.0
            if gyr is not None and acc is not None:
                side = acc[1]
                calm = controller.throttle_command == 0 and abs(gyr[2] - yaw_bias) < 40 and abs(acc[2]) > 0.8 and abs(side) < 0.2
                still = still + dt if calm else 0.0
                if still > 1.0:
                    yaw_bias += min(1.0, 2.0 * dt) * (gyr[2] - yaw_bias)
                rate = gyr[2] - yaw_bias
            else:
                tracker.lose("no IMU")
            section = tracker.section if tracker.known else None
            done = tracker.update(dt, rate, sample["new_landmark"])
            if done and done["clean"]:
                learner.lap(True, modes.effective == "learn")
            requested = modes.request(min(1.0, auto), fault, time.ticks_ms(),
                                      learner.throttle(tracker.trusted(), modes.limp_power))
            control = controller.update((t - start) * 1000, sample, requested, modes.effective == "limp")
            crashed = control["state"] == CRASH
            if learner.watch(dt, section, rate, side, crashed, modes.effective == "learn"):
                print("Learn: lowered at", SECTIONS[section] if section is not None else "?", learner.last_event)
            if crashed:
                tracker.lose("crash")
            for event in control["events"]:
                print(event)

            if commit[0]:                        # motor off before anything is replaced
                commit[0] = False
                motor.brake()
                try:
                    updater.check(wdt.feed)
                    updater.install(modes.mode, wdt.feed)
                    if telemetry is not None:
                        telemetry.reply({"op": "E", "ok": 1, "done": 1})
                    time.sleep_ms(150)
                    if logger is not None:
                        logger.deinit()
                    machine.reset()
                except Exception as error:
                    updater.abort()
                    if telemetry is not None:
                        telemetry.reply({"op": "E", "ok": 0, "err": str(error)[:40]})
            if on_trial and time.ticks_diff(now, t_start) > CONFIRM_MS:
                on_trial = False
                if ota.confirm():
                    print("Update kept")
                    note = "update kept"

            status = modes.status()
            status["mk"] = markers
            extra = {"x": 1}
            extra["pos"] = SECTIONS[tracker.section] if tracker.known else "?"
            extra["lap"] = tracker.laps
            extra["tr"] = [int(100 * x + 0.5) for x in learner.value]
            extra["mx"] = [int(100 * controller.throttle_cap) for _ in learner.value]
            extra["ml"] = slowest
            extra["lz"] = learner.ceiling
            extra["ev"] = learner.events
            extra["le"] = learner.last_event
            extra["as"] = assist.status()
            if note:
                status["note"] = note
            if telemetry is not None:
                telemetry.update(sample, control, status, logger is not None, extra)
            if save[0] and control["throttle_command"] == 0:   # flash writes pause the loop: only when stopped
                save[0] = False
                with open(SETTINGS, "w") as f:
                    json.dump({"lp": modes.limp_power, "am": modes.auto_max}, f)

            if learner.dirty and control["throttle_command"] == 0:   # flash pauses the loop: only when stopped
                learner.dirty = False
                with open(LEARNED, "w") as f:
                    json.dump(learner.pack(), f)

            step("sd")
            bad = fault != "" or control["state"] == CRASH or sample["battery_v"] < BATT_PIT_V
            led.value((int(t / (0.1 if bad else 0.5)) % 2) == 0)
            # RACE: no card writes while driving. They slow the loop and paused the car for over 1 s (2026-11-30)
            if logger is not None and not (modes.effective == "race" and control["throttle_command"] > 0):
                try:
                    log_row(logger, sample, control, modes, run_id, previous, requested, t - start)
                    if t - last_flush >= LOG_FLUSH_INTERVAL_S:
                        logger.flush()
                        last_flush = t
                except Exception as error:
                    print("SD write failed, logging OFF:", error)
                    logger = None
            step("end")
            slowest = max(slowest, int((monotonic() - t) * 1000))
            previous = control["throttle_command"]
            loops += 1
            if t - last_print >= 5.0:
                print("mode={} ({}) lap={} markers={} state={} throttle={:.2f} cap={:.2f} loop={:.0f} Hz".format(
                    modes.effective, modes.reason, sample["lap_id"], markers, control["state"],
                    control["throttle_command"], control["safety_cap"], loops / (t - last_print)))
                last_print = t
                loops = 0
            time.sleep(max(0, LOOP_PERIOD_S - (monotonic() - t)))
    finally:
        try:
            motor.brake()
        finally:
            for part in (monitor, logger, spi):
                try:
                    if part is not None:
                        part.deinit()
                except Exception:
                    pass
            motor.deinit()
            led.value(0)
