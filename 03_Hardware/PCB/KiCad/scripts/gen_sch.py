"""Write carrier.kicad_sch: a real KiCad 7 schematic, label-connected, matching the board netlist."""
import uuid

U = lambda: str(uuid.uuid4())
ROOT = U()
F = '(effects (font (size 1.27 1.27)))'
FH = '(effects (font (size 1.27 1.27)) hide)'

LIB = []        # lib_symbols entries
ITEMS = []      # placed things
PINPOS = {}     # (ref, pin) -> (x, y, side)


def stroke(w=0.254):
    return f'(stroke (width {w}) (type default))'


# ------------------------------------------------------------------ symbol definitions
def module_sym(name, left, right=(), title=''):
    """Box with named pins. left/right: list of pin names (numbers assigned 1..n down the left, then right)."""
    n = max(len(left), len(right))
    h = (n + 1) * 2.54
    w = 15.24
    pins = ''
    for i, nm in enumerate(left):
        y = (n - 1) * 1.27 - i * 2.54
        pins += f'(pin passive line (at {-w/2 - 2.54:.2f} {y:.2f} 0) (length 2.54) (name "{nm}" {F}) (number "{i+1}" {F}))'
    for i, nm in enumerate(right):
        y = (n - 1) * 1.27 - i * 2.54
        pins += f'(pin passive line (at {w/2 + 2.54:.2f} {y:.2f} 180) (length 2.54) (name "{nm}" {F}) (number "{len(left)+i+1}" {F}))'
    body = f'(rectangle (start {-w/2} {h/2}) (end {w/2} {-h/2}) {stroke()} (fill (type background)))'
    LIB.append(f'''(symbol "MSR:{name}" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at 0 {h/2 + 1.27:.2f} 0) {F})
  (property "Value" "{name}" (at 0 {-h/2 - 1.27:.2f} 0) {F})
  (property "Footprint" "" (at 0 0 0) {FH})
  (property "Datasheet" "" (at 0 0 0) {FH})
  (symbol "{name}_0_1" {body})
  (symbol "{name}_1_1" {pins}))''')
    geo = {}
    for i, nm in enumerate(left):
        geo[str(i + 1)] = (-w / 2 - 2.54, (n - 1) * 1.27 - i * 2.54, 'L')
    for i, nm in enumerate(right):
        geo[str(len(left) + i + 1)] = (w / 2 + 2.54, (n - 1) * 1.27 - i * 2.54, 'R')
    return geo


def two_pin_sym(name, graphics, prefix):
    pins = (f'(pin passive line (at -5.08 0 0) (length 2.54) (name "~" {F}) (number "1" {F}))'
            f'(pin passive line (at 5.08 0 180) (length 2.54) (name "~" {F}) (number "2" {F}))')
    LIB.append(f'''(symbol "MSR:{name}" (pin_numbers hide) (pin_names (offset 0) hide) (in_bom yes) (on_board yes)
  (property "Reference" "{prefix}" (at 0 2.54 0) {F})
  (property "Value" "{name}" (at 0 -2.54 0) {F})
  (property "Footprint" "" (at 0 0 0) {FH})
  (property "Datasheet" "" (at 0 0 0) {FH})
  (symbol "{name}_0_1" {graphics})
  (symbol "{name}_1_1" {pins}))''')
    return {'1': (-5.08, 0, 'L'), '2': (5.08, 0, 'R')}


def pl(*pts, fill='none', w=0.254):
    return f'(polyline (pts {" ".join(f"(xy {x} {y})" for x, y in pts)}) {stroke(w)} (fill (type {fill})))'


G_R = f'(rectangle (start -2.54 0.889) (end 2.54 -0.889) {stroke()} (fill (type none)))'
# polarised cap: pin1 (+) on the left
G_CP = pl((-2.54, 0), (-0.762, 0)) + pl((-0.762, 2.032), (-0.762, -2.032)) + \
    f'(arc (start 0.762 2.032) (mid 0.3 0) (end 0.762 -2.032) {stroke()} (fill (type none)))' + pl((0.4, 0), (2.54, 0)) + \
    pl((-2.3, 1.6), (-1.5, 1.6), w=0.15) + pl((-1.9, 2.0), (-1.9, 1.2), w=0.15)
