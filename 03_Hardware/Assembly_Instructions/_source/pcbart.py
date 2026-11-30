"""Carrier-board drawings for the v03 instructions. Units: 100 per inch (same as prims); 1 mm = 3.937 units."""
import sys, os, functools
sys.path.insert(0, '/tmp/claude-0/-home-user/d3b76ef7-df31-5395-9e52-e7c4da5910e0/scratchpad/pcb')
from prims import *
import pcbnew
import preview

PCB = '/tmp/claude-0/-home-user/d3b76ef7-df31-5395-9e52-e7c4da5910e0/scratchpad/pcb/carrier.kicad_pcb'
preview.SRC = PCB
U = 1 / 0.254
BW, BH = 84 * U, 60 * U

# breakout placements (mm, top-left of each breakout outline) — same numbers as mk.py
FEA = (0.0, 60 - 1 - 22.86)
DRV = (0.5, 1.0)
SDB = (25.5, 1.0)
BUK = (54.0, 1.0)


@functools.lru_cache(None)
def _board():
    b = pcbnew.LoadBoard(PCB)
    pads, boxes = {}, {}
    for fp in b.GetFootprints():
        r = fp.GetReference()
        for p in fp.Pads():
            c = p.GetPosition()
            pads[(r, p.GetNumber())] = (pcbnew.ToMM(c.x) * U, pcbnew.ToMM(c.y) * U)
        bb = fp.GetBoundingBox(False, False)
        boxes[r] = tuple(pcbnew.ToMM(v) * U for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    return pads, boxes


def P(ref, pad='1'):
    return _board()[0][(ref, str(pad))]


def BOX(ref):
    return _board()[1][ref]


@functools.lru_cache(None)
def bare(side='top'):
    gsvg, ox, oy, w, h = preview.render(side)
    return g(gsvg, -ox * U, -oy * U, U)


# ---------------------------------------------------------------- parts as soldered (top view, units)
def socket(ref, n, color='#1d1d1f'):
    x1, y1 = P(ref, 1)
    x2, _ = P(ref, n)
    s = f'<rect x="{x1-5:.1f}" y="{y1-5:.1f}" width="{x2-x1+10:.1f}" height="10" rx="1" fill="{color}"/>'
    for i in range(n):
        x = x1 + (x2 - x1) * i / (n - 1)
        s += f'<rect x="{x-1.6:.1f}" y="{y1-1.6:.1f}" width="3.2" height="3.2" fill="#000"/>'
    return s


def male_header(ref, n, vertical=False):
    x1, y1 = P(ref, 1)
    x2, y2 = P(ref, n)
    if vertical:
        s = f'<rect x="{x1-5:.1f}" y="{y1-5:.1f}" width="10" height="{y2-y1+10:.1f}" rx="1" fill="#1d1d1f"/>'
    else:
        s = f'<rect x="{x1-5:.1f}" y="{y1-5:.1f}" width="{x2-x1+10:.1f}" height="10" rx="1" fill="#1d1d1f"/>'
    for i in range(n):
        x = x1 + (x2 - x1) * i / (n - 1)
        y = y1 + (y2 - y1) * i / (n - 1)
        s += f'<rect x="{x-2.5:.1f}" y="{y-2.5:.1f}" width="5" height="5" fill="{C["gold"]}" stroke="#9c7d22" stroke-width="0.6"/>'
    return s


def part(ref):
    v = {'R1': '47k', 'R2': '10k', 'R4': '10k', 'R5': '10k', 'R3': '470'}
    if ref in v:
        return resistor(*P(ref, 1), *P(ref, 2), BANDS[v[ref]], body=0.62)
    if ref == 'C4':
        (x1, y1), (x2, y2) = P(ref, 1), P(ref, 2)
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#9aa0a6" stroke-width="1.5"/>' + ceramic((x1 + x2) / 2, y1 - 1)
    if ref == 'D2':
        return diode(*P('D2', 2), *P('D2', 1))        # stripe (cathode) at pad 1
    if ref == 'D1':
        (kx, ky), (ax, ay) = P('D1', 1), P('D1', 2)
        return (f'<path d="M{ax} {ay} L{kx} {ky}" stroke="#9aa0a6" stroke-width="2.4"/>'
                f'<circle cx="{ax}" cy="{ay}" r="11" fill="#262626"/><circle cx="{ax}" cy="{ay}" r="6.5" fill="#d8d8d8"/>'
                f'<circle cx="{ax}" cy="{ay}" r="2" fill="#9aa0a6"/>')
    if ref in ('C1', 'C2'):
        (x1, y1), (x2, y2) = P(ref, 1), P(ref, 2)
        r = 5 * U if ref == 'C1' else 4 * U
        return ecap((x1 + x2) / 2, y1, r, minus_side='right')
    if ref == 'F1':
        (x1, y1), (x2, y2) = P('F1', 1), P('F1', 2)
        s = f'<ellipse cx="{(x1+x2)/2}" cy="{(y1+y2)/2}" rx="7" ry="13" fill="#f2c11d" stroke="#b18a07"/>'
        return s + text((x1 + x2) / 2, (y1 + y2) / 2 + 3, 'F', 8, '#6b5200', 700)
    if ref == 'J1':
        (x1, y1), (x2, y2) = P('J1', 1), P('J1', 2)
        s = f'<rect x="{x1-12}" y="{y1-9}" width="27" height="{y2-y1+18}" rx="2" fill="{C["tb"]}" stroke="{C["tb_dark"]}"/>'
        for (x, y) in ((x1, y1), (x2, y2)):
            s += f'<circle cx="{x-1}" cy="{y}" r="5" fill="#c9ccd0" stroke="#7d8288" stroke-width="0.7"/><line x1="{x-4.5}" y1="{y}" x2="{x+2.5}" y2="{y}" stroke="#5d6168" stroke-width="1.3"/>'
            s += f'<rect x="{x+8}" y="{y-4}" width="5" height="8" fill="#0f3d1d"/>'
        return s
    if ref in ('J6',):
        return socket('J6', 16)
    if ref == 'J7':
        return socket('J7', 12)
    if ref == 'U6':
        return socket('U6', 9)
    if ref in ('U1', 'U2'):
        return socket(ref, 4)
    if ref == 'J5':
        return male_header('J5', 4, vertical=True)
    return ''


def glow(refs, pad=4):
    s = ''
    for r in refs:
        x1, y1, x2, y2 = BOX(r)
        s += f'<rect x="{x1-pad:.1f}" y="{y1-pad:.1f}" width="{x2-x1+2*pad:.1f}" height="{y2-y1+2*pad:.1f}" rx="5" fill="{C["hl"]}" fill-opacity="0.35" stroke="{C["hl"]}" stroke-width="2.5"/>'
    return s


# ---------------------------------------------------------------- breakouts at true size (units)
def drv_true(labels=True):
    w, h = 20.32 * U, 24.13 * U
    s = f'<rect x="0" y="0" width="{w:.1f}" height="{h:.1f}" rx="6" fill="{C["pcb_blue"]}"/>'
    s += mount_hole(2.54 * U, h - 2.54 * U, 4.5) + mount_hole(17.78 * U, h - 2.54 * U, 4.5)
    for (x0, lab) in ((2.29, 'MOTOR'), (10.93, 'POWER')):
        s += g(tb35(0, 0, 2), x0 * U, 0.6 * U, 1.0)
        if labels:
            s += text((x0 + 3.5) * U, 9.3 * U, lab, 5, C['silk'], 700)
    s += f'<rect x="{6.5*U:.1f}" y="{10.2*U:.1f}" width="{6*U:.1f}" height="{5*U:.1f}" fill="#111"/>'
    for i, n in enumerate(['IN2', 'IN1', 'VM', 'GND']):
        x = (6.35 + 2.54 * i) * U
        s += hole(x, h - 2.54 * U)
        if labels:
            s += text(x, h - 5.0 * U, n, 4.2, C['silk'], 700)
    if labels:
        s += text(w / 2, 17.7 * U, 'DRV8871', 6.5, C['silk'], 700)
    return s


def mpm_true(labels=True):
    w, h = 10.16 * U, 17.145 * U
    s = f'<path d="M0 0 H{w:.1f} V{h-10:.1f} L{w-10:.1f} {h:.1f} H10 L0 {h-10:.1f} Z" fill="{C["pcb_black"]}" transform="scale(1,-1) translate(0,{-h:.1f})"/>'
    s += f'<rect x="{2*U:.1f}" y="{4.5*U:.1f}" width="{6*U:.1f}" height="{6*U:.1f}" fill="#3a3a3a"/>'
    s += mount_hole(w / 2, 2.54 * U, 5)
    for i, n in enumerate(['GND', '5V', 'Vin', 'En']):
        x = (1.27 + 2.54 * i) * U
        s += hole(x, h - 2.54 * U)
        if labels:
            s += text(x, h - 5.0 * U, n, 3.6, C['silk'], 700)
    return s


def sd_true(labels=True):
    w, h = 25.4 * U, 22.86 * U
    s = f'<rect x="0" y="0" width="{w:.1f}" height="{h:.1f}" rx="6" fill="{C["pcb_black"]}"/>'
    s += mount_hole(2.6 * U, 2.6 * U, 5) + mount_hole(w - 2.6 * U, 2.6 * U, 5)
    s += f'<rect x="{6*U:.1f}" y="{-1.5*U:.1f}" width="{13.4*U:.1f}" height="{14.5*U:.1f}" rx="1.5" fill="#c3c6cb" stroke="#8b9097"/>'
    s += f'<rect x="{8*U:.1f}" y="{-2.6*U:.1f}" width="{9.5*U:.1f}" height="{4*U:.1f}" fill="#2d2d2d"/>'
    for i, n in enumerate(['3V', 'GND', 'CLK', 'SO', 'SI', 'CS', 'D1', 'D2', 'DET']):
        x = (2.54 + 2.54 * i) * U
        s += hole(x, h - 2.54 * U)
        if labels:
            s += text(x, h - 5.2 * U, n, 3.6, C['silk'], 700)
    if labels:
        s += text(w / 2, 15.6 * U, 'microSD', 5.5, C['silk'], 700)
    return s


def fea_true(labels=True):
    return feather(labels=labels)


def plugged(which=('drv', 'buck', 'sd', 'feather'), labels=True, shadow=True):
    """Breakouts drawn on top of the board at their real positions."""
    s = ''
    items = {'drv': (DRV, drv_true, 20.32, 24.13), 'buck': (BUK, mpm_true, 10.16, 17.145),
             'sd': (SDB, sd_true, 25.4, 22.86), 'feather': (FEA, fea_true, 50.8, 22.86)}
    for k in which:
        (x, y), fn, w, h = items[k]
        if shadow:
            s += f'<rect x="{x*U+5:.1f}" y="{y*U+6:.1f}" width="{w*U:.1f}" height="{h*U:.1f}" rx="7" fill="#000" opacity="0.28"/>'
        s += g(fn(labels), x * U, y * U)
    return s


def carrier(refs, new=(), extra_top=''):
    """Bare board + the listed parts soldered; `new` parts glow."""
    s = bare('top') + glow(new)
    order = ['R1', 'R2', 'R3', 'R4', 'R5', 'C4', 'D2', 'J6', 'J7', 'U6', 'U1', 'U2', 'J5', 'F1', 'D1', 'C2', 'C1', 'J1']
    for r in order:
        if r in refs:
            s += part(r)
    return s + extra_top


ALL = ['R1', 'R2', 'R3', 'R4', 'R5', 'C4', 'D2', 'J6', 'J7', 'U6', 'U1', 'U2', 'J5', 'F1', 'D1', 'C2', 'C1', 'J1']
