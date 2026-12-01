# Drive modes and radio updates (2026-11-30)

Replaces the older drive, wireless and encoder instructions in the dashboard and receiver READMEs.

| Mode | What the car does | Laptop link lost |
|---|---|---|
| AUTOMATIC | 5 % plus 5 % per 2 markers, up to the automatic limit (65 %) | keeps driving |
| TRAINING | Follows the dashboard; starts at 0 | stops after 0.6 s, stays at 0 until re-armed from 0 |
| LIMP | Limp power (65 %) | keeps driving |
| LEARN | Learned throttle per section, and keeps adjusting it | stops after 2 s, and goes to STOP |
| RACE | Learned throttle per section, locked | keeps driving |
| STOP | Brakes until another mode is chosen | stays stopped |

- **Automatic limp:** 5 bad IMU readings in a row, no ToF reading for 1.5 s, battery under 3.5 V, or an update arriving. It clears 3 s after the fault does. It never speeds the car up from STOP or from a lower training speed. Limp and the automatic limit are both 65 % (Justin, 2026-11-30); use Set both to keep them the same. From AUTOMATIC below the limit, limp can still raise the speed to 65 %.
- **Learning:** 8 sections (S2, S3, S4, S5, S6, S7a, S7b, S8), found from the gyro turn between ToF markers. Starts at 65 %, never above 72 %, not below 62 %. After 2 clean laps, some sections go up 1 %. A slide or crash lowers that section and the one before it by 2 %, and they never return to the failed level. S7b and S8 only go down. Section unknown: 65 %, nothing learned. Saved only while the throttle is 0. Not yet run on the real track.
- **Crash:** turning over 450 deg/s for 3 readings, or track power lost over 0.5 s. Recovery is at most 60 %, never above the request, and ends after 3 s.
- **Always stops:** no track power, or battery under 3.3 V. An SD card failure does not cause limp; it only stops logging.
- Limp with no IMU has no crash detection. **Watchdog:** if the loop stops for 2.5 s the chip restarts by itself; the motor can keep running for up to those 2.5 s. AUTOMATIC, LIMP and RACE come back in LIMP; TRAINING, LEARN and STOP come back stopped. After 5 restarts without a healthy minute it stays stopped. The reset button starts fresh, in AUTOMATIC.
- Power-up starts in AUTOMATIC, also after RACE (press RACE again). Wait 15 s with the car still. After an update the car restarts in LIMP, or STOP if it was in STOP, TRAINING or LEARN.
- Limp power and automatic limit are saved on the car, while it is stopped.

**Updates.** `main.py` is a launcher and needs USB. `app.py` and `/Common/*.py` can be sent by radio (Drive mode page, "Update the car by radio"). Files are checked (SHA-256 and syntax), the motor is braked, old files are kept, and the car restarts (about 5 s stopped). Kept after 10 s of running; undone after 2 failed starts.
The car accepts commands and updates only from the receiver's radio address. That stops accidents with other teams, not someone who deliberately copies the address.

**Dashboard:** run `Start_Bridge.bat`; it opens http://localhost:8766/. Other web pages can't send commands through it.

**SD log:** new file `/sd/data_v2.csv` (31 columns, adds drive_mode and mode_reason; no encoder, compass or thermistor). The old `data.csv` is untouched.

**Not used any more:** wheel encoder, motor thermistor, compass. Old versions are in `_archive_2026-11-29` and `car_micropython/board_backup_2026-11-29`.