G_C = pl((-2.54, 0), (-0.635, 0)) + pl((-0.635, 2.032), (-0.635, -2.032), w=0.4) + pl((0.635, 2.032), (0.635, -2.032), w=0.4) + pl((0.635, 0), (2.54, 0))
# Schottky diode, pin1 = K on the left, pin2 = A on the right (KiCad convention); arrow points left
G_DS = pl((1.27, 1.27), (1.27, -1.27), (-1.27, 0), (1.27, 1.27), fill='none') + pl((2.54, 0), (-2.54, 0)) + \
    pl((-1.905, 0.635), (-1.905, 1.27), (-1.27, 1.27), (-1.27, -1.27), (-0.635, -1.27), (-0.635, -0.635))
G_F = f'(rectangle (start -2.54 1.016) (end 2.54 -1.016) {stroke()} (fill (type none)))' + pl((-3.3, -1.6), (-1.5, -1.6), (1.5, 1.6), (3.3, 1.6), w=0.15)

GEO = {
    'R': two_pin_sym('R', G_R, 'R'),
    'CP': two_pin_sym('CP', G_CP, 'C'),
    'C': two_pin_sym('C', G_C, 'C'),
    'D_Schottky': two_pin_sym('D_Schottky', G_DS, 'D'),
    'Polyfuse': two_pin_sym('Polyfuse', G_F, 'F'),
    'Feather_JP1': module_sym('Feather_JP1', ['RST', '3V', 'NC', 'GND', 'A0', 'A1', 'A2/I34', 'A3/I39', 'A4', 'A5/IO4', 'SCK', 'MO', 'MI', 'RX', 'TX', 'I37']),
    'Feather_JP3': module_sym('Feather_JP3', ['BAT', 'EN', 'USB', '13', '12', '27', '33', '15', '32', '14', 'SCL', 'SDA']),
    'DRV8871': module_sym('DRV8871', ['IN2', 'IN1', 'VM', 'GND']),
    'MPM3610': module_sym('MPM3610', ['GND', 'VOUT 5V', 'VIN', 'EN']),
    'MicroSD_4682': module_sym('MicroSD_4682', ['3V', 'GND', 'CLK', 'SO', 'SI', 'CS', 'D1', 'DAT2', 'DET']),
    'Term_2': module_sym('Term_2', ['+', '-']),
    'Hdr_ENC': module_sym('Hdr_ENC', ['LED A', 'LED K', 'COLL', 'EMIT']),
    'Hdr_NTC': module_sym('Hdr_NTC', ['NTC', 'NTC']),
    'Hdr_TEST': module_sym('Hdr_TEST', ['12V', '5V', '3V3', 'GND']),
}


def place(sym, ref, value, x, y, fp, nets, desc=''):
    geo = GEO[sym]
    pins = ''.join(f'(pin "{p}" (uuid {U()}))' for p in geo)
    two = sym in ('R', 'CP', 'C', 'D_Schottky', 'Polyfuse')
    ry = y - 3.81 if two else y - (max(len(geo), 2) / 2 + 1) * 2.54 + 0.3
    vy = y + 3.81 if two else y + (len(geo) / 2 + 1) * 2.54 + 0.6
    ITEMS.append(f'''(symbol (lib_id "MSR:{sym}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U()})
  (property "Reference" "{ref}" (at {x} {ry:.2f} 0) {F})
  (property "Value" "{value}" (at {x} {vy:.2f} 0) {F})
  (property "Footprint" "{fp}" (at {x} {y} 0) {FH})
  (property "Datasheet" "" (at {x} {y} 0) {FH})
  (property "Description" "{desc}" (at {x} {y} 0) {FH})
  {pins}
  (instances (project "carrier" (path "/{ROOT}" (reference "{ref}") (unit 1)))))''')
    for p, (px, py, side) in geo.items():
        n = nets.get(p)
        sx, sy = x + px, y - py
        if n is None:
            ITEMS.append(f'(no_connect (at {sx:.2f} {sy:.2f}) (uuid {U()}))')
            continue
        ex = sx - 2.54 if side == 'L' else sx + 2.54
        ITEMS.append(f'(wire (pts (xy {sx:.2f} {sy:.2f}) (xy {ex:.2f} {sy:.2f})) (stroke (width 0) (type default)) (uuid {U()}))')
        if side == 'L':
            ITEMS.append(f'(label "{n}" (at {ex:.2f} {sy:.2f} 180) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify right bottom)) (uuid {U()}))')
        else:
            ITEMS.append(f'(label "{n}" (at {ex:.2f} {sy:.2f} 0) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid {U()}))')


