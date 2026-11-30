"""Build the MSR Car 1 carrier board (placement + nets + outline). Routing is done by freerouting afterwards."""
import sys, os, math
import pcbnew
from pcbnew import FromMM, VECTOR2I

OUT = sys.argv[1] if len(sys.argv) > 1 else 'carrier_placed.kicad_pcb'
FP = '/usr/share/kicad/footprints/'
LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'MSR.pretty')

W, H = 84.0, 60.0

board = pcbnew.NewBoard(OUT)
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.m_TrackMinWidth = FromMM(0.2)
ds.m_MinClearance = FromMM(0.2)
ds.m_ViasMinSize = FromMM(0.6)
ds.m_MinThroughDrill = FromMM(0.3)
ds.m_CopperEdgeClearance = FromMM(0.4)
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetClearance(FromMM(0.25))
nc.SetTrackWidth(FromMM(0.3))
nc.SetViaDiameter(FromMM(0.8))
nc.SetViaDrill(FromMM(0.4))

NETS = {}


def net(name):
    if name is None:
        return None
    if name not in NETS:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        NETS[name] = n
    return NETS[name]


def P(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


def place(lib, name, ref, value, at, rot=0, pads=None, pad1=True, silk_ref=True):
    """Put footprint so that pad '1' sits at `at` (or the footprint origin when pad1=False)."""
    path = LOCAL if lib == 'MSR' else FP + lib + '.pretty'
    fp = pcbnew.FootprintLoad(path, name)
    assert fp is not None, (lib, name)
    fp.SetReference(ref)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetValue(value)
    board.Add(fp)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(P(0, 0))
    if pad1:
        p1 = [p for p in fp.Pads() if p.GetNumber() == '1'][0].GetPosition()
        fp.SetPosition(VECTOR2I(FromMM(at[0]) - p1.x, FromMM(at[1]) - p1.y))
    else:
        fp.SetPosition(P(*at))
    for p in fp.Pads():
        n = (pads or {}).get(p.GetNumber())
        if n:
            p.SetNet(net(n))
    fp.Reference().SetVisible(silk_ref and not ref.startswith(('U', 'J6', 'J7')))
    fp.Value().SetVisible(False)
    return fp


def padxy(fp, num):
    p = [p for p in fp.Pads() if p.GetNumber() == str(num)][0].GetPosition()
    return (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y))


