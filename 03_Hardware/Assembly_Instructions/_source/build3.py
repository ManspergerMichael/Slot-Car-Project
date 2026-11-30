"""MSR assembly instructions v03: carrier PCB version."""
import sys
sys.path.insert(0, '.')
from pages import *
import art
import art3
import pcbart as pa

pn = [0]


def nextpn():
    pn[0] += 1
    return str(pn[0])


# ------------------------------------------------------------------ new parts and thumbnails
def _fit(inner, w, h, box_w=120, box_h=80, pad=6):
    s = min((box_w - 2 * pad) / w, (box_h - 2 * pad) / h)
    return g(inner, (box_w - w * s) / 2, (box_h - h * s) / 2, s)


def _sock():
    s = ''
    for i, n in enumerate((16, 12, 9, 4)):
        y = i * 14
        s += f'<rect x="0" y="{y}" width="{n*10}" height="10" rx="1" fill="#1d1d1f"/>' + ''.join(f'<rect x="{3+k*10}" y="{y+3}" width="4" height="4" fill="#000"/>' for k in range(n))
    return s


def _hdr():
    s = ''
    for i, n in enumerate((16, 12)):
        y = i * 18
        s += f'<rect x="0" y="{y+4}" width="{n*10}" height="8" rx="1" fill="#1d1d1f"/>' + ''.join(f'<rect x="{3.5+k*10}" y="{y}" width="3" height="16" fill="{C["gold"]}"/>' for k in range(n))
    return s


THUMBS['pcb'] = svg(_fit(pa.bare('top'), pa.BW, pa.BH), 120, 80)
THUMBS['carrier'] = svg(_fit(pa.carrier(pa.ALL), pa.BW, pa.BH), 120, 80)
THUMBS['carrier_full'] = svg(_fit(pa.carrier(pa.ALL) + pa.plugged(labels=False, shadow=False), pa.BW, pa.BH), 120, 80)
THUMBS['sock'] = svg(_fit(_sock(), 160, 52), 120, 80)
THUMBS['hdr'] = svg(_fit(_hdr(), 160, 34), 120, 80)
PARTS.update({
    'pcb': ('pcb', 'Carrier PCB v1.0', 'PCBWay · 84 × 60 mm'),
    'sock': ('sock', 'Female headers', 'Adafruit 2886 + 598'),
    'hdr': ('hdr', 'Male headers', 'supplied with each breakout'),
    'carrier': ('carrier', 'Carrier board', 'from section A'),
    'carrier_full': ('carrier_full', 'Carrier + breakouts', 'from step 12'),
    'C4': ('c104', '0.1 µF ceramic', 'C4 on the carrier'),
    'J1': ('tb35', '3.5 mm 2-pin terminal', 'Adafruit 724 · J1'),
    'R10k': ('r10k', '10 kΩ resistor', 'R2, R4, R5'),
})