def note(s, x, y, size=1.27, bold=False):
    b = ' bold' if bold else ''
    s = s.replace('"', "'")
    ITEMS.append(f'(text "{s}" (at {x} {y} 0) (effects (font (size {size} {size}){b}) (justify left bottom)) (uuid {U()}))')


def box(x1, y1, x2, y2, title):
    ITEMS.append(f'(rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid {U()}))')
    note(title, x1 + 1.27, y1 + 3.81, 1.8, True)


SK = 'Connector_PinSocket_2.54mm:'
RF = 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal'

# ------------------------------------------------------------------ 1. track power input and 12 V bus
box(15.24, 20.32, 200.66, 78.74, '1. Track power in, 12 V bus and track sense')
place('Term_2', 'J1', 'Track in (3.5 mm)', 38.1, 45.72, 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-2-3.5-H_1x02_P3.50mm_Horizontal', {'1': 'TRK_IN', '2': 'GND'})
place('Polyfuse', 'F1', '2 A hold, 16 V+', 68.58, 35.56, 'MSR:Polyfuse_Radial_P5.08mm', {'1': 'TRK_IN', '2': 'F1_D1'})
place('D_Schottky', 'D1', '1N5822 3 A', 99.06, 35.56, 'Diode_THT:D_DO-201AD_P5.08mm_Vertical_KathodeUp', {'1': '12V', '2': 'F1_D1'})
place('CP', 'C1', '1000-2200uF 25V', 129.54, 35.56, 'Capacitor_THT:CP_Radial_D10.0mm_P5.00mm', {'1': '12V', '2': 'GND'})
place('R', 'R1', '47k', 68.58, 58.42, RF, {'1': 'F1_D1', '2': 'TRK'})
place('R', 'R2', '10k', 99.06, 58.42, RF, {'1': 'TRK', '2': 'GND'})
place('C', 'C4', '100nF', 129.54, 58.42, 'Capacitor_THT:C_Disc_D3.0mm_W1.6mm_P2.50mm', {'1': 'TRK', '2': 'GND'})
place('Hdr_TEST', 'J5', 'Test points', 172.72, 45.72, 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical', {'1': '12V', '2': '5V', '3': '3V3', '4': 'GND'})
note('D1 blocks reverse current, so C1 keeps the 12 V bus up through short dropouts.', 20.32, 68.58)
note('Track sense is taken before D1: TRK = 0.175 x track voltage (2.1 V at 12 V). C4 filters PWM noise.', 20.32, 72.39)
note('Star ground: all GND returns meet at C1 (-) through the ground plane.', 20.32, 76.2)

# ------------------------------------------------------------------ 2. 5 V buck and motor driver
box(15.24, 83.82, 200.66, 134.62, '2. 5 V supply and motor driver (plug-in breakouts)')
place('MPM3610', 'U2', 'Adafruit 4739 MPM3610 5V', 45.72, 109.22, SK + 'PinSocket_1x04_P2.54mm_Vertical', {'1': 'GND', '2': '5V_BUCK', '3': '12V', '4': None})
place('D_Schottky', 'D2', '1N5817 1 A', 83.82, 104.14, 'Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal', {'1': '5V', '2': '5V_BUCK'})
place('CP', 'C2', '470uF 10V', 83.82, 119.38, 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm', {'1': '5V', '2': 'GND'})
place('DRV8871', 'U1', 'Adafruit 3190 DRV8871', 152.4, 109.22, SK + 'PinSocket_1x04_P2.54mm_Vertical', {'1': 'IN2', '2': 'IN1', '3': '12V', '4': 'GND'})
note('MPM3610 EN is pulled up on the breakout (always on).', 20.32, 127.0)
note('Motor M1 goes to the DRV8871 MOTOR terminals (C3 0.1 uF across the motor).', 20.32, 130.81)
note('5V feeds the Feather USB pin through D2.', 110.49, 127.0)
note('Avoid track power and laptop USB at the same time.', 110.49, 130.81)

# ------------------------------------------------------------------ 3. Feather
box(205.74, 20.32, 403.86, 134.62, '3. Adafruit ESP32 Feather V2 (5400) on socket strips J6 and J7')
place('Feather_JP1', 'J6', 'Feather V2 socket, 16-pin row', 248.92, 76.2, SK + 'PinSocket_1x16_P2.54mm_Vertical',
      {'1': None, '2': '3V3', '3': None, '4': 'GND', '5': None, '6': None, '7': 'TRK', '8': 'TEMP', '9': None, '10': 'SD_CS',
       '11': 'SD_CLK', '12': 'SD_MOSI', '13': 'SD_MISO', '14': None, '15': None, '16': None})
place('Feather_JP3', 'J7', 'Feather V2 socket, 12-pin row', 335.28, 71.12, SK + 'PinSocket_1x12_P2.54mm_Vertical',
      {'1': None, '2': None, '3': '5V', '4': None, '5': None, '6': 'IN1', '7': 'IN2', '8': None, '9': 'ENC', '10': None, '11': None, '12': None})
note('IN1 = GPIO27 (PWM drive), IN2 = GPIO33 (brake). ENC = GPIO32 interrupt. TRK = A2/GPIO34, TEMP = A3/GPIO39.', 210.82, 119.38)
note('I2C sensors (VL53L4CD 0x29, ICM-20948 0x69, MAX17048 0x36) daisy-chain off the Feather STEMMA QT port.', 210.82, 123.19)
note('Set GPIO2 high in code to power the QT port. LiPo goes MAX17048 JST pass-through to the Feather JST.', 210.82, 127.0)

# ------------------------------------------------------------------ 4. microSD
box(15.24, 139.7, 200.66, 190.5, '4. Data logging: microSD (SPI)')
place('MicroSD_4682', 'U6', 'Adafruit 4682 microSD', 60.96, 165.1, SK + 'PinSocket_1x09_P2.54mm_Vertical',
      {'1': '3V3', '2': 'GND', '3': 'SD_CLK', '4': 'SD_MISO', '5': 'SD_MOSI', '6': 'SD_CS', '7': None, '8': None, '9': None})
note('SD_CS = A5/GPIO4. The 4682 is 3 V only and is powered from the Feather 3V pin.', 101.6, 165.1)

# ------------------------------------------------------------------ 5. sensors
box(205.74, 139.7, 403.86, 190.5, '5. Wheel encoder and motor temperature')
place('Hdr_ENC', 'J3', 'ITR20001 encoder', 238.76, 162.56, 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical', {'1': 'LED_A', '2': 'GND', '3': 'ENC', '4': 'GND'})
place('R', 'R3', '470', 287.02, 154.94, RF, {'1': '3V3', '2': 'LED_A'})
place('R', 'R4', '10k', 287.02, 165.1, RF, {'1': '3V3', '2': 'ENC'})
place('Hdr_NTC', 'J4', '10K NTC on motor', 335.28, 165.1, 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {'1': 'TEMP', '2': 'GND'})
place('R', 'R5', '10k', 375.92, 160.02, RF, {'1': '3V3', '2': 'TEMP'})
note('R3 sets the IR LED current to about 4 mA. R4 pulls the phototransistor output up.', 210.82, 180.34)
note('R5 and the NTC form a divider: TEMP falls as the motor heats up.', 210.82, 184.15)

# ------------------------------------------------------------------ mounting holes (board only)
note('Board: 84 x 60 mm, 2 layers, 1.6 mm FR4, 1 oz copper, GND pour both sides, four M2 holes (H1-H4).', 15.24, 200.66, 1.5)
note('Breakout boards plug into female sockets; outlines are printed on the silkscreen.', 15.24, 204.47, 1.5)

out = f'''(kicad_sch (version 20230121) (generator eeschema)
  (uuid {ROOT})
  (paper "A3")
  (title_block (title "MSR Car 1 carrier board") (date "2026-11-09") (rev "1.0") (company "MEC 434 Midnight Sun Rally, Team 1")
    (comment 1 "Power hub, motor driver, 5 V buck, microSD and Feather on one board"))
  (lib_symbols {chr(10).join(LIB)})
  {chr(10).join(ITEMS)}
  (sheet_instances (path "/" (page "1")))
)
'''
open('carrier.kicad_sch', 'w').write(out)
print('ok', len(ITEMS))
