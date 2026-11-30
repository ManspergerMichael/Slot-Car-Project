# Midnight Sun Rally: carrier board shopping list (9 Nov 2026)

What you still need to build the carrier board and finish the car. Everything from the 2 Nov Adafruit order (invoice 3775889) is counted as **already have**. Quantities cover two boards (the car plus a spare), because the small parts cost little and OSH Park sends 3 boards.

Adafruit prices and stock were checked on 9 Nov. Adafruit doesn't sell large electrolytic capacitors, Schottky diodes, polyfuses, thermal epoxy or M2 standoffs, so those come from DigiKey (Minnesota, ships from the US) or Amazon.

## 1. Adafruit cart (about $51)

| PID | Part | Used for | Qty | Each | Line | Stock |
|---|---|---|---|---|---|---|
| [2886](https://www.adafruit.com/product/2886) | Feather female header kit (16 + 12 pin) | J6, J7: Feather plugs in | 2 | $0.95 | $1.90 | In stock |
| [598](https://www.adafruit.com/product/598) | 36-pin female header, pack of 5 | U1, U2 (4 pins), U6 (9 pins), cut to length | 1 | $2.95 | $2.95 | In stock |
| [753](https://www.adafruit.com/product/753) | 0.1 µF ceramic capacitors, 10 pack | C4 on the board, C3 across the motor | 1 | $1.95 | $1.95 | In stock (24) |
| [2786](https://www.adafruit.com/product/2786) | 47 k resistors, 25 pack | R1 track-sense divider | 1 | $0.75 | $0.75 | In stock |
| [4714](https://www.adafruit.com/product/4714) | JST-PH 2-pin jumper, 100 mm | Fuel gauge to Feather battery socket | 2 | $0.95 | $1.90 | In stock |
| [3111](https://www.adafruit.com/product/3111) | 22 AWG stranded hook-up wire, 6 colours × 25 ft | Track pickup to J1, motor leads, braids | 1 | $19.95 | $19.95 | In stock |
| [2513](https://www.adafruit.com/product/2513) | 26 AWG silicone wire, red, 25 ft | Encoder LED+ (J3 pin 1) | 1 | $4.95 | $4.95 | In stock |
| [2517](https://www.adafruit.com/product/2517) | 26 AWG silicone wire, black, 25 ft | Encoder and thermistor grounds | 1 | $4.95 | $4.95 | In stock |
| [1878](https://www.adafruit.com/product/1878) | 26 AWG silicone wire, blue, 2 m | Encoder signal (J3 pin 3) | 1 | $0.95 | $0.95 | In stock |
| [1880](https://www.adafruit.com/product/1880) | 26 AWG silicone wire, green, 2 m | Thermistor signal (J4) | 1 | $0.95 | $0.95 | In stock |
| [4559](https://www.adafruit.com/product/4559) | Pre-cut heat shrink kit, 280 pcs | All wire joints | 1 | $9.95 | $9.95 | In stock |
| | | | | | **$51.15** | |

The red 22 AWG spool, the 26 AWG black 2 m length, the 470 Ω resistors, the heat-shrink packs 344/1649 and the 8 GB and 16 GB microSD cards were all out of stock, so the list uses the in-stock alternatives above.

## 2. DigiKey cart (about $30, estimated)

DigiKey's live prices don't load for me, so these are typical prices. Check each line says "In stock" before you pay. Each link goes straight to the DigiKey product page.

| Part number | Part | Used for | Qty | Est. |
|---|---|---|---|---|
| [EEU-FR1E102](https://www.digikey.com/en/products/detail/panasonic-industry/EEU-FR1E102/2433558) | Panasonic 1000 µF 25 V, 10 × 20 mm, 5 mm pitch | C1, 12 V bulk cap | 2 | $2 |
| [EEU-FR1A471](https://www.digikey.com/en/products/detail/panasonic-industry/EEU-FR1A471/9921021) | Panasonic 470 µF 10 V, 8 mm, 3.5 mm pitch | C2, 5 V cap | 2 | $1 |
| [1N5822-E3/54](https://www.digikey.com/en/products/detail/vishay-general-semiconductor-diodes-division/1N5822-E3-54/1023526) | Schottky 3 A 40 V | D1, reverse protection | 2 | $1 |
| [1N5817-E3/54](https://www.digikey.com/en/products/detail/vishay-general-semiconductor-diodes-division/1N5817-E3-54/1023529) | Schottky 1 A 20 V | D2, buck to Feather USB pin | 2 | $1 |
| [MF-R250](https://www.digikey.com/en/products/detail/bourns-inc/MF-R250/1232772) | Bourns polyfuse, 2.5 A hold, 30 V, 5.1 mm leads | F1 | 2 | $1 |
| [CF14JT470R](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/CF14JT470R/1741440) | 470 Ω 1/4 W resistor | R3, encoder LED | 10 | $1 |
| [8329TCS-6ML](https://www.digikey.com/en/products/detail/mg-chemicals/8329TCS-6ML/6035512) | MG Chemicals 2-part thermal epoxy, 6 ml syringe | Thermistor glued to the motor can | 1 | $10–15 |
| microSD card | 16 to 32 GB, Class 10 / A1, SanDisk or Kingston | Race logs (a 24 h log needs more than 1 GB) | 1 | $8–10 |

Any store's microSD card works (Walmart, Target, Best Buy) if that's quicker.

## 3. Amazon or a hardware store (about $20)

| Part | Used for | What to search |
|---|---|---|
| M2 nylon standoff and screw kit | H1–H4, board to chassis (holes are 2.2 mm, so **M2.5 won't fit**) | "M2 nylon standoff kit" |
| Clip-on aluminium motor heat sink | Motor cooling over 24 h | Measure the motor can, then "RC motor heat sink [diameter] mm" |

## Already have (2 Nov Adafruit order)

ESP32 Feather V2 ×3, DRV8871 ×2, MPM3610 ×2, microSD breakout, ICM-20948 IMU, VL53L4CD ToF, MAX17048 fuel gauge, LiPo 400 mAh ×2, STEMMA QT cables ×4, ITR20001 IR sensors, 10 k NTC thermistor, 10 k resistors (R2, R4, R5), 3.5 mm terminal blocks (J1), and spare male headers from the Feathers (J5).

The Feather terminal-block kits (3173) and 2.54 mm terminal blocks (2138) aren't used on the carrier board. Keep them as spares for bench testing.

## Total still to buy

About **$100** before shipping and tax: Adafruit $51, DigiKey about $30, Amazon about $20.
