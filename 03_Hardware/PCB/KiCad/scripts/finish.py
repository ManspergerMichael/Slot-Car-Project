import pcbnew, sys
from pcbnew import FromMM, VECTOR2I
src, ses, out = sys.argv[1:4]
b = pcbnew.LoadBoard(src)
import re
def nm(v): return int(round(float(v) / 10000 * 1e6))
txt = open(ses).read()
txt = txt[txt.index('(network_out'):]
LAY = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
nt = nv = 0
for m in re.finditer(r'\(net\s+("?)([^\s"]+)\1(.*?)\n    \)', txt, re.S):
    net = b.FindNet(m.group(2)); body = m.group(3)
    for p in re.finditer(r'\(path\s+(\S+)\s+(\d+)\s+([-\d\s]+)\)', body):
        nums = [int(v) for v in p.group(3).split()]
        pts = [(nm(nums[i]), -nm(nums[i+1])) for i in range(0, len(nums), 2)]
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(VECTOR2I(*a)); t.SetEnd(VECTOR2I(*c))
            t.SetWidth(nm(p.group(2))); t.SetLayer(LAY[p.group(1)]); t.SetNet(net); b.Add(t); nt += 1
    for v in re.finditer(r'\(via\s+"[^"]+"\s+(-?\d+)\s+(-?\d+)', body):
        via = pcbnew.PCB_VIA(b); via.SetPosition(VECTOR2I(nm(v.group(1)), -nm(v.group(2))))
        via.SetWidth(FromMM(0.8)); via.SetDrill(FromMM(0.4)); via.SetNet(net); b.Add(via); nv += 1
print('tracks', nt, 'vias', nv)
W, H = 84.0, 60.0
gnd = b.FindNet('GND')
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
        ol.Append(FromMM(x), FromMM(y))
    z.SetLocalClearance(FromMM(0.3))
    z.SetMinThickness(FromMM(0.25))
    z.SetThermalReliefGap(FromMM(0.4))
    z.SetThermalReliefSpokeWidth(FromMM(0.6))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(out)
