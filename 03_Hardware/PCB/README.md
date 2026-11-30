# MSR Car 1 carrier board v1.0

> **As built (30 Nov 2026):** the DRV8871 (U1), MPM3610 (U2) and microSD (U6) are soldered straight to the board, not plugged into sockets, so they can't be unplugged. The encoder was removed on 28 Nov, so J3 is not used (R3 and R4 are on the board but do nothing). The thermistor was removed on 29 Nov and J4 is not fitted. J5 is not fitted either: measure 12 V at C1+ and 5 V at C2+. Bench checks passed on 29 Nov (no bridges, pull-ups OK, I2C 20 of 20 scans, SD 20 of 20 starts). First 12 V on this board is still pending. The schematic PDF and KiCad files still show J3 and J4.

One board that replaces the Perma-Proto power hub and most of the loose wiring. The Feather, DRV8871, MPM3610 buck and microSD breakout plug into female sockets. The hub circuit (fuse, diodes, capacitors, sense divider, pull-ups) is built into the board.

| File | What it is |
|---|---|
| `2026-11-09_MSR_Carrier_PCBWay_Gerbers_v01.zip` | Gerbers + Excellon drill files (sent to OSH Park) |
| `2026-11-09_MSR_Carrier_Schematic_v01.pdf` | Schematic (A3). Use it in the TDP |
| `2026-11-09_MSR_Carrier_BOM_v02.csv` | Parts list: what you have (from the 2 Nov Adafruit order) and where to buy the rest |
| `2026-11-09_MSR_Assembly_Instructions_v03.pdf` (in `../Assembly_Instructions`) | Build instructions updated for this board |
| `2026-11-09_MSR_Carrier_Preview_v01.pdf` | Top and bottom view of the bare board |
| `KiCad/` | KiCad 7 project (`carrier.kicad_pro`, `.kicad_sch`, `.kicad_pcb`). Opens in KiCad 7 or 8 |
| `KiCad/scripts/` | The Python that generated the board, routed it and checked it |

## Board summary

- 84 × 60 mm, 2 layers, 1.6 mm FR-4, 1 oz copper, ground pour on both sides.
- All parts through-hole (hand solder). 79 plated holes plus 3 vias, 4 × M2 mounting holes (2.2 mm, not plated).
- Tracks: 1.2 mm for the 12 V path, 0.8 mm for 5 V, 3.3 V and GND, 0.3 mm for signals. Clearance 0.25 mm. Smallest hole 0.4 mm (vias).
- Design-rule check in KiCad: **0 errors, 0 unconnected pads**. The schematic netlist matches the board pad for pad (59 connected pads).
- Header positions come from Adafruit's own Eagle board files for the Feather V2, DRV8871 and MPM3610. The microSD 4682 pin order is from the board photo, and its outline is measured from that photo (25.4 × 22.9 mm).

## Order status

Ordered from OSH Park on 2026-11-09 (order aY5EkST4, 3 boards, standard service, USPS Priority, $47.65 total; invoice in `01_Project_Management/Budget_and_Receipts`), using `2026-11-09_MSR_Carrier_PCBWay_Gerbers_v01.zip` (the name is from the first plan; the Gerbers work with any fab). OSH Park boards come purple with ENIG (gold) pads.

## When the boards arrive

1. Check the board measures 84 × 60 mm and all holes are drilled and plated.
2. Before soldering anything, set each breakout on its socket position and check the header pins line up with the holes:
   - Feather on J6/J7, USB-C toward the left edge
   - DRV8871 on U1, screw terminals toward the top edge
   - microSD on U6, card slot toward the top edge
   - MPM3610 on U2, pins GND, 5V, Vin, En
3. With a multimeter on continuity, check 12V, 5V and 3V3 at J5 are **not** shorted to GND.
4. Check it fits the car, and the height: C1 stands about 20–25 mm (it can be bent flat), D1 about 15 mm, and the breakouts sit about 11 mm up on their sockets.
5. Check your parts against the footprints:
   - C1 has a 5 mm lead spacing. A 10 or 12.5 mm diameter both fit.
   - C2 has a 3.5 mm lead spacing. If yours is 2.5 mm, bend the legs out.
   - The polyfuse holes are 1.0 mm on a 5.08 mm pitch.

## Parts to order besides the PCB

See `01_Project_Management/Budget_and_Receipts/2026-11-09_MSR_Carrier_Shopping_List.md`. Adafruit doesn't sell the power parts (big capacitors, Schottky diodes, polyfuse) or thermal epoxy, so those come from DigiKey.

## What changes in the build

- The Feather gets its **male** headers soldered on, pointing down. Don't fit the screw-terminal kit.
- The DRV8871, MPM3610 and microSD each get their supplied male header soldered on, pointing down.
- The Perma-Proto hub and wiring steps go away. What's left to wire:
  - track pickup → J1
  - motor → DRV8871 MOTOR terminals
  - encoder → J3
  - thermistor → J4
  - STEMMA QT chain and LiPo (unchanged)
- J5 gives 12V, 5V, 3V3 and GND test points for the multimeter.
- The encoder and thermistor wires solder straight into J3 and J4 (or fit male headers there and use female jumper ends if you want them to unplug).

## Pin map (same as the IO chart)

| Net | Feather pin | Goes to |
|---|---|---|
| IN1 | GPIO 27 | DRV8871 IN1 (PWM) |
| IN2 | GPIO 33 | DRV8871 IN2 (brake) |
| TRK | A2 / GPIO 34 | R1 47k / R2 10k divider, taken before D1, plus C4 100 nF |
| TEMP | A3 / GPIO 39 | R5 10k to 3V3, NTC to GND (J4) |
| ENC | GPIO 32 | R4 10k to 3V3, ITR20001 collector (J3 pin 3) |
| SD_CS / CLK / MOSI / MISO | A5 (GPIO 4) / SCK 5 / MO 19 / MI 21 | microSD CS / CLK / SI / SO |
| 5V | USB pin | MPM3610 5 V through D2 1N5817, C2 470 µF |
| 12V | – | after F1 and D1, C1 bulk cap, DRV8871 VM, MPM3610 Vin |

J3 encoder pinout: 1 = LED anode (through R3 470 Ω to 3V3), 2 = LED cathode (GND), 3 = collector (ENC), 4 = emitter (GND).