# ------------------------------------------------------------------ cover
def cover():
    big = g(pa.carrier(pa.ALL) + pa.plugged(), 20, 10, 1.85)
    return f'''<section class="page" style="padding:0">
<div style="background:#14161a;color:#fff;height:3.3in;padding:0.55in 0.6in;position:relative">
<div style="font-size:13px;letter-spacing:3px;font-weight:800;color:#ffcf33">MEC 434 · MIDNIGHT SUN RALLY · TEAM 1 · CAR 1</div>
<div style="font-size:54px;font-weight:800;letter-spacing:-1.5px;margin-top:14px;line-height:1.02">AI Slot Car<br>Build Instructions</div>
<div style="font-size:16px;margin-top:14px;color:#c9d1dc">Step-by-step assembly of the car electronics on the carrier PCB, then into the BRM GT40 chassis</div>
<div style="position:absolute;right:0.6in;top:0.55in;text-align:right;font-size:12px;color:#9aa4b2;line-height:1.6">Version 3 · 9 Nov 2026 (carrier PCB v1.0)<br>21 steps · 4 sections<br>Sources: Appendices A, C, D, E · PCB files in 03_Hardware/PCB</div>
</div>
<div style="display:flex;padding:0.3in 0.6in;gap:0.4in">
<div style="flex:1">{svg(big, 620, 440, '0 0 660 470')}</div>
<div style="width:3.3in;font-size:13px;line-height:1.55">
<div style="font-weight:800;font-size:15px;margin-bottom:6px">What's inside</div>
<div><span class="sec" style="background:#2f6fd6">A</span> Build the carrier board · steps 1–5</div>
<div style="margin-top:6px"><span class="sec" style="background:#d6342c">B</span> Prepare the breakouts · steps 6–10</div>
<div style="margin-top:6px"><span class="sec" style="background:#1f9e5a">C</span> Assemble and test the tray · steps 11–15</div>
<div style="margin-top:6px"><span class="sec" style="background:#7b2fa6">D</span> Install in the car · steps 16–21</div>
<div style="margin-top:14px;color:#555">Appendix A1: carrier connections cheat sheet<br>Appendix A2: printable encoder discs (1:1)</div>
<div style="margin-top:14px;padding:10px 12px;background:#fff6d6;border:2px solid #f0d46b;border-radius:10px;font-size:12px">The carrier replaces the Perma-Proto hub and almost all of the loose wiring. Build and test it on the bench first (sections A–C) before anything goes on the car.</div>
</div></div>
{footer(nextpn())}</section>'''


def before():
    tools = ['Soldering iron (fine tip) + solder', 'Flush cutters and wire strippers (22/26 AWG)', 'Multimeter with diode test',
             'Heat gun or lighter for heat-shrink', 'Helping hands or a board vice', 'Masking tape (holds parts while you flip the board)',
             'Small flat screwdriver (2 mm) for terminals', 'Bench supply 12 V with current limit (or the track)', 'Isopropyl alcohol + cotton swabs',
             'Drill / step drill and file (roof hole)', 'USB-C data cable + laptop with Thonny or mpremote']
    tl = ''.join(f'<li>{t}</li>' for t in tools)
    colours = [('#d6342c', '12 V (track side)'), ('#e8a317', '5 V (buck output)'), ('#2f6fd6', '3V logic'), ('#3c3c3c', 'Ground'), ('#1f9e5a', 'Signal'), ('#2f6fd6', 'STEMMA QT cable (dashed)')]
    cl = ''.join(f'<div style="margin:3px 0"><span class="sw" style="background:{c}"></span>{t}</div>' for c, t in colours)
    return f'''<section class="page">
<div class="hdr"><div class="num" style="font-size:40px">Before</div><div class="tt"><h2>you start</h2></div></div>
<div style="display:flex;gap:22px;margin-top:8px">
<div style="flex:1">
<h3 style="margin:4px 0 6px;font-size:15px">Tools</h3><ul style="margin:0;padding-left:18px;font-size:12.5px;line-height:1.55">{tl}</ul>
<h3 style="margin:14px 0 6px;font-size:15px">Colours used in the pictures</h3><div style="font-size:12.5px">{cl}</div>
</div>
<div style="flex:1.15">
<h3 style="margin:4px 0 6px;font-size:15px">Safety</h3>
<div class="box warn" style="margin-bottom:10px"><b>LiPo:</b> never short, puncture or bend it. Don't solder near it. Charge it only through the Feather. A swollen pack goes in the bin, not the car.<br><b>Static:</b> touch a grounded metal object before handling boards.<br><b>Solder fumes:</b> work with a fan or open window. Wear eye protection when trimming leads.</div>
<h3 style="margin:10px 0 6px;font-size:15px">Before you power anything</h3>
<div class="box chk" style="margin-bottom:10px">Every power test is done with the car off the track, using a <b>current-limited</b> 12 V supply (0.5 A). Never plug in USB-C while 12 V is connected and the car is on the track.</div>
<h3 style="margin:10px 0 6px;font-size:15px">Soldering the carrier</h3>
<div class="box tip">Fit parts from <b>lowest to tallest</b>: resistors, then sockets, then the big capacitors. Each part goes in from the side with the white outline and is soldered underneath. Hold it with masking tape, solder one leg, check it sits flat, then solder the rest and trim the leads.</div>
</div></div>
{footer(nextpn())}</section>'''


