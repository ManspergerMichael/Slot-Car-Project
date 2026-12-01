# Slot-Car Program Audit and Operating Overview

Reviewed 26 November 2026 against `Documents/MSR_Development_Plan.docx` (version 1.2) and the source currently in this repository.

## Executive summary

This project is intended to make a 1/24 BRM Ford GT40 slot car control its speed autonomously. A Feather ESP32 reads motion, wheel, track-power, temperature, battery, and overhead-distance sensors; a small neural network proposes a throttle; rule-based controls limit or stop that request; and a DRV8871 drives the motor. The intended workflow is to collect on-car CSV data, train a model on a laptop with TensorFlow, export its weights and scaling to JSON, then run that model on the ESP32 with MicroPython.

The checkout contains the main pieces of that workflow: data collection, shared sensor/control modules, model training/export, and model inference/execution. It does not contain all of the plan's stated system. In particular, there is no ESP-NOW sender/receiver or laptop dashboard, no watchdog setup, and no shown startup for the Feather's switched STEMMA QT power. Several hardware-facing behaviors therefore need bench verification before track use. Most urgently, the code's `brake()` output is the same input pattern that `set_speed(-1.0)` uses for full reverse, not a distinct brake pattern.

This is a source review, not a hardware test. Sensor register behavior, board wiring, motor-driver truth tables, actual loop timing, and model performance have not been verified on the car.

## Project and electronics

The plan's system is a speed-only controller for a continuous 12 V slot track. The guide and slot determine steering. Track power reaches the motor through a DRV8871; a separate protected/bucked supply powers the Feather, with a LiPo intended to keep electronics alive through braid dropouts. The plan also specifies an ICM-20948 IMU, upward-facing VL53L4CD time-of-flight (ToF) sensor, wheel encoder, motor-can NTC thermistor, MAX17048 fuel gauge, and microSD logger.

The code assigns Feather GPIOs in `Common/pins.py`: analog inputs for track voltage, battery, and motor temperature; a rising-edge encoder input; I2C for the IMU/ToF/fuel gauge; SPI for SD; two PWM outputs for the motor; and an LED. `Common/vehicle_sensors.py` converts ADC readings to voltages and temperature and counts encoder pulses. `Common/imu.py` converts raw accelerometer/gyro values to physical units and calibrates gyro bias. `Common/section_classifier.py` smooths yaw and pitch estimates to label turns and grades.

The plan lists a switched STEMMA QT power pin on GPIO 2 and says it must be enabled at startup. Neither firmware entry point nor the pin configuration does this. The IMU and ToF code also does not visibly perform a sensor initialization/configuration sequence; the ToF reader reads a raw register and treats any successful I2C transaction as a valid range result. Confirm the actual sensor drivers, power-up sequence, and returned status against the selected boards before relying on these readings.

## What the program does

### 1. Data collection (`DataCollection/main.py`)

The collection program is intended to run directly on the ESP32 under MicroPython:

1. It creates the I2C bus, motor driver, status LED, sensor monitor, and SD logger.
2. It calibrates the IMU while the car is stationary, then waits for track power.
3. Every 20 ms, it reads a combined sensor sample and increases the requested throttle by 5 percentage points every two detected landmarks, starting at 10% and stopping at 100%.
4. It passes the request through the vehicle controller, reports state changes, blinks the LED, and appends sensor and control values to `/sd/data.csv`. It flushes periodically and on a newly detected fault.
5. It prints a brief status line every five seconds. Cleanup attempts to brake and release hardware and storage resources.

The CSV includes a run ID, landmark/lap counts, estimated distances and speed, IMU values and validity, voltage and temperature readings, ToF readings, crash/state values, and requested versus applied throttle. The collection throttle is an automated ramp, not a human-controlled labeling interface.

### 2. Sensor aggregation and position (`Common/monitor.py`)

`Monitor` reads all sensor wrappers and combines their outputs. Encoder pulse deltas are converted to distance with a fixed 15.7 mm per pulse; speed is a smoothed distance/time estimate. A ToF detection occurs when the wrapper returns a distance at or below 30 cm, and it is re-armed after distance reaches 35 cm. Every two detections increment the lap ID and reset lap distance. The classifier estimates straight/left/right and level/uphill/downhill from the IMU.

These are estimates, not direct knowledge of track geometry. The code does not distinguish the two landmarks by identity or location. The encoder calibration, landmark thresholds, and lap convention need validation on the actual car and track.

### 3. Model training and export (`Training/main.py`)

The laptop script loads collected CSV data, checks required columns and two-landmark lap numbering, labels crash samples and samples in the preceding 0.5 seconds, and excludes incomplete laps and invalid model-input rows. It splits whole run/lap groups into training, validation, and test partitions to reduce row-level leakage.

The target is not a direct optimization of lap time. It imitates median throttle requests from the fastest 25% of crash-free training laps, grouped by 0.5 m position bins and turn/grade label, with a 10% margin. The model uses 14 inputs: one-hot turn and grade fields, lap and total distance, speed, three acceleration components, three gyro components, and previous throttle. It is a dense 16/16 ReLU network with a sigmoid throttle output. Training standardizes features, uses early stopping, saves a Keras model, and exports weights, feature order, scaling, and section caps to JSON.

At runtime `Common/model_inference.py` evaluates that JSON network without TensorFlow or NumPy. Its output is clamped to 0-1 and limited by an exported cap for the current turn/grade combination.

### 4. Model execution and safety (`Execution/main.py`, `Common/control.py`)

