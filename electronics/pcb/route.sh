#!/usr/bin/env bash
# Placed board -> routed board. Signals go to KiCadRoutingTools with the power pours fenced off, then KiCad judges the result.
# The router works to time limits, so two runs differ. A new board replaces the saved one only if it passes every check.
set -euo pipefail
cd "$(dirname "$0")"; W=${W:-$(mktemp -d)}; R=../../tools; TRIES=${TRIES:-3}
[ -f fan-controller.kicad_pcb ] && cp fan-controller.kicad_pcb "$W/previous.kicad_pcb"
/usr/bin/python3 build_board.py "$W/placed.kicad_pcb" 2>&1 | grep -vi 'debug\|assert'
/usr/bin/python3 fence.py add "$W/placed.kicad_pcb" "$W/fenced.kicad_pcb"
cp board-rules.json "$W/fenced.kicad_pro"; cp -r fan.pretty fp-lib-table "$W/"
NETS=$(/usr/bin/python3 fence.py nets "$W/placed.kicad_pcb")
for n in $(seq "$TRIES"); do
  if "$R/venvs/routing/bin/python" "$R/KiCadRoutingTools/py_router/route.py" "$W/fenced.kicad_pcb" "$W/routed.kicad_pcb" --nets $NETS \
      --layers F.Cu B.Cu --track-width 0.2 --clearance 0.2 --via-size 0.6 --via-drill 0.3 --keep-input-copper --hole-to-hole-clearance 0.3 --board-edge-clearance 0.5 \
      --fab-tier standard --escalation off --strict-sizes --json-out "$W/route.json" > "$W/route-$n.log" 2>&1 \
    && /usr/bin/python3 fence.py remove "$W/routed.kicad_pcb" fan-controller.kicad_pcb && /usr/bin/python3 finish.py fan-controller.kicad_pcb \
    && ./check.sh --save-board; then echo "Routed on try $n"; exit 0; fi
  echo "Try $n did not pass"
done
[ -f "$W/previous.kicad_pcb" ] && cp "$W/previous.kicad_pcb" fan-controller.kicad_pcb && ./check.sh >/dev/null && echo "No route passed; the previous board is back in place"
exit 1
