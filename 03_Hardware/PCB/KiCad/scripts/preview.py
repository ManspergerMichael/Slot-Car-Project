"""Render a realistic top / bottom preview SVG of the carrier board from the .kicad_pcb (units: mm)."""
import sys, re, subprocess, os
import pcbnew

MM = pcbnew.ToMM
SRC = sys.argv[1] if len(sys.argv) > 1 else 'carrier.kicad_pcb'
HERE = os.path.dirname(os.path.abspath(__file__))

COL = dict(board='#17663a', cu='#2c8f52', pad='#d9b04f', hole='#1a1a1a', silk='#f4f4f0', edge='#0e4a29', bg='none')


def chain_d(ch):
    pts = [ch.CPoint(i) for i in range(ch.PointCount())]
    return 'M' + ' L'.join(f'{MM(p.x):.3f} {MM(p.y):.3f}' for p in pts) + ' Z'


def poly_d(ps):
    d = ''
    for i in range(ps.OutlineCount()):
        d += chain_d(ps.Outline(i))
        for j in range(ps.HoleCount(i)):
            d += chain_d(ps.Hole(i, j))
    return d


def silk_layer(layer_name):
    tmp = os.path.join(HERE, f'_silk_{layer_name}.svg')
    subprocess.run(['kicad-cli', 'pcb', 'export', 'svg', '--exclude-drawing-sheet', '--page-size-mode', '2', '--black-and-white',
                    '--layers', layer_name, '-o', tmp, SRC], check=True, capture_output=True)
    s = open(tmp).read()
    vb = re.search(r'viewBox="([^"]+)"', s).group(1).split()
    body = s[s.index('<g'):s.rindex('</svg>')]
    body = body.replace('#000000', COL['silk'])
    return body, float(vb[0]), float(vb[1])


def render(side='top', W=84.0, H=56.0, extra=''):
    b = pcbnew.LoadBoard(SRC)
    layer = pcbnew.F_Cu if side == 'top' else pcbnew.B_Cu
    bb = b.GetBoardEdgesBoundingBox()
    ox, oy = MM(bb.GetLeft()), MM(bb.GetTop())
    out = []
    # board body from Edge.Cuts outline
    edge = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(edge)
    out.append(f'<path d="{poly_d(edge)}" fill="{COL["board"]}" stroke="{COL["edge"]}" stroke-width="0.25"/>')
    for z in b.Zones():
        if z.IsOnLayer(layer):
            out.append(f'<path d="{poly_d(z.GetFilledPolysList(layer))}" fill="{COL["cu"]}" fill-rule="evenodd"/>')
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_TRACK' and t.GetLayer() == layer:
            s, e = t.GetStart(), t.GetEnd()
            out.append(f'<line x1="{MM(s.x):.3f}" y1="{MM(s.y):.3f}" x2="{MM(e.x):.3f}" y2="{MM(e.y):.3f}" stroke="{COL["cu"]}" stroke-width="{MM(t.GetWidth()):.3f}" stroke-linecap="round"/>')
        elif t.GetClass() == 'PCB_VIA':
            p = t.GetPosition()
            out.append(f'<circle cx="{MM(p.x):.3f}" cy="{MM(p.y):.3f}" r="{MM(t.GetWidth())/2:.3f}" fill="{COL["pad"]}"/>'
                       f'<circle cx="{MM(p.x):.3f}" cy="{MM(p.y):.3f}" r="{MM(t.GetDrillValue())/2:.3f}" fill="{COL["hole"]}"/>')
    # silkscreen (under pads so pads stay clean)
    if side == 'top':
        body, sx, sy = silk_layer('F.SilkS')
        out.append(f'<g transform="translate({sx - 0:.3f} {sy - 0:.3f})">{body}</g>')
    else:
        body, sx, sy = silk_layer('B.SilkS')
        out.append(f'<g>{body}</g>')
    for fp in b.GetFootprints():
        for p in fp.Pads():
            c = p.GetPosition()
            x, y = MM(c.x), MM(c.y)
            sz = p.GetSize()
            w, h = MM(sz.x), MM(sz.y)
            ang = p.GetOrientationDegrees()
            dr = MM(p.GetDrillSize().x)
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                out.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{dr/2:.3f}" fill="#fff" stroke="#bbb" stroke-width="0.1"/>')
                continue
            if p.GetShape() == pcbnew.PAD_SHAPE_RECT:
                shape = f'<rect x="{-w/2:.3f}" y="{-h/2:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{COL["pad"]}"/>'
            elif p.GetShape() == pcbnew.PAD_SHAPE_OVAL and abs(w - h) > 0.01:
                rr = min(w, h) / 2
                shape = f'<rect x="{-w/2:.3f}" y="{-h/2:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{rr:.3f}" fill="{COL["pad"]}"/>'
            else:
                shape = f'<circle r="{w/2:.3f}" fill="{COL["pad"]}"/>'
            out.append(f'<g transform="translate({x:.3f} {y:.3f}) rotate({-ang:.1f})">{shape}<circle r="{dr/2:.3f}" fill="{COL["hole"]}"/></g>')
    g = ''.join(out) + extra
    if side == 'bottom':
        g = f'<g transform="translate({2*ox + (MM(bb.GetWidth())):.3f} 0) scale(-1 1)">{g}</g>'
    return g, ox, oy, MM(bb.GetWidth()), MM(bb.GetHeight())


if __name__ == '__main__':
    for side in ('top', 'bottom'):
        g, ox, oy, w, h = render(side)
        pad = 2
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{ox-pad} {oy-pad} {w+2*pad} {h+2*pad}" width="{(w+2*pad)*14}" height="{(h+2*pad)*14}">{g}</svg>'
        open(os.path.join(HERE, f'preview_{side}.svg'), 'w').write(svg)
    print('ok')
