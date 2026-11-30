"""Step illustrations for v03 (carrier PCB). Each returns (w, h, svg)."""
from layout import *
import art
import pcbart as pa

S, OX, OY = 2.05, 18, 34          # carrier drawn at this scale/offset in most steps


def CP(ref, pad='1', s=S, ox=OX, oy=OY):
    x, y = pa.P(ref, pad)
    return ox + x * s, oy + y * s


def CB(ref, s=S, ox=OX, oy=OY):
    x1, y1, x2, y2 = pa.BOX(ref)
    return ox + x1 * s, oy + y1 * s, ox + x2 * s, oy + y2 * s


def board(content, s=S, ox=OX, oy=OY):
    return g(content, ox, oy, s)


def ring(x, y, r=13, col=C['arrow']):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="none" stroke="{col}" stroke-width="3.5"/>'


def lead(x1, y1, x2, y2, col='#7a8696'):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="1.8"/>'


def label(x, y, t, anchor='start', size=13, col=C['ink']):
    return text(x, y, t, size, col, 800, anchor)


def side_part(kind):
    """Small side views used inside callouts (local coords centred at 0,0)."""
    pcb = '<rect x="-80" y="10" width="160" height="10" fill="#1d6b3a"/>'
    if kind == 'socket':
        s = pcb + '<rect x="-50" y="-30" width="100" height="40" fill="#1d1d1f"/>'
        for x in (-35, -12, 12, 35):
            s += f'<line x1="{x}" y1="20" x2="{x}" y2="30" stroke="#bbb" stroke-width="3"/><rect x="{x-4}" y="-30" width="8" height="5" fill="#000"/>'
        s += text(0, 48, 'flat and square,', 10, C['ink'], 700) + text(0, 61, 'solder underneath', 10, C['ink'], 700)
        return s
    if kind == 'header':
        s = '<rect x="-80" y="-30" width="160" height="10" fill="#222326"/>'
        s += '<rect x="-60" y="-20" width="120" height="10" fill="#1d1d1f"/>'
        for x in (-45, -15, 15, 45):
            s += f'<line x1="{x}" y1="-40" x2="{x}" y2="30" stroke="{C["gold"]}" stroke-width="4"/>'
        s += text(0, -46, 'breakout (top side up)', 9.5, C['ink'], 700)
        s += arrow(95, -20, 95, 30, C['ink'], 3, 8) + text(0, 48, 'long pins point DOWN', 10, C['ink'], 800)
        return s
    if kind == 'd1':
        s = pcb.replace('-80', '-60').replace('160', '120') + '<rect x="-12" y="-62" width="24" height="56" rx="4" fill="#262626"/><rect x="-12" y="-62" width="24" height="9" fill="#d8d8d8"/>'
        s += '<path d="M0 -62 Q0 -76 22 -76 Q34 -76 34 -60 L34 20" stroke="#9aa0a6" stroke-width="3" fill="none"/>'
        s += '<line x1="0" y1="-6" x2="0" y2="20" stroke="#9aa0a6" stroke-width="3"/>'
        s += text(-40, -66, 'band UP', 10, C['ink'], 800, 'end') + text(-16, 40, 'leg into K (square pad)', 9.5, C['ink'], 700)
        return s
    if kind == 'cap':
        s = pcb + art.ecap_side(-14, -60, 28, 50).replace('y2="{}"'.format(-60 + 50 + 18), '')
        return s
    return ''


# ================================================================ A · build the carrier
def a1_small():
    new = ['R1', 'R2', 'R3', 'R4', 'R5', 'C4', 'D2']
    s = board(pa.carrier(new, new=new))
    leg = [('47k', 'R1', 'yellow violet orange'), ('10k', 'R2 R4 R5', 'brown black orange'), ('470', 'R3', 'yellow violet brown')]
    y = 120
    s += label(735, 95, 'Colour bands', 'start', 14)
    for v, refs, cols in leg:
        s += resistor(735, y, 815, y, BANDS[v], body=0.9) + label(825, y + 5, refs, 'start', 13)
        s += text(735, y + 24, cols, 10.5, C['soft'], 700, 'start')
        y += 56
    x, yk = CP('D2', '1')
    s += lead(x, yk, 760, 350) + label(765, 345, 'D2: stripe on K', 'start', 13) + text(765, 362, '(the square pad)', 11, C['soft'], 700, 'start')
    xc, yc = CP('C4', '1')
    s += lead(xc + 4, yc, 735, 440) + label(740, 444, 'C4 104 (any way round)', 'start', 12)
    return 910, 520, s


