KP="C:/Users/myl/AppData/Local/Programs/KiCad/10.0/bin"
for i in 1 2 3 4; do
  "$KP/python.exe" repair.py > route/rep_$i.txt 2>&1
  python -X utf8 route.py 60 > route/route_run_$i.txt 2>&1
  echo "iter $i: $(grep -o 'score of [0-9.]* ([0-9]* unrouted)' route/freerouting.log | tail -1)"
  cp route/thermo_clock.ses route/r2_it$i.ses
  "$KP/python.exe" gen_pcb.py finish > route/finish_$i.txt 2>&1
  "$KP/kicad-cli.exe" pcb drc --severity-all -o drc.rpt thermo_clock.kicad_pcb >/dev/null 2>&1
  u=$(grep -o "Found [0-9]* unconnected" drc.rpt)
  echo "   DRC: $u ; $(grep -o 'Found [0-9]* DRC violations' drc.rpt)"
  case "$u" in "Found 0 unconnected") break;; esac
done
