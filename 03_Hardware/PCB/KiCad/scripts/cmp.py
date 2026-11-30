import re, pcbnew
t=open('sch.net').read()
sch={}
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\)\s*\)\s*(?=\(net|\))', t, re.S):
    for n in re.finditer(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
        nm=m.group(1).lstrip('/')
        if not nm.startswith(('unconnected','Net-')): sch[(n.group(1), n.group(2))]=nm
b=pcbnew.LoadBoard('carrier.kicad_pcb')
pcb={}
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname(): pcb[(fp.GetReference(),p.GetNumber())]=p.GetNetname()
bad=[(k,pcb.get(k),sch.get(k)) for k in set(pcb)|set(sch) if pcb.get(k)!=sch.get(k)]
print('pcb pads',len(pcb),'sch nodes',len(sch),'mismatch',sorted(bad))