def a2_sockets():
    done = ['R1', 'R2', 'R3', 'R4', 'R5', 'C4', 'D2']
    new = ['J6', 'J7', 'U1', 'U2', 'U6', 'J5']
    s = board(pa.carrier(done + new, new=new))
    for ref, t, n in (('J7', '12-pin socket', 12), ('J6', '16-pin socket', 16), ('U6', '9-pin socket', 9), ('U1', '4-pin socket', 4), ('U2', '4-pin', 4)):
        x1, y1, x2, y2 = CB(ref)
        s += tag((x1 + x2) / 2, y1 - 12, t, C['ink'], size=11)
    s += callout(820, 380, 80, side_part('socket'), *CP('J6', '8'), 14)
    x, y = CP('J5', '1')
    s += tag(x - 4, y - 22, 'J5 4-pin header', C['ink'], size=11)
    return 910, 520, s


def a3_power():
    done = ['R1', 'R2', 'R3', 'R4', 'R5', 'C4', 'D2', 'J6', 'J7', 'U1', 'U2', 'U6', 'J5']
    new = ['J1', 'F1', 'D1', 'C1', 'C2']
    s = board(pa.carrier(done + new, new=new))
    s += callout(825, 150, 78, side_part('d1'), *CP('D1', '2'), 14)
    capside = ('<rect x="-80" y="22" width="160" height="10" fill="#1d6b3a"/>' + art.ecap_side(-14, -62, 28, 50)
               + text(0, 58, '+ leg in the square pad', 9.5, C['ink'], 800))
    s += callout(825, 345, 78, capside, *CP('C1', '1'), 14)
    x, y = CP('J1', '1')
    s += label(700, 485, 'J1: wire openings face the edge', 'start', 12)
    return 910, 520, s


def a4_check():
    s = board(pa.carrier(pa.ALL))
    s += multimeter(745, 120, 1.0, ' •))) ', 'beep')
    s += text(780, 262, 'continuity', 12, C['ink'], 800)
    for ref, pad in (('J1', '2'), ('J5', '4'), ('C1', '2')):
        s += ring(*CP(ref, pad))
    for ref, pad in (('J5', '1'), ('J5', '3')):
        s += ring(*CP(ref, pad), col='#2f6fd6')
    s += label(700, 330, 'red circles: all beep', 'start', 12) + text(700, 347, 'to each other (GND)', 11.5, C['soft'], 700, 'start')
    s += label(700, 380, 'blue circles: no beep', 'start', 12) + text(700, 397, 'to GND (12V, 3V)', 11.5, C['soft'], 700, 'start')
    return 910, 520, s


def bench_supply(x, y, reading='12.0V 0.50A'):
    return g('<rect x="0" y="0" width="150" height="100" rx="8" fill="#3a3f47"/><rect x="12" y="12" width="126" height="34" rx="3" fill="#0f1a12"/>' +
             text(75, 35, reading, 13, '#5dff8a', 700, extra='font-family="DejaVu Sans Mono, monospace"') +
             '<circle cx="45" cy="74" r="9" fill="#d6342c"/><circle cx="105" cy="74" r="9" fill="#222" stroke="#888"/>' +
             text(75, 118, 'bench supply, 0.5 A limit', 11, C['ink'], 700), x, y)


def a5_bench1():
    s = board(pa.carrier(pa.ALL))
    (px, py), (mx, my) = CP('J1', '1'), CP('J1', '2')
    s += bench_supply(740, 380)
    s += wire([(785, 454), (785, 420), (px + 30, 420), (px + 30, py), (px + 10, py)], C['w12'], 4)
    s += wire([(845, 454), (845, 440), (mx + 44, 440), (mx + 44, my), (mx + 10, my)], C['gnd'], 4)
    s += multimeter(760, 60, 0.9, '11.5 V', 'V ⎓')
    for pad, t in (('1', '12V ≈ 11.5'), ('2', '5V = 0'), ('3', '3V = 0')):
        x, y = CP('J5', pad)
        s += ring(x, y, 10)
    s += label(735, 245, 'J5, black probe on GND:', 'start', 12)
    for i, t in enumerate(['12V ≈ 11.5 V', '5V = 0 V', '3V = 0 V']):
        s += text(735, 266 + i * 19, t, 12.5, C['ink'], 700, 'start')
    s += text(735, 340, 'no boards plugged in yet', 11, C['soft'], 700, 'start')
    return 910, 520, s


