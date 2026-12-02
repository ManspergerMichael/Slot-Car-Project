# System map

This repository contains the MicroPython car controller, a wireless receiver,
and a browser dashboard. The car can run autonomously; the dashboard is mainly
for monitoring and sending operator commands.

## Runtime overview

```text
                         ┌─────────────────────────────────────┐
                         │ Laptop dashboard                    │
                         │ dashboard/MSR_Car_Dashboard.html    │
                         │ display · controls · CSV · updates  │
                         └──────────────────┬──────────────────┘
                                  USB serial │
                         (direct, bench only)│
                                            ▼
┌─────────────────────┐             ┌─────────────────────┐
│ Car ESP32           │   ESP-NOW   │ Receiver ESP32      │
│ slotcar/main.py     ├────────────►│ receiver/main.py   ├── USB serial ──┘
│ slotcar/app.py      │◄────────────┤ receiver_stream.py │
└──────────┬──────────┘  commands   └─────────────────────┘
           │
           ├── sensors and track state
           ├── drive-mode and safety controller ──► motor driver
           ├── CSV logger ──► microSD
           └── telemetry / update handling

Optional laptop bridge:
dashboard ── localhost HTTP / server-sent events ── serial_bridge.ps1 ── USB
```

The wireless path is the normal live dashboard connection. The direct USB path
is a separate bench sensor stream that runs `dashboard/board_stream.py` in RAM;
it holds the motor-driver inputs low and does not replace the car's installed
controller.

## Car firmware: `slotcar/`

`slotcar/main.py` and `slotcar/app.py` start the controller and coordinate the
sensor, drive, logging, and update work. The `slotcar/Common/` package separates
those responsibilities:

| Area | Modules | Role |
|---|---|---|
| Hardware and timing | `pins.py`, `clock.py` | Board pin assignments and monotonic timing shared across runtimes. |
| Sensor input | `imu.py`, `tof_sensor.py`, `fuel_gauge.py`, `vehicle_sensors.py` | Read motion, distance/landmarks, battery, and track voltage. |
| Vehicle state | `monitor.py`, `section_classifier.py`, `track.py` | Combine readings, infer track section/grade, and track position. |
| Driving | `modes.py`, `control.py`, `drive_assist.py`, `motor_driver.py` | Select operating mode, apply safety limits and assistance, and drive the motor. |
| Learning and storage | `learn.py`, `sd_logger.py` | Maintain learned throttle by track section and write run data to microSD. |
| Communication and updates | `telemetry.py`, `ota.py` | Exchange car telemetry/commands over ESP-NOW and apply reversible code updates. |

The application loop consumes sensor and track state, chooses a requested
throttle for the selected mode, applies the safety controller before output,
and records data when logging is enabled. Sensor and control failures can
therefore affect driving behavior; the dashboard's display is not the safety
controller.

## Wireless telemetry and commands

1. The car packages telemetry in the binary format defined by
   `slotcar/Common/telemetry.py` and sends it over ESP-NOW.
2. `receiver/receiver_stream.py` (also deployed as `receiver/main.py`) receives
   car packets, tracks packet sequence gaps and signal strength, then prints
   dashboard records over USB. Samples become `D:` JSON lines; startup,
   status, update, and link records use their own prefixes.
3. The dashboard reads those lines and updates sensor panels, track/map
   estimates, connection status, and optional CSV recording.
4. Dashboard mode, throttle, STOP, and learning commands travel back through
   the receiver to the car. Car status records let the page confirm commands.
5. Radio updates are split into acknowledged chunks by the dashboard and
   handled by `slotcar/Common/ota.py`; the car validates the update and can
   restore its previous code if the new version fails.

The `D:` line format is a browser-facing representation, distinct from the
packed ESP-NOW packet. Keep the sender and receiver packet layouts in sync.

## Dashboard and host-side files

| Path | Role |
|---|---|
| `dashboard/dashboard_template.html` | Dashboard markup, styling, and browser-side connection, rendering, controls, and update code. |
| `dashboard/board_stream.py` | Temporary USB bench stream for sensor checks; emits `I:` startup information and periodic `D:` JSON samples. |
| `receiver/receiver_stream.py` | Receiver program embedded in the dashboard and deployed as receiver `main.py`. |
| `dashboard/build_dashboard.py` | Inserts both MicroPython programs into template placeholders and writes the built page. |
| `dashboard/MSR_Car_Dashboard.html` | Generated dashboard page; rebuild rather than editing it by hand. |
| `dashboard/serial_bridge.ps1` | Optional local HTTP/SSE-to-serial bridge when browser serial access is unavailable. |
| `dashboard/Start_Bridge.bat`, `dashboard/Open_Dashboard.bat` | Windows launch helpers for the bridge and dashboard. |
| `receiver/main.py` | Deployed receiver entry point; kept in sync with `receiver_stream.py`. |

The optional bridge serves the generated page on localhost, streams receiver
serial lines to the browser using server-sent events, and writes dashboard
commands back to the receiver's serial port.

## Build and verification

After editing the template or either embedded program, rebuild the page from
the repository root:

```powershell
python dashboard\build_dashboard.py
```

The car and receiver run MicroPython on ESP32 hardware. The dashboard build
script uses host Python; its dependencies and any model-development tools are
separate from the firmware runtime.