def inventory():
    rows1 = [('pcb', '1', 'from PCBWay; 5 come in the order'), ('feather', '1 (car)', 'You have 3: car, laptop receiver, spare'), ('drv', '1', '2 bought; 1 spare'), ('buck', '1', '2 bought; 1 spare'),
             ('sd', '1', ''), ('sdcard', '1', ''), ('tof', '1', ''), ('imu', '1', ''), ('gauge', '1', ''), ('qt', '3', '4 bought'),
             ('lipo', '1', '2 bought; keep 1 charged as a spare'), ('itr', '1', '5-pack'), ('ntc', '1', ''), ('sock', '1 set', '16 + 12 (2886); 9, 4, 4 cut from 598'), ('hdr', '', 'supplied with Feather and breakouts')]
    rows2 = [('J1', '1', 'track input'), ('F1', '1', ''), ('D1', '1', ''), ('C1', '1', '1000 or 2200 µF, 10 or 12.5 mm wide'), ('D2', '1', ''), ('C2', '1', ''), ('R1', '1', 'yellow violet orange'),
             ('R10k', '3', 'brown black orange'), ('R3', '1', 'yellow violet brown'), ('C4', '1', 'on the carrier (new)'), ('C3', '1', 'across the motor'), ('w22', '≈0.5 m', 'braids, motor'), ('w26', '≈1 m', 'encoder and thermistor'), ('shrink', '', '')]
    rows3 = [('standoff', '4–8', 'M2 nylon'), ('jumper', '1', 'puts the fuel gauge in line'), ('epoxy', '', ''), ('heatsink', '1', ''), ('foam', '', ''), ('disc', '1', 'print page A2')]

    def tbl(rows):
        out = '<table><tr><th style="width:80px"></th><th>Part</th><th style="width:60px">Use</th><th>Notes</th></tr>'
        for pid, q, note in rows:
            t, n, sub = PARTS[pid]
            if t not in THUMBS:
                THUMBS[t] = thumb(t)
            out += f'<tr><td style="padding:1px 4px">{THUMBS[t].replace("<svg ", "<svg style=\'width:70px;height:46px\' ")}</td><td><b>{n}</b><br><span style="color:#6b6f76;font-size:10.5px">{sub}</span></td><td><b>{q}</b></td><td style="color:#555">{note}</td></tr>'
        return out + '</table>'
    p1 = f'''<section class="page">
<div class="hdr"><div class="num" style="font-size:40px">Parts</div><div class="tt"><h2>check you have everything (1 of 2)</h2></div></div>
<div style="display:flex;gap:18px;margin-top:4px"><div style="flex:1;zoom:0.93">{tbl(rows1[:8])}</div><div style="flex:1;zoom:0.93">{tbl(rows1[8:])}</div></div>
<div style="font-size:11.5px;color:#555;margin-top:6px">Designators (U1, R3, J1 …) are printed on the carrier and match the schematic (03_Hardware/PCB). Spare boards stay in the race-day kit.</div>
{footer(nextpn())}</section>'''
    p2 = f'''<section class="page">
<div class="hdr"><div class="num" style="font-size:40px">Parts</div><div class="tt"><h2>carrier parts, supplies and extras (2 of 2)</h2></div></div>
<div style="display:flex;gap:18px;margin-top:4px"><div style="flex:1;zoom:0.93">{tbl(rows2[:7])}</div><div style="flex:1;zoom:0.93">{tbl(rows2[7:])}</div></div>
<div style="display:flex;gap:18px;margin-top:8px"><div style="flex:1;zoom:0.8">{tbl(rows3)}</div>
<div class="box warn" style="flex:1;align-self:flex-start"><h4>To order</h4>The <b>carrier PCB</b> (PCBWay), the <b>female headers</b> (Adafruit 2886 and 598) and the <b>JST-PH 2-pin jumper</b> (Adafruit 4714). No jumper yet? Plug the LiPo straight into the Feather: everything works, and the code falls back to the battery voltage on GPIO 35. The Perma-Proto board and the screw-terminal kit are no longer needed.</div></div>
{footer(nextpn())}</section>'''
    return p1 + p2