# ================================================================ B · prepare the breakouts
def b1_feather():
    s = g(feather(labels=True), 110, 150, 3.0)
    for (x0, n, y0, t) in ((65, 12, 150 + 6 * 3, '12-pin header → top row (BAT … SDA)'), (25, 16, 150 + 84 * 3, '16-pin header → bottom row (RST … 37)')):
        x1 = 110 + (x0 - 5) * 3
        s += f'<rect x="{x1}" y="{y0-15}" width="{n*30}" height="30" rx="3" fill="#1d1d1f" opacity="0.9"/>'
        for i in range(n):
            s += f'<rect x="{x1+15+i*30-5}" y="{y0-5}" width="10" height="10" fill="{C["gold"]}"/>'
        s += text(x1 + n * 15, y0 - 24 if y0 < 300 else y0 + 40, t, 13, C['ink'], 800)
    s += callout(800, 300, 95, g(side_part('header'), 0, 0, 1.0), 640, 430, 14)
    return 910, 560, s


def b2_drv():
    sc = 6.0
    s = g(pa.drv_true(), 120, 70, sc / pa.U * 1.0) if False else g(pa.drv_true(), 110, 60, 3.6)
    s += arrow(110 + 15 * 3.6, 30, 110 + 15 * 3.6, 58) + arrow(110 + 49 * 3.6, 30, 110 + 49 * 3.6, 58)
    s += text(110 + 40 * 3.6, 22, 'terminal blocks on top, openings facing OUT', 13, C['ink'], 800)
    hy = 60 + (24.13 - 2.54) * pa.U * 3.6
    x1 = 110 + (6.35 - 1.27) * pa.U * 3.6
    s += f'<rect x="{x1}" y="{hy+40}" width="{4*2.54*pa.U*3.6}" height="34" rx="3" fill="#1d1d1f"/>'
    for i in range(4):
        cx = 110 + (6.35 + 2.54 * i) * pa.U * 3.6
        s += f'<rect x="{cx-6}" y="{hy+51}" width="12" height="12" fill="{C["gold"]}"/>'
    s += arrow(x1 + 70, hy + 92, x1 + 70, hy + 78)
    s += text(x1 + 72, hy + 112, '4-pin header from underneath', 13, C['ink'], 800)
    s += callout(760, 230, 95, side_part('header'), x1 + 70, hy, 14)
    s += callout(760, 450, 70, g(cross_mark(0, 0, 1.6), 0, -12) + text(0, 30, 'leave Rlim', 11, C['ink'], 700) + text(0, 44, 'as shipped', 11, C['ink'], 700), 110 + 60 * 3.6, 60 + 50 * 3.6, 12)
    return 910, 560, s


def b3_buck_sd():
    s = g(pa.mpm_true(), 70, 70, 4.6)
    s += g(pa.sd_true(), 380, 70, 4.0)
    for (x0, n, x00, y00, sc) in ((1.27, 4, 70, 70 + (17.145 - 2.54) * pa.U * 4.6, 4.6), (2.54, 9, 380, 70 + (22.86 - 2.54) * pa.U * 4.0, 4.0)):
        x1 = x00 + (x0 - 1.27) * pa.U * sc
        w = n * 2.54 * pa.U * sc
        s += f'<rect x="{x1}" y="{y00+50}" width="{w}" height="34" rx="3" fill="#1d1d1f"/>'
        for i in range(n):
            cx = x00 + (x0 + 2.54 * i) * pa.U * sc
            s += f'<rect x="{cx-6}" y="{y00+61}" width="12" height="12" fill="{C["gold"]}"/>'
        s += arrow(x1 + w / 2, y00 + 100, x1 + w / 2, y00 + 88)
    s += text(70 + 23 * 4.6 / 2, 22, 'MPM3610 (U2)', 14, C['ink'], 800)
    s += text(380 + 50 * 4.0, 22, 'microSD (U6)', 14, C['ink'], 800)
    s += text(450, 520, 'Both headers go in from underneath, long pins down. Format the card FAT32, then push it in until it clicks.', 12.5, C['ink'], 700)
    return 910, 540, s


