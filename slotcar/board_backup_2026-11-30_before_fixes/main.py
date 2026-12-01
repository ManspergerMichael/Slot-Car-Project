"""Launcher. Never changed by radio updates. Starts app.py and undoes a bad update.

Hold the Feather's SW38 button just after a reset to skip the app and get the prompt.
"""

import json
import os
import sys

PENDING = "/ota/pending.json"
MAX_TRIES = 2


def load_pending(root=""):
    try:
        with open(root + PENDING) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _exists(path):
    try:
        os.stat(path)
        return True
    except OSError:
        return False


def _replace(src, dst):
    try:
        os.rename(src, dst)              # replaces in one step on the car's file system
    except OSError:
        os.remove(dst)
        os.rename(src, dst)


def rollback(root, journal):
    for item in journal["files"]:
        dst = root + item["path"]
        bak = "%s/ota/%d.bak" % (root, item["n"])
        if not item["had"]:
            if _exists(dst):
                os.remove(dst)
        elif _exists(bak):
            with open(bak, "rb") as a, open(dst + ".t", "wb") as b:
                while True:
                    d = a.read(512)
                    if not d:
                        break
                    b.write(d)
            _replace(dst + ".t", dst)
    os.remove(root + PENDING)


def prepare(root=""):
    """Returns (start mode or None, note). Counts the start attempts of a new update."""
    journal = load_pending(root)
    if journal is None:
        return None, ""
    half = any(_exists("%s/ota/%d.new" % (root, i["n"])) for i in journal["files"])
    if half or journal["tries"] >= MAX_TRIES:
        rollback(root, journal)
        return journal["mode"], "update undone"
    journal["tries"] += 1
    with open(root + PENDING + ".t", "w") as f:
        json.dump(journal, f)
    _replace(root + PENDING + ".t", root + PENDING)
    return journal["mode"], "update on trial"


def motor_off():
    import machine
    for pin in (27, 33):
        machine.Pin(pin, machine.Pin.OUT, value=0)


def run():
    import machine
    motor_off()
    if machine.Pin(38, machine.Pin.IN).value() == 0:
        print("Button held: app not started")
        return
    rtc = machine.RTC()
    if rtc.memory() == b"HOLD":          # Ctrl-C was pressed: stay at the prompt, watchdog off
        rtc.memory(b"")
        print("Stopped by Ctrl-C: app not started")
        return
    mode, note = prepare()
    if note:
        print("Launcher:", note)
    try:
        import app
        app.main(mode, note)
    except KeyboardInterrupt:
        motor_off()
        rtc.memory(b"HOLD")
        machine.reset()                  # the only way to turn the watchdog off
    except BaseException as error:
        motor_off()
        sys.print_exception(error)
        # restart: an update on trial is retried then undone; otherwise the app comes back in
        # limp or stopped, and stays stopped after too many restarts (see modes.choose_start)
        import time
        time.sleep(1)
        machine.reset()


if __name__ == "__main__":
    run()
