set -e
cd "$(dirname "$0")"
python3 mk.py carrier_placed.kicad_pcb
python3 -c "import pcbnew; b=pcbnew.LoadBoard('carrier_placed.kicad_pcb'); pcbnew.ExportSpecctraDSN(b,'carrier.dsn')"
python3 route.py
rm -f carrier.ses
timeout 900 xvfb-run -a java -jar ../fr/fr.jar -de carrier_cls.dsn -do carrier.ses -mp 100 -mt 1 > fr.log 2>&1
python3 finish.py carrier_placed.kicad_pcb carrier.ses carrier.kicad_pcb
python3 -c "
import pcbnew
b=pcbnew.LoadBoard('carrier.kicad_pcb')
pcbnew.WriteDRCReport(b,'drc.rpt',pcbnew.EDA_UNITS_MILLIMETRES,True)"
grep -E '^\[' drc.rpt | cut -d']' -f1 | sort | uniq -c | sort -rn
grep -E 'Found' drc.rpt
