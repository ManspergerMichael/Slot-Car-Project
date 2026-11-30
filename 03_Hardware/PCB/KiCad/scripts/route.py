import re, subprocess, sys
dsn = open('carrier.dsn').read()
power = ['12V', 'TRK_IN', 'F1_D1']
mid = ['5V', '5V_BUCK', 'GND', '3V3']
m = re.search(r'\(class kicad_default "" (.*?)\n\s+\(circuit', dsn, re.S)
nets = m.group(1).split()
sig = [n for n in nets if n not in power + mid]
def cls(name, ns, w):
    return f'''(class {name} {" ".join(ns)}
      (circuit
        (use_via Via[0-1]_800:400_um)
      )
      (rule
        (width {w})
        (clearance 250.1)
      )
    )
    '''
new = cls('kicad_default', sig, 300) + cls('Power', power, 1200) + cls('Mid', mid, 800)
start = dsn.index('(class kicad_default')
end = dsn.index('(wiring')
# find the end of the class block: last ')' of network before wiring
blk = dsn[start:end]
close = blk.rindex(')')
dsn = dsn[:start] + new + blk[close:] + dsn[end:]
open('carrier_cls.dsn', 'w').write(dsn)