def b4_encoder():
    s = itr20001(330, 50, 3.4, labels=False)
    s += text(330 + 14 * 3.4, 40, 'IR LED', 13, C['ink'], 800, 'end') + text(330 + 26 * 3.4, 40, 'sensor', 13, C['ink'], 800, 'start')
    lx = {n: 330 + v * 3.4 for n, v in zip('AKCE', (5, 15, 25, 35))}
    y0 = 50 + 52 * 3.4
    cols = {'A': C['w3'], 'K': C['gnd'], 'C': C['sig'], 'E': C['gnd']}
    pins = {'A': 'J3 pin 1 LED', 'K': 'J3 pin 2 K', 'C': 'J3 pin 3 C', 'E': 'J3 pin 4 E'}
    for i, n in enumerate('AKCE'):
        x = lx[n]
        tx = 150 + i * 190
        s += wire([(x, y0), (x, y0 + 70), (tx, y0 + 190), (tx, y0 + 230)], cols[n], 5)
        s += tag(tx, y0 + 252, pins[n], cols[n], size=12.5)
        s += f'<circle cx="{x}" cy="{50 + 41 * 3.4}" r="11" fill="#fff" stroke="#9aa0a6"/>' + text(x, 50 + 41 * 3.4 + 5, n, 13, C['ink'], 800)
    s += text(lx['E'] + 70, y0 + 40, 'heat-shrink each leg', 12, C['ink'], 700, 'start')
    mm = multimeter(-35, -60, 0.9, '1.10', 'diode ▸|')
    mm += text(0, 70, 'red on A, black on K:', 9.5, C['ink'], 700) + text(0, 83, 'reads about 1.1 V', 9.5, C['ink'], 700)
    s += callout(130, 170, 100, mm, 330 + 11 * 3.4, 50 + 15 * 3.4, 26)
    s += text(450, 560, 'R3 (470 Ω) is on the carrier now: the sensor needs only four plain wires.', 13, C['ink'], 800)
    return 910, 580, s


def b5_ntc():
    w, h, s = art.a_ntc()
    s = s.replace('leg 1 → hub NTC', 'leg 1 → J4 NTC').replace('leg 2 → hub NTC (GND rail)', 'leg 2 → J4 GND')
    return w, h, s


# ================================================================ C · assemble and test
def c1_layout():
    s = art.chassis_top(40, 70, 1.25, ghost=True)
    s += '<rect x="215" y="150" width="400" height="230" rx="10" fill="#e8edf3" fill-opacity="0.85" stroke="#2f6fd6" stroke-width="3" stroke-dasharray="8 5"/>'
    s += g(pa.carrier(pa.ALL) + pa.plugged(labels=False, shadow=False), 240, 162, 0.62)
    for t, x, y, w, h in (('IMU', 460, 168, 70, 58), ('ToF ↑', 537, 168, 70, 58), ('MAX17048', 460, 236, 90, 45)):
        s += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{C["pcb_black"]}" opacity="0.92"/>' + text(x + w / 2, y + h / 2 + 5, t, 12, '#fff', 800)
    s += '<rect x="440" y="300" width="160" height="60" rx="6" fill="none" stroke="#e6a531" stroke-width="2.5" stroke-dasharray="5 4"/>'
    s += text(520, 335, 'LiPo underneath', 10.5, '#b07614', 800)
    s += text(345, 140, 'carrier 84 × 60 mm', 12, '#2f6fd6', 800)
    s += arrow(120, 40, 40, 40, C['ink'], 4) + text(130, 45, 'FRONT (guide end)', 12, C['ink'], 800, 'start')
    s += text(40, 470, 'Carrier with the DRV8871 end toward the motor, so the motor leads stay short. IMU flat, near the middle, axes lined up.', 12.5, C['ink'], 700, 'start')
    s += text(40, 490, 'Check the height: C1 and the plugged-in boards are the tallest parts. Dry-fit with the body on before you drill.', 12.5, C['ink'], 700, 'start')
    return 900, 510, s


def c2_plug():
    s = board(pa.carrier(pa.ALL) + pa.plugged())
    tips = [('feather', 'USB-C over the left edge', 140, 540), ('drv', 'terminals toward the top edge', 110, 18), ('sd', 'card slot toward the top edge', 330, 18), ('buck', 'GND pin on the left', 560, 18)]
    for k, t, x, y in tips:
        s += label(x, y, t, 'middle', 12)
    s += label(700, 300, 'Line up every pin,', 'start', 13) + label(700, 318, 'then press straight down', 'start', 13)
    s += text(700, 342, 'Rock gently to pull a board out.', 11.5, C['soft'], 700, 'start')
    return 910, 550, s


def c3_bench2():
    s = board(pa.carrier(pa.ALL) + pa.plugged(('buck',)))
    (px, py), (mx, my) = CP('J1', '1'), CP('J1', '2')
    s += bench_supply(740, 380)
    s += wire([(785, 454), (785, 420), (px + 30, 420), (px + 30, py), (px + 10, py)], C['w12'], 4)
    s += wire([(845, 454), (845, 440), (mx + 44, 440), (mx + 44, my), (mx + 10, my)], C['gnd'], 4)
    s += multimeter(760, 60, 0.9, ' 4.7 V', 'V ⎓')
    s += ring(*CP('J5', '2'), 10)
    s += label(735, 245, 'Buck only. J5 5V ≈ 4.7 V', 'start', 12)
    s += text(735, 265, '(5 V minus the D2 drop)', 11.5, C['soft'], 700, 'start')
    s += text(735, 300, 'Then add the Feather:', 12, C['ink'], 800, 'start')
    s += text(735, 319, 'it boots, J5 3V ≈ 3.3 V', 12, C['ink'], 700, 'start')
    return 910, 520, s