SMALL = ['R1', 'R2', 'R3', 'R4', 'R5', 'C4', 'D2']

STEPS = [
    # ---------------------------------------------------------------- A carrier
    (1, 'A', 'Carrier: resistors, C4 and D2', [('pcb', '1×'), ('R1', '1×'), ('R10k', '3×'), ('R3', '1×'), ('C4', '1×'), ('D2', '1×')], art3.a1_small,
     ['Bend the resistor legs and push each one in flat. Match the colour bands to the labels: <b>R1 47k</b>, <b>R2 R4 R5 10k</b>, <b>R3 470</b>.',
      '<b>C4</b> (marked 104) goes either way round.',
      '<b>D2 1N5817</b>: the stripe goes to the <b>K</b> end (square pad).',
      'Flip the board, solder, trim the legs.'],
     'R1, R2, R4 and R5 sit under the Feather, so they must lie flat. Anything taller than about 5 mm will hit it.', 'Resistors don\'t need a direction, but a matching layout (all bands the same way) makes checking easier.'),
    (2, 'A', 'Carrier: the sockets', [('sock', '1 set'), ('hdr', '1× 4-pin')], art3.a2_sockets,
     ['Fit the female sockets: <b>16-pin</b> and <b>12-pin</b> for the Feather (J6, J7), <b>9-pin</b> for the microSD (U6), <b>4-pin</b> for the motor driver (U1) and the buck (U2).',
      'Solder one end pin, check the socket is flat and square, then solder the rest.',
      'Fit the 4-pin male header at <b>J5</b> (test points). Leave J3 and J4 empty for now.'],
     'Plug the matching breakout into the socket while you solder it, and the socket will come out perfectly lined up. Do it quickly so the plastic doesn\'t soften.', None),
    (3, 'A', 'Carrier: the power parts', [('J1', '1×'), ('F1', '1×'), ('D1', '1×'), ('C1', '1×'), ('C2', '1×')], art3.a3_power,
     ['<b>J1</b> terminal block with its wire openings facing the board edge.',
      '<b>F1</b> polyfuse (either way round).',
      '<b>D1 1N5822</b> stands up: body on the round pad, <b>band up</b>, the top leg bent down into the square K pad.',
      '<b>C1</b> and <b>C2</b>: the long (+) leg goes in the square pad, the stripe (−) faces right.'],
     'If C1 is too tall for the body, leave its legs long and lay it on its side before soldering.', None,
     'C1, C2, D1 and D2 are polarised. A reversed capacitor can burst. Check every stripe twice before you solder.'),
    (4, 'A', 'Carrier: check every connection', [('carrier', '1×')], art3.a4_check,
     ['Nothing plugged in. Multimeter on continuity (beep).',
      'J1 −, J5 GND and C1 − all beep to each other.',
      'J5 12V and J5 3V don\'t beep to GND.',
      'Resistance: R2 reads about 10 kΩ across its legs. J5 12V to J5 GND reads high (C1 charges, so it creeps up).'],
     None, 'Look along the underside with a light behind the board: no solder bridges between neighbouring pins.'),
    (5, 'A', 'Bench check 1: the carrier on its own', [('carrier', '1×')], art3.a5_bench1,
     ['Bench supply 12 V with a <b>0.5 A limit</b>. + to J1 +, − to J1 −.',
      'Black probe on J5 GND. J5 12V reads about <b>11.5 V</b>. 5V and 3V read 0 (nothing plugged in yet).',
      'Swap the supply leads. J5 12V must read about 0 V because D1 blocks reverse power.'],
     None, 'If the supply hits its current limit, power off and look for a bridge or a reversed C1.', None),
    # ---------------------------------------------------------------- B breakouts
    (6, 'B', 'Feather: solder the headers', [('feather', '1×'), ('hdr', '16 + 12')], art3.b1_feather,
     ['Use the male header strips that came with the Feather: one <b>16-pin</b> and one <b>12-pin</b>.',
      'Push them into the carrier\'s J6 and J7 sockets, long pins down.',
      'Drop the Feather onto the short pins, top side up. Solder every pin from above.',
      'Lift the Feather out. Leave the button (SW38) and LED 13 clear: they are the start button and status LED.'],
     'The sockets hold the pins perfectly straight, so the Feather will plug in and out easily later.', 'Every pin has a shiny cone of solder and no bridges. The screw-terminal kit is no longer used.'),
    (7, 'B', 'Motor driver: terminals and header', [('drv', '1×'), ('hdr', '4-pin')], art3.b2_drv,
     ['Solder the two included terminal blocks onto <b>MOTOR</b> and <b>POWER</b> on top, openings facing out.',
      'Push the supplied 4-pin header into the carrier\'s U1 socket, drop the driver on, and solder it from above.'],
     'POWER + and − stay empty: the board gets 12 V through its VM and GND header pins from the carrier.', None,
     'Don\'t touch the Rlim resistor. As shipped it limits the motor to about 2 A, which protects the motor and the driver.'),
    (8, 'B', 'Buck and microSD: headers', [('buck', '1×'), ('sd', '1×'), ('sdcard', '1×'), ('hdr', '4 + 9')], art3.b3_buck_sd,
     ['Same trick: header into the carrier socket (U2 for the buck, U6 for the microSD), board on top, solder from above.',
      'Leave the buck\'s <b>En</b> pin alone: it is pulled on by the board.',
      'Format the microSD card as FAT32 on the laptop, then push it in until it clicks.'],
     None, 'Both boards sit flat on their headers with no gap.'),
    (9, 'B', 'Wire the wheel-encoder sensor', [('itr', '1×'), ('w26', '4×'), ('shrink', '')], art3.b4_encoder,
     ['Find the legs: diode test, red on <b>A</b> and black on <b>K</b> reads about 1.1 V. The phototransistor legs read open both ways.',
      'Solder one 26 AWG wire to each leg, about 15 cm long. Heat-shrink every joint.',
      'Flag the ends <b>1 A</b>, <b>2 K</b>, <b>3 C</b>, <b>4 E</b>. They go into J3 pins 1–4 in step 19.'],
     'Bend the legs at 90° so the lenses can face sideways at the wheel.', 'No bare metal showing anywhere on the sensor.'),
    (10, 'B', 'Wire the motor thermistor', [('ntc', '1×'), ('w26', '2×'), ('shrink', '')], art3.b5_ntc,
     ['Slip heat-shrink over each wire first.', 'Solder one 26 AWG wire to each thermistor leg, about 15 cm long.',
      'Shrink the tubing over each joint, then twist the pair loosely all the way along.'],
     'Twisting the pair and keeping it away from the motor wires cuts electrical noise on the temperature reading.', 'Multimeter, 20 kΩ range: about 10 kΩ at room temperature. It drops when you warm the bead between your fingers.'),
    # ---------------------------------------------------------------- C tray
    (11, 'C', 'Plan the tray layout', [('tray', '1×'), ('standoff', '4×')], art3.c1_layout,
     ['Cut the tray to fit between the four body posts, clear of the floating Y plate.',
      'Lay out the carrier (with the boards plugged in), the three QT sensors and the LiPo. Check the 50 mm QT cables reach.',
      'Put the body on over the dry-fit and check nothing hits the roof or the wheel arches.',
      'Mark and drill the mounting holes. The carrier has four M2 holes.'],
     'Take a photo of the dry-fit for the TDP (03_Hardware/Photos).', 'Car with tray rolls freely. Y plate can still rock.'),
    (12, 'C', 'Plug in the breakouts', [('carrier', '1×'), ('feather', '1×'), ('drv', '1×'), ('buck', '1×'), ('sd', '1×')], art3.c2_plug,
     ['Check each board faces the right way: the outlines on the carrier show where it goes.',
      'Feather: USB-C over the left edge. Motor driver: terminals toward the top edge.',
      'microSD: card slot toward the top edge. Buck: GND pin on the left.',
      'Line up every pin, then press straight down until the board is fully seated.'],
     None, 'Nothing overhangs another board, and no pin sits outside its socket.'),
    (13, 'C', 'Bench check 2: 5 V and the Feather', [('carrier_full', '1×')], art3.c3_bench2,
     ['Unplug everything except the <b>buck</b>. Bench supply on J1 (12 V, 0.5 A limit).',
      'J5 5V reads about <b>4.7 V</b> (5 V minus the D2 drop).',
      'Power off, plug in the Feather, power on: it boots and J5 3V reads about <b>3.3 V</b>.',
      'Power off and plug the microSD and motor driver back in.'],
     None, None, 'If 5V is missing, check the buck faces the right way (GND pin on the left) before anything else.'),
    (14, 'C', 'Mount the tray, sensors and battery', [('carrier_full', '1×'), ('imu', '1×'), ('tof', '1×'), ('gauge', '1×'), ('qt', '3×'), ('lipo', '1×'), ('jumper', '1×')], art3.c4_mount,
     ['Screw the carrier down on M2 nylon standoffs.',
      'Screw the <b>IMU</b> down hard and flat, X arrow to the front. No foam under it. Fit the <b>ToF</b> facing straight up.',
      'QT cables: Feather <b>QT</b> → ToF → IMU → fuel gauge (badges 1–3).',
      '<b>LiPo</b> → fuel-gauge JST (4). Jumper: gauge\'s other JST → Feather <b>JST</b> (5). Stick the LiPo under the tray with foam tape.'],
     'The code must set <b>GPIO 2 high</b> at start-up to power the Feather\'s QT port.', 'JST plugs fully seated; LiPo red wire matches the + mark on each socket.'),
    (15, 'C', 'Bench check 3: power up the tray', [('carrier_full', '')], art3.c5_bench3,
     ['Car off the track, 12 V disconnected. Plug USB-C into the Feather.',
      'In Thonny/REPL: power the QT port and run an I2C scan. Expect <b>0x29, 0x36, 0x69</b>.',
      'Run the SD test (mount + write a file).',
      'Unplug USB. Bench supply on J1 (12 V, 0.5 A limit): the Feather boots.'],
     None, 'This is the "bench" part of the Testing Day checklist (Appendix K).',
     'Missing an I2C address? Reseat that QT cable first. 0x36 missing usually means the LiPo isn\'t plugged in.'),
    # ---------------------------------------------------------------- D car
    (16, 'D', 'Prepare the body', [], art.a_body,
     ['Remove the body and the interior.', 'Dry-fit the tray and mark the ToF position on the roof.', 'Drill a 10 mm hole there. Deburr the edge.'],
     'The VL53L4CD can\'t see through paint or clear plastic. An open hole is the most reliable.', 'Body fits back on over the tray without pressing on any board.'),
    (17, 'D', 'Prepare the motor', [('motor', ''), ('C3', '1×'), ('heatsink', '1×'), ('epoxy', ''), ('ntc', 'from step 10')], art.a_motor,
     ['Solder <b>C3 (0.1 µF)</b> straight across the two motor tabs. Keep its leads short.',
      'Clean the can with isopropyl alcohol. Stick the heat sink on the top flat face.',
      'Glue the thermistor bead to the <b>opposite</b> flat face with thermal epoxy. Tape it while it cures.'],
     'Confirm with the instructor that a stick-on heat sink is allowed under the "stock motor" rule.', None,
     'Let the epoxy cure fully (check the tube; overnight is safest) before running the motor.'),
    (18, 'D', 'Re-route the guide braid wires', [('w22', '2×'), ('shrink', '')], art3.d_braids,
     ['Unsolder the two braid wires from the motor tabs.',
      'Find + : car on the powered track, multimeter on the two braid wires. A positive reading means the red probe is on +.',
      'Extend both braid wires with 22 AWG to carrier <b>J1</b> (+ and −). Heat-shrink the joins.',
      'Leave a loop of slack so the guide can swing freely. Add strain relief (a dab of glue) where the wires leave the guide.'],
     'If you get it backwards, D1 simply blocks power. Nothing is damaged, the car just won\'t start.', 'Guide swings fully left and right without pulling a wire.'),
    (19, 'D', 'Fit the wheel encoder', [('disc', '1×'), ('itr', 'from step 9')], art.a_encoder_mount,
     ['Print the disc template (page A2) at 100 %. Cut out the size that fits the inside face of the rear wheel.',
      'Glue it to the inside face of the rear wheel, centred on the axle.',
      'Mount the ITR20001 on a small bracket so it faces the disc with a <b>1 to 3 mm gap</b>.',
      'Solder its four wires into <b>J3</b>: 1 A, 2 K, 3 C, 4 E (labels LED K C E on the board).'],
     'Want to unplug it? Fit a 4-pin male header at J3 and put female jumper ends on the wires instead.', 'Turning the wheel slowly by hand gives 8 counts per turn.'),
    (20, 'D', 'Install the tray and connect the motor', [('tray', 'from step 15'), ('motor', '')], art3.d_install,
     ['Fix the tray on its standoffs. Check the Y plate still moves.',
      'Motor leads → motor driver <b>MOTOR</b> terminals. Keep them short.',
      'Thermistor pair → <b>J4</b> (either way round). Route it away from the motor leads.',
      'Tie all wires down so nothing reaches a wheel.'],
     'The ground plane on the carrier is the star ground: there are no ground wires left to get wrong.', None),
    (21, 'D', 'Final checks and first run', [], art3.d_final,
     ['Work through the list on the left with the body off, then fit the body.',
      'Load the latest code (Git tag noted), USB unplugged, car on the track.',
      'Run the M2 test: fixed slow throttle, then a 0.5 s power cut. The Feather must not reset.'],
     'Add "check every board is still fully seated" to every pit stop.', None),
]