The execution program uses the same sensor/controller setup and requests calibration before entering its loop. It loads `/throttle_model.json`; if loading fails, or a feature input fails, it requests a fixed 0.30 throttle fallback. The loop is scheduled every 20 ms (nominally 50 Hz).

`VehicleController` starts in BOOT, calibrates into WAIT, and enters RACE when track voltage is detected. In RACE it limits requested throttle to the current cap, ramps increases by at most 0.05 per loop, and commands the motor. It enters CRASH after track voltage remains below 9 V for over 500 ms or after a lateral acceleration threshold is exceeded. When track voltage returns it enters RECOVER at up to 0.30 until a new landmark is detected. It derates above 80 C, stops above 100 C or below 3.3 V battery voltage, and sets the throttle cap to zero when the IMU is invalid.

The model is advisory; the controller is intended to constrain every motor command. The execution loop itself does not write the SD log or provide telemetry; those are not currently shared with the collection entry point.

## Audit findings and plan-to-code gaps

| Priority | Finding | Why it matters |
|---|---|---|
| High | `MotorDriver.brake()` sets IN1 low and IN2 to 100% duty. `set_speed(-1.0)` sets the same outputs. | A safety stop or startup/cleanup brake therefore appears to command full reverse under the code's own output mapping, rather than a separate brake state. This conflicts with the plan's stated brake input pattern. Verify the DRV8871 configuration and truth table, correct the output logic, and test with the motor disconnected before track operation. |
| High | The plan requires GPIO 2 to power the STEMMA QT bus; the firmware does not enable it. | I2C peripherals may remain unpowered or unavailable, preventing calibration and reliable sensing. |
| High | The custom ToF wrapper does not parse a sensor range-status field; it returns status 0 for every successful register read. | The monitor may count invalid/stale readings as landmarks. The reader also shows no ranging setup. Validate detection with real sensor output at speed. |
| Medium | README/plan describe a fixed safe throttle fallback for invalid IMU data, but `VehicleController._safety_cap()` sets the cap to zero when `imu_valid` is false. | The actual behavior is a stop request, not the documented fallback. Confirm which behavior is intended and make the documentation and implementation agree. |
| Medium | The plan includes ESP-NOW telemetry, a second Feather receiver, a laptop dashboard, and a hardware watchdog. | No implementation for these is present in the checkout. The execution loop does not transmit telemetry, and neither entry point configures `machine.WDT`. The development plan's live-monitoring and watchdog recovery procedures are not delivered by this code. |
| Medium | Temperature fault handling has no explicit ADC-rail/open/short check. | A thermistor wiring fault can produce an implausible but numerically valid temperature, depending on which side is open or shorted. Treat out-of-range readings as a fault and test both failure modes. |
| Medium | The planned input "distance since last overhead landmark" is not represented as such. `Monitor` resets distance after every second detection, so `lap_distance_m` is distance within the current lap. | This differs from the plan's input description; verify that training and deployment use the intended position reference. |
| Medium | Wheel distance uses a fixed 15.7 mm per pulse. The plan's example encoder geometry estimates about 11 mm per stripe for an 8-stripe, 28 mm tire. | A calibration mismatch biases speed and position features and can make lap/section labels unreliable. Measure pulses per revolution and tire circumference on the assembled car. |
| Medium | The planned race thresholds mention warning/stop points around 70/80/90 C, while code only derates above 80 C and stops above 100 C. | Agree on safe motor limits based on the motor and thermistor mounting, then align code, dashboard/checklists, and plan. |
| Low | `Common/wifi_connector.py` is a standalone WiFi scanning/connection demo containing a hard-coded network credential. It is not imported by the car entry points and conflicts with the plan's no-router/no-school-WiFi boundary. | Remove the credential from the project and rotate it if it is still valid; keep unused network demo code out of the deployment. The credential value is intentionally not repeated here. |
| Low | The SD logger imports `sdcard`, but this repository does not include that module; README instructs users to copy it to the board. No tests directory or trained JSON model is present in the checkout. | Deployment depends on a separately supplied SD driver and a model artifact generated from real data. The documented host test command cannot be confirmed from this checkout. |

The plan also describes persistent or section-specific crash learning and a re-slot process. The current controller reduces one in-memory global cap for a track-voltage crash; it does not persist the cap across reset or learn a lower cap for the crash location. Model section caps are generated during training, but are based on observed crash-free requested throttle grouped by turn/grade, not a persistent race-time update.

## Deployment and validation notes

The README documents flashing the provided MicroPython firmware, copying `Common/` and an entry point to the board, adding an SD-card driver, and inserting a FAT-formatted card. For training, run `Training/main.py` against collected data, then copy the exported JSON and `Execution/main.py` to the ESP32. Host requirements (TensorFlow, pandas, NumPy, and related tools) are separate from MicroPython.

Before any powered track run:

1. Resolve the motor-driver brake/reverse behavior and verify all PWM states with the motor disconnected.
2. Confirm Feather pin assignments, GPIO 2 peripheral power, and ADC divider scaling on the exact board revision.
3. Verify sensor initialization, IMU axis orientation/calibration, ToF validity/status handling, encoder distance per pulse, and temperature-fault behavior.
4. Bench-test track-power loss, low battery, invalid IMU, over-temperature, and crash recovery; confirm the motor reaches a safe state in each case.
5. Measure loop execution time and SD write latency, and test with a real microSD card and the exact `sdcard.py` implementation.
6. Compare exported MicroPython predictions to TensorFlow on held-out examples before installing a model. Then establish the fixed-throttle baseline and validate progressively longer track runs.

No evidence in this repository establishes that the electronics have been assembled, the loop sustains 50 Hz, the model beats the baseline, or the system can meet the 24-hour endurance target.
