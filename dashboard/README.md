# MSR Car 1 live sensor dashboard

> **Outdated in parts (30 Nov 2026).** The dashboard now runs wirelessly through the receiver Feather: run `Start_Bridge.bat` (receiver on COM4) and open http://localhost:8766/. It also sends drive modes, limits, STOP and code updates, and can edit learned throttle by track section up to the configured controller safety cap. The Speed panel's wheel encoder, the compass heading and any NTC temperature readout no longer apply: the encoder and thermistor were removed and the magnetometer is not used. The USB stream described below is the old bench method. See `04_Software/README_Modes_and_Updates.md` for current use.

A web page that shows the car's sensors and driving status. Nothing needs installing; learned-throttle edits are saved on the car when it is stopped.

## Use it

1. Plug the car into the laptop with the USB-C data cable.
2. Close anything else that uses COM3 (Thonny, Arduino, mpremote, a serial monitor).
3. Double-click `Open_Dashboard.bat`, or open `MSR_Car_Dashboard.html` in **Microsoft Edge or Google Chrome**. Firefox can't open serial ports.
4. Press **Connect to car** and pick **USB-Enhanced-SERIAL CH9102 (COM3)**.
5. Keep the car still for about 2 seconds while it starts and calibrates the gyro. The tag at the top right changes to **LIVE**.
6. Put the car flat and press **Set level**. Press **Zero direction** to reset the turn angle and lap count.
7. **Start recording** saves every sample to a CSV in your Downloads folder when you press it again.

**Demo (no car)** plays made-up data so you can see the layout without the car.

## What it does

When you connect, the page stops whatever program is running on the car (Ctrl-C), then pastes `board_stream.py` into the car's MicroPython REPL and runs it **in RAM only**. It doesn't write to the flash or the SD card. Unplugging the car, or pressing its reset button, stops the stream and the car goes back to its own `main.py`.

While the stream runs, the motor driver inputs (IN1 GPIO 27, IN2 GPIO 33) are held low, so the motor can't run.

| Panel | Source |
|---|---|
| Status | I2C scan, sensor start-up results, SD card check (no mount), button GPIO 38, free memory |
| Speed | Wheel encoder on GPIO 32 (J3). Shows 0 until the encoder is fitted. Set the wheel diameter and marks per turn after you measure the wheel (20 mm and 4 marks are placeholders). Shows a speed dial in m/s and km/h, top speed, and a big lap counter with last and best lap (lap bar only, not the overpass) |
| Inclinometer | ICM-20948 accelerometer. Jeep-style dials: side view for pitch (IMU Y axis), rear view for roll (IMU X axis). OK under 15°, CAUTION 15 to 30°, DANGER over 30°. "Flip" boxes reverse pitch, roll or direction if the IMU is mounted the other way round |
| Direction | ICM-20948 gyro Z integrated since **Zero direction** (gyro bias is measured at start). Compass heading from the AK09916 magnetometer is uncalibrated, and the motor magnet will throw it off |
| Distance (ToF) | VL53L4CD, continuous ranging, 33 ms timing budget. Counts a "lap bar" each time the reading drops below the threshold |
| Battery | MAX17048: cell voltage, state of charge, charge rate (%/h). Also the GPIO 35 half-divider voltage |
| Track & motor | Track voltage on GPIO 34 (47k/10k divider), NTC on GPIO 39 (J4, shows NOT FITTED while open) |
| Acceleration | Raw X/Y/Z in g, plus the side-g peak over the last 10 s |

## Files

| File | What it is |
|---|---|
| `MSR_Car_Dashboard.html` | The dashboard. Built file, don't edit it by hand |
| `dashboard_template.html` | Page source |
| `board_stream.py` | MicroPython code that runs on the car and prints one JSON line (`D:{...}`) about 10 times a second |
| `build_dashboard.py` | Rebuilds the HTML after you edit either source: `python build_dashboard.py` |
| `Open_Dashboard.bat` | Opens the dashboard in Edge |

## Notes for the team code

`board_stream.py` contains working driver code you can reuse in `Common/`:
- STEMMA QT power: `Pin(2, Pin.OUT, value=1)` before any I2C.
- ICM-20948: wake with register 0x06 = 0x01. The compass needs bypass mode (0x0F = 0x02) and then the AK09916 at 0x0C, register 0x31 = 0x08.
- MAX17048: registers are big-endian.
- VL53L4CD: 16-bit register addresses, ST default configuration, then start ranging. Distance is register 0x0096.

If the page says **ERROR ON CAR**, read the connection log at the bottom for the MicroPython error.