WIDE = {1, 2, 3, 4, 5, 12, 13, 14, 15}


def appendix_cheat():
    rows = [
        ('J1 + / −', 'Track pickup braids (22 AWG)', 'w12'),
        ('U1 socket', 'DRV8871: IN2 (GPIO 33), IN1 (GPIO 27), VM (12 V), GND', 'sig'),
        ('DRV MOTOR', 'Motor tabs (C3 across them)', 'w12'),
        ('U2 socket', 'MPM3610: GND, 5V → D2 → Feather USB, Vin (12 V), En (unused)', 'w5'),
        ('U6 socket', 'microSD: 3V, GND, CLK (SCK 5), SO (MI 21), SI (MO 19), CS (A5 / GPIO 4)', 'sig'),
        ('J6 / J7 sockets', 'Feather V2: A2 = track sense, A3 = temperature, 32 = encoder', 'sig'),
        ('J3 1-4', 'ITR20001: LED A (through R3 470 Ω), LED K, C (GPIO 32 + R4), E', 'sig'),
        ('J4', 'Thermistor (R5 10k to 3V, A3 / GPIO 39)', 'sig'),
        ('J5', 'Test points: 12V, 5V, 3V, GND', 'gnd'),
        ('Feather QT', 'VL53L4CD → ICM-20948 → MAX17048. GPIO 2 high powers it', 'qt'),
        ('Feather JST', 'MAX17048 output (or LiPo directly)', 'w12'),
    ]
    tr = ''.join(f'<tr><td><b>{a}</b></td><td><span class="sw" style="background:{C[c]}"></span>{d}</td></tr>' for a, d, c in rows)
    return f'''<section class="page">
<div class="hdr"><div class="num" style="font-size:44px">A1</div><div class="tt"><span class="sec" style="background:#3c3c3c">Appendix</span><h2>Carrier connections cheat sheet</h2></div></div>
<div style="display:flex;gap:18px;margin-top:6px">
<div style="flex:1.45"><table><tr><th>On the carrier</th><th>Goes to</th></tr>{tr}</table></div>
<div style="flex:1">{svg(g(pa.carrier(pa.ALL), 0, 0, 1.0), 330, 236, f'0 0 {pa.BW:.0f} {pa.BH:.0f}')}
<div class="box chk" style="margin-top:12px"><h4>Expected readings (J5)</h4>12V ≈ 11.5 V · 5V ≈ 4.7 V · 3V ≈ 3.3 V · track sense on A2 ≈ 2.0 V at 12 V · thermistor node ≈ 1.65 V at 25 °C · I2C: 0x29, 0x36, 0x69</div>
<div class="box tip" style="margin-top:12px"><h4>Source</h4>Pins match Appendix A (IO chart) and <code>pins.py</code>. Full schematic: 03_Hardware/PCB.</div>
</div></div>
{footer(nextpn())}</section>'''