def c4_mount():
    s = '<rect x="30" y="60" width="600" height="420" rx="14" fill="#d9dde3" stroke="#9aa3ae" stroke-width="2"/>'
    s += text(330, 50, 'tray: 1.5 mm perfboard or 3D-printed PETG', 12, C['soft'], 700)
    cs = 1.15
    s += g(pa.carrier(pa.ALL) + pa.plugged(labels=False), 50, 190, cs)
    fx, fy = 50 + (pa.FEA[0] * pa.U + 117.5) * cs, 190 + (pa.FEA[1] * pa.U + 27) * cs
    pos = {'tof': (60, 75), 'imu': (240, 75), 'gauge': (420, 75)}
    for k, (x, y) in pos.items():
        s += g({'tof': tof, 'imu': imu, 'gauge': maxgauge}[k](), x, y, 1.05)
    s += qt_cable([(fx, fy), (fx, 170), (40, 170), (40, 75 + 32 * 1.05), (60 + 2 * 1.05, 75 + 32 * 1.05)], 5)
    s += qt_cable([(60 + 98 * 1.05, 75 + 32 * 1.05), (240 + 2 * 1.05, 75 + 32 * 1.05)], 5)
    s += qt_cable([(240 + 98 * 1.05, 75 + 32 * 1.05), (420 + 2 * 1.05, 75 + 32 * 1.05)], 5)
    s += badge(40, 120, 1, 12, C['qt']) + badge(232, 120, 2, 12, C['qt']) + badge(412, 120, 3, 12, C['qt'])
    # LiPo to gauge, jumper to Feather JST
    s += g(lipo(lead=False), 660, 300, 1.2)
    s += wire([(660, 340), (640, 340), (640, 50), (420 + 27 * 1.05, 50), (420 + 27 * 1.05, 75 + 8 * 1.05)], C['w12'], 4)
    jx, jy = 50 + (pa.FEA[0] * pa.U + 42) * cs, 190 + (pa.FEA[1] * pa.U + 20) * cs
    s += wire([(420 + 72 * 1.05, 75 + 8 * 1.05), (420 + 72 * 1.05, 30), (600, 30), (600, 270), (jx, 270), (jx, jy)], '#7a4fd0', 4)
    s += badge(645, 200, 4, 12, C['w12']) + badge(600, 150, 5, 12, '#7a4fd0')
    s += text(745, 300 + 66 * 1.2 + 24, 'LiPo (under the tray)', 12, C['ink'], 800)
    for (x, y) in [(50, 80), (610, 80), (50, 460), (610, 460)]:
        s += f'<circle cx="{x}" cy="{y}" r="8" fill="#fff" stroke="#777" stroke-width="2"/>'
    return 900, 500, s


def c5_bench3():
    w, h, s = art.a_benchtest()
    s = s.replace(g(feather(tb=True, labels=False), 500, 100, 1.6), g(pa.carrier(pa.ALL) + pa.plugged(labels=False), 500, 60, 0.95))
    s = s.replace('on hub J1.', 'on J1.')
    s = s.replace(wire([(350, 250), (420, 250), (430, 140), (500, 140)], '#555', 5), wire([(350, 250), (420, 250), (440, 238), (505, 238)], '#555', 5))
    s = s.replace(f'<circle cx="{500+9.5*1.6}" cy="{100+21*1.6}"', '<circle cx="509" cy="238"')
    s = s.replace(text(420, 130, 'USB-C', 13, C['ink'], 800), text(420, 228, 'USB-C', 13, C['ink'], 800))
    return w, h, s


# ================================================================ D · car
def d_braids():
    w, h, s = art.a_braids()
    return w, h, s.replace('hub J1', 'carrier J1')


def d_install():
    w, h, s = art.a_install()
    s = s.replace('#c9a36b', '#1d6b3a').replace(">J1<", ' fill="#fff">J1<'.replace(' fill="#fff"', '') + '')
    s = s.replace('encoder wires → hub ENC pads', 'encoder → J3 · NTC → J4').replace('NTC pair: away from motor wires', 'NTC pair: away from motor wires')
    return w, h, s


def d_final():
    w, h, s = art.a_final()
    return w, h, s.replace('Tug-test every screw terminal; tinned ends, firmly tightened', 'Every board fully seated; J1 and motor terminals tight')
