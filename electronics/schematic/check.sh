#!/usr/bin/env bash
# Rebuild the schematic, run ERC, and compare KiCad's netlist with the intended nets.
set -euo pipefail
cd "$(dirname "$0")"; OUT=${OUT:-../../reports/gate-3}; mkdir -p "$OUT"
python3 make_symbols.py; python3 build_schematic.py; python3 ../pcb/make_footprints.py >/dev/null
S=../pcb/fan-controller.kicad_sch
kicad-cli sch erc --severity-all --format json -o "$OUT/erc.json" $S >/dev/null
jq -r '[.sheets[].violations[]]|"ERC: \(length) violations"' "$OUT/erc.json"
jq -r '.sheets[]|.path as $p|.violations[]|[$p,.severity,.type,(.items|map(.description)|join(" ; "))]|@tsv' "$OUT/erc.json" | cut -c1-200
kicad-cli sch export netlist --format kicadsexpr -o "$OUT/fan-controller.net" $S >/dev/null
python3 compare_nets.py "$OUT/fan-controller.net"
jq -e '[.sheets[].violations[]]|length==0' "$OUT/erc.json" >/dev/null