def appendix_discs():
    sizes = [14, 16, 18, 20, 22, 24, 26]
    cells = ''
    for d in sizes:
        r = d / 2
        disc = encoder_disc(0, 0, r, 8, 1.5)
        cells += f'<div style="text-align:center;margin:10px 14px"><svg xmlns="http://www.w3.org/2000/svg" width="{d}mm" height="{d}mm" viewBox="0 0 {d} {d}">{disc}</svg><div style="font-size:11px;font-weight:700;margin-top:4px">Ø {d} mm</div></div>'
    ruler = '<svg xmlns="http://www.w3.org/2000/svg" width="50mm" height="6mm" viewBox="0 0 50 6"><rect x="0" y="0" width="50" height="2" fill="#111"/>' + ''.join(f'<rect x="{i*10}" y="0" width="0.4" height="6" fill="#111"/>' for i in range(6)) + '</svg>'
    return f'''<section class="page">
<div class="hdr"><div class="num" style="font-size:44px">A2</div><div class="tt"><span class="sec" style="background:#3c3c3c">Appendix</span><h2>Encoder discs, print at 100 % (actual size)</h2></div></div>
<div style="display:flex;flex-wrap:wrap;align-items:flex-end;margin-top:20px">{cells}</div>
<div style="margin-top:20px;font-size:12.5px;line-height:1.55">Check the scale: this bar must measure exactly <b>50 mm</b>. {ruler}<br>
Pick the largest disc that fits inside the rear wheel without touching the tyre. Print on matte paper or a sticker sheet (gloss reflects the IR light), cut it out, punch the centre for the axle and glue it flat to the inside face of the wheel.<br>
8 stripes = 8 pulses per wheel turn. Distance per pulse = π × tyre diameter ÷ 8 (28 mm tyre → 11 mm).</div>
{footer(nextpn())}</section>'''