def line(x1, y1, x2, y2, layer=pcbnew.F_SilkS, w=0.15):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x1, y1))
    s.SetEnd(P(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(FromMM(w))
    board.Add(s)


OUTLINES = []
AVOID = []


def rect(x1, y1, x2, y2, layer=pcbnew.F_SilkS, w=0.15, dash=False):
    if dash == 'later':
        OUTLINES.append((x1, y1, x2, y2)); return
    if dash:
        for (a, b, c, d) in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
            L = math.hypot(c - a, d - b)
            n = max(1, int(L / 1.6))
            for i in range(n):
                if i % 2 == 0:
                    t0, t1 = i / n, min(1, (i + 1) / n)
                    xa, ya, xb, yb_ = a + (c - a) * t0, b + (d - b) * t0, a + (c - a) * t1, b + (d - b) * t1
                    if any(min(xa, xb) < q[2] and max(xa, xb) > q[0] and min(ya, yb_) < q[3] and max(ya, yb_) > q[1] for q in AVOID):
                        continue
                    line(xa, ya, xb, yb_, layer, w)
        return
    line(x1, y1, x2, y1, layer, w); line(x2, y1, x2, y2, layer, w)
    line(x2, y2, x1, y2, layer, w); line(x1, y2, x1, y1, layer, w)


def txt(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, bold=False, just=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(P(size, size))
    t.SetTextThickness(FromMM(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(rot)
    if just < 0:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    elif just > 0:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)
    return t


# ------------------------------------------------------------------ outline (rounded corners r=2)
r = 2.0
for (x1, y1, x2, y2) in ((r, 0, W - r, 0), (W, r, W, H - r), (W - r, H, r, H), (0, H - r, 0, r)):
    line(x1, y1, x2, y2, pcbnew.Edge_Cuts, 0.1)
for cx, cy, a0 in ((r, r, 180), (W - r, r, 270), (W - r, H - r, 0), (r, H - r, 90)):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(P(cx, cy))
    s.SetStart(P(cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0))))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(FromMM(0.1))
    board.Add(s)

SOCK = 'Connector_PinSocket_2.54mm'
HDR = 'Connector_PinHeader_2.54mm'

# ------------------------------------------------------------------ Feather V2 (2.0 x 0.9 in), flush with left edge, USB-C out the left
FX, FY = 0.0, H - 1.0 - 22.86            # top-left corner of the Feather outline
f_bot = [None, '3V3', None, 'GND', None, None, 'TRK', 'TEMP', None, 'SD_CS', 'SD_CLK', 'SD_MOSI', 'SD_MISO', None, None, None]
f_bot_lbl = ['RST', '3V', 'NC', 'GND', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'SCK', 'MO', 'MI', 'RX', 'TX', '37']
f_top = [None, None, '5V', None, None, 'IN1', 'IN2', None, 'ENC', None, None, None]
f_top_lbl = ['BAT', 'EN', 'USB', '13', '12', '27', '33', '15', '32', '14', 'SCL', 'SDA']
yb = FY + 22.86 - 1.27
yt = FY + 22.86 - 21.59
U3a = place(SOCK, 'PinSocket_1x16_P2.54mm_Vertical', 'J6', 'Feather 16-pin socket', (FX + 6.35, yb), 90,
            {str(i + 1): n for i, n in enumerate(f_bot) if n})
U3b = place(SOCK, 'PinSocket_1x12_P2.54mm_Vertical', 'J7', 'Feather 12-pin socket', (FX + 16.51, yt), 90,
            {str(i + 1): n for i, n in enumerate(f_top) if n})
assert abs(padxy(U3a, 16)[0] - (FX + 44.45)) < 0.01, padxy(U3a, 16)
assert abs(padxy(U3b, 12)[0] - (FX + 44.45)) < 0.01
rect(FX + 0.8, FY, FX + 50.8, FY + 22.86, dash='later')

# ------------------------------------------------------------------ DRV8871 (0.8 x 0.95 in), terminals toward the top edge
DX, DY = 0.5, 1.0
drv_y = DY + 24.13 - 2.54
U1 = place(SOCK, 'PinSocket_1x04_P2.54mm_Vertical', 'U1', 'DRV8871 socket', (DX + 6.35, drv_y), 90,
           {'1': 'IN2', '2': 'IN1', '3': '12V', '4': 'GND'})
rect(DX, DY, DX + 20.32, DY + 24.13, dash='later')

# ------------------------------------------------------------------ microSD 4682 (1.0 x 0.9 in), card slot toward the top edge
SX, SY = 25.5, 1.0
sd_y = SY + 22.86 - 2.54
sd_n = ['3V3', 'GND', 'SD_CLK', 'SD_MISO', 'SD_MOSI', 'SD_CS', None, None, None]
U6 = place(SOCK, 'PinSocket_1x09_P2.54mm_Vertical', 'U6', 'microSD socket', (SX + 12.7 - 10.16, sd_y), 90,
           {str(i + 1): n for i, n in enumerate(sd_n) if n})
rect(SX, SY, SX + 25.4, SY + 22.86, dash='later')

# ------------------------------------------------------------------ MPM3610 buck (0.4 x 0.675 in)
BX, BY = 54.0, 1.0
bk_y = BY + 17.145 - 2.54
U2 = place(SOCK, 'PinSocket_1x04_P2.54mm_Vertical', 'U2', 'MPM3610 socket', (BX + 1.27, bk_y), 90,
           {'1': 'GND', '2': '5V_BUCK', '3': '12V'})
rect(BX, BY, BX + 10.16, BY + 17.145, dash='later')

# ------------------------------------------------------------------ track power in and the 12 V zone (right side)
J1 = place('TerminalBlock_Phoenix', 'TerminalBlock_Phoenix_PT-1,5-2-3.5-H_1x02_P3.50mm_Horizontal', 'J1', 'Track in 3.5mm',
           (80.0, 48.0), 270, {'1': 'TRK_IN', '2': 'GND'}, silk_ref=False)
F1 = place('MSR', 'Polyfuse_Radial_P5.08mm', 'F1', 'Polyfuse 2A hold 16V+', (78.5, 36.0), 90, {'1': 'TRK_IN', '2': 'F1_D1'})
D1 = place('Diode_THT', 'D_DO-201AD_P5.08mm_Vertical_KathodeUp', 'D1', '1N5822', (72.0, 30.0), 180, {'1': '12V', '2': 'F1_D1'})
C1 = place('Capacitor_THT', 'CP_Radial_D10.0mm_P5.00mm', 'C1', '1000-2200uF 25V', (61.5, 48.0), 0, {'1': '12V', '2': 'GND'})
D2 = place('Diode_THT', 'D_DO-41_SOD81_P10.16mm_Horizontal', 'D2', '1N5817', (63.0, 23.5), 180, {'1': '5V', '2': '5V_BUCK'})
C2 = place('Capacitor_THT', 'CP_Radial_D8.0mm_P3.50mm', 'C2', '470uF 10V', (66.5, 10.0), 0, {'1': '5V', '2': 'GND'})
J5 = place(HDR, 'PinHeader_1x04_P2.54mm_Vertical', 'J5', 'Test 12V 5V 3V GND', (79.5, 4.0), 0,
           {'1': '12V', '2': '5V', '3': '3V3', '4': 'GND'}, silk_ref=False)

# ------------------------------------------------------------------ sensor connectors along the bottom edge
J3 = place(HDR, 'PinHeader_1x04_P2.54mm_Vertical', 'J3', 'Encoder ITR20001', (54.5, 57.5), 90,
           {'1': 'LED_A', '2': 'GND', '3': 'ENC', '4': 'GND'}, silk_ref=False)
J4 = place(HDR, 'PinHeader_1x02_P2.54mm_Vertical', 'J4', 'Motor NTC', (68.5, 57.5), 90, {'1': 'TEMP', '2': 'GND'}, silk_ref=False)

# ------------------------------------------------------------------ small parts under the Feather (between its header rows)
RES = 'Resistor_THT'
RF = 'R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal'
R1 = place(RES, RF, 'R1', '47k', (10.0, 44.0), 0, {'1': 'F1_D1', '2': 'TRK'})
R2 = place(RES, RF, 'R2', '10k', (10.0, 48.5), 0, {'1': 'TRK', '2': 'GND'})
C4 = place('Capacitor_THT', 'C_Disc_D3.0mm_W1.6mm_P2.50mm', 'C4', '100nF', (21.0, 48.5), 0, {'1': 'TRK', '2': 'GND'})
R5 = place(RES, RF, 'R5', '10k', (24.5, 44.0), 0, {'1': '3V3', '2': 'TEMP'})
R4 = place(RES, RF, 'R4', '10k', (34.5, 44.0), 0, {'1': '3V3', '2': 'ENC'})
R3 = place(RES, RF, 'R3', '470', (34.5, 48.5), 0, {'1': '3V3', '2': 'LED_A'})

# ------------------------------------------------------------------ mounting holes M2
for i, (x, y) in enumerate(((3.0, 3.0), (W - 3.0, H - 3.0), (W - 3.0, 18.5), (3.0, 49.5))):
    place('MountingHole', 'MountingHole_2.2mm_M2', f'H{i+1}', 'M2', (x, y), 0, pad1=False, silk_ref=False)

# ------------------------------------------------------------------ silkscreen labels
txt('MSR CAR 1 CARRIER  v1.0', 30.0, 30.5, 1.0, bold=True)
txt('U3 FEATHER ESP32 V2  (USB-C to the left edge)', 25.4, FY + 15.3, 1.0, bold=True)
for i, l in enumerate(f_bot_lbl):
    txt(l, FX + 6.35 + 2.54 * i, yb - 2.3, 0.8)
for i, l in enumerate(f_top_lbl):
    txt(l, FX + 16.51 + 2.54 * i, yt + 2.3, 0.8)
txt('U1 DRV8871', DX + 10.16, DY + 10.5, 1.0, bold=True)
txt('terminals to edge', DX + 10.16, DY + 12.3, 0.8)
for i, l in enumerate(['IN2', 'IN1', 'VM', 'GND']):
    txt(l, DX + 6.35 + 2.54 * i, drv_y - 2.3, 0.8)
txt('U6 microSD', SX + 12.7, SY + 10.5, 1.0, bold=True)
txt('card slot to edge', SX + 12.7, SY + 12.3, 0.8)
for i, l in enumerate(['3V', 'GND', 'CLK', 'SO', 'SI', 'CS', 'D1', 'D2', 'DET']):
    txt(l, SX + 2.54 + 2.54 * i, sd_y - 2.3, 0.8)
txt('U2', BX + 5.08, BY + 4.8, 0.9, bold=True)
txt('MPM3610', BX + 5.08, BY + 6.5, 0.9, bold=True)
txt('5V', BX + 5.08, BY + 8.2, 0.9, bold=True)
for i, l in enumerate(['GND', '5V', 'Vin', 'En']):
    txt(l, BX + 1.27 + 2.54 * i, bk_y - 2.3, 0.8)
txt('J1 TRACK IN', 72.8, 49.75, 0.9, rot=90, bold=True)
txt('+', 74.8, 48.0, 1.2, bold=True)
txt('-', 74.8, 51.5, 1.2, bold=True)
for i, l in enumerate(['12V', '5V', '3V', 'GND']):
    txt(l, 77.6, 4.0 + 2.54 * i, 0.8, just=1)
txt('J3 ENCODER', 58.3, 53.9, 0.8, bold=True)
for i, l in enumerate(['LED', 'K', 'C', 'E']):
    txt(l, 54.5 + 2.54 * i, 55.6, 0.8)
txt('J4 NTC', 69.77, 53.9, 0.8, bold=True)
txt('MEC 434 Midnight Sun Rally - Team 1', 42.0, 54.0, 0.9, layer=pcbnew.B_SilkS)
txt('Carrier v1.0  2026-11', 42.0, 56.0, 0.9, layer=pcbnew.B_SilkS)

txt('J5 TEST', 75.5, 13.6, 0.8, bold=True)
for fp in board.GetFootprints():
    if fp.GetReference().startswith('H'):
        continue
    bb = fp.GetBoundingBox(False, False)
    AVOID.append((pcbnew.ToMM(bb.GetLeft()) - 0.3, pcbnew.ToMM(bb.GetTop()) - 0.3, pcbnew.ToMM(bb.GetRight()) + 0.3, pcbnew.ToMM(bb.GetBottom()) + 0.3))
for o in OUTLINES:
    rect(*o, dash=True)
board.Save(OUT)
print('saved', OUT, 'nets', len(NETS))
