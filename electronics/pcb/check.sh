#!/usr/bin/env bash
# Judge the saved board: our own rules, zones refilled, compared with the schematic. Exits non-zero on any violation.
set -euo pipefail
cd "$(dirname "$0")"; RPT=../../reports/gate-4; mkdir -p "$RPT"
if ! head -c 300 fan-controller.kicad_pcb | grep -q 'generator_version "10\.0"'; then
  echo "The board was saved by a newer KiCad (Backplane's own is 10.99), and KiCad 10.0 cannot open it. Rebuild it with: scripts/build-all.sh --route"; exit 1
fi
cp board-rules.json fan-controller.kicad_pro      # the router rewrites rules to suit itself; judge against ours
kicad-cli pcb drc --severity-all --schematic-parity --refill-zones "$@" --format json -o "$RPT/drc.json" fan-controller.kicad_pcb >/dev/null
jq -r '"DRC: \(.violations|length) violations, \(.unconnected_items|length) unconnected, \(.schematic_parity|length) schematic differences"' "$RPT/drc.json"
jq -r '(.violations+.unconnected_items+.schematic_parity)[]|[.severity,.type,(.items|map(.description)|join(" ; "))]|@tsv' "$RPT/drc.json" | cut -c1-190 | sort | head -${LINES_MAX:-25}
/usr/bin/python3 audit.py fan-controller.kicad_pcb
/usr/bin/python3 copper_check.py fan-controller.kicad_pcb "$RPT/copper-check.json"      # second opinion, not using KiCad's rule checker
jq -e '(.violations+.unconnected_items+.schematic_parity)|length==0' "$RPT/drc.json" >/dev/null