SECTIONS.update({
    'A': ('A · Build the carrier board', '#2f6fd6'),
    'B': ('B · Prepare the breakouts', '#d6342c'),
    'C': ('C · Assemble and test the tray', '#1f9e5a'),
    'D': ('D · Install in the car', '#7b2fa6'),
})

CSS += '''
.hdr .chips { flex-wrap: wrap; justify-content: flex-end; max-width: 5.3in; gap: 4px; }
.hdr .chip { font-size: 9.5px; padding: 1px 6px 1px 1px; }
.hdr .chip svg { width: 36px; height: 24px; }
.hdr .chip b { font-size: 12px; }
'''
html = [cover(), before(), inventory()]
for st in STEPS:
    n, sec, title, parts, f, steps, tip, check = st[:8]
    warn = st[8] if len(st) > 8 else None
    html.append(step_page(n, sec, title, parts, f, steps, tip, check, warn, pn=nextpn(), wide=n in WIDE))
html.append(appendix_cheat())
html.append(appendix_discs())

doc = f'<!doctype html><html><head><meta charset="utf-8"><title>MSR Car 1 Build Instructions v3</title><style>{CSS}</style></head><body>{"".join(html)}</body></html>'
open('out/MSR_Assembly_Instructions_v03.html', 'w').write(doc)
print('pages', len(html) + 1)
