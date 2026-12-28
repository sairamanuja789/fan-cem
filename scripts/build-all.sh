#!/usr/bin/env bash
# Rebuild the whole design from its parameter files and run every check. Stops at the first stage that fails.
# usage: scripts/build-all.sh [--route]     --route also places and routes the board again (otherwise the saved board is checked)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
W=${W:-$(mktemp -d)}; mkdir -p "$W/log" "$W/view"; CAD=$PWD/tools/venvs/cad/bin/python; THREE=$PWD/tools/downloads/three/package; T0=$SECONDS
[ -x "$CAD" ] && [ -f "$THREE/build/three.module.min.js" ] || { echo "Run scripts/setup.sh first" >&2; exit 1; }
[ "$(df --output=avail -BG . | tail -1 | tr -dc 0-9)" -ge 5 ] || { echo "Less than 5 GB of disk space left; stopping" >&2; exit 1; }
declare -A PIDS=()
start() { local n=$1; shift; ( "$@" ) > "$W/log/$n.log" 2>&1 & PIDS[$n]=$!; }
finish() {
  local bad=0 n
  for n in "${!PIDS[@]}"; do
    if wait "${PIDS[$n]}"; then echo "  ok    $n"; else echo "  FAIL  $n"; tail -20 "$W/log/$n.log"; bad=1; fi
  done
  PIDS=(); [ $bad -eq 0 ] || { echo "Stopped. Logs: $W/log" >&2; exit 1; }
}
stage() { printf '%4ds  %s\n' $((SECONDS - T0)) "$*"; }
in_dir() { local d=$1; shift; cd "$d"; "$@"; }
export_board() { kicad-cli pcb export "$1" --subst-models --no-dnp --user-origin 100x100mm "${@:3}" -f -o "$2" electronics/pcb/fan-controller.kicad_pcb; }

stage "Numbers: blades, motor, driver"
start design python3 architecture/design_model.py; finish
stage "Circuit: schematic, electrical rules, netlist, simulation"
start circuit electronics/schematic/check.sh; start simulation python3 electronics/simulation/simulate.py; finish
if [ "${1:-}" = --route ]; then stage "Board: place, route, check"; start board env W="$W" electronics/pcb/route.sh
else stage "Board: check the saved board"; start board electronics/pcb/check.sh; fi
finish
stage "Board models and manufacturing files"          # never more than two KiCad jobs at once
start board-step export_board step mechanical/pcb-model/fan-controller.step; start board-glb export_board glb "$W/view/board-light.glb" --include-silkscreen --include-soldermask; finish
start manufacturing manufacturing/export.sh; finish
start ratings python3 electronics/components/derating.py; finish
stage "3D parts and assemblies"
for j in assembly exploded stl "mesh $W/view"; do start "cad-${j%% *}" in_dir mechanical "$CAD" export_cad.py $j; done; finish
stage "Fit checks"
start fit in_dir mechanical "$CAD" verify_fan.py; start dxf in_dir mechanical "$CAD" export_cad.py dxf; finish
stage "Drawings, 3D viewer, pictures"
pictures() { python3 mechanical/viewer/make_viewer.py "$W/view" "$THREE"; mechanical/viewer/render.sh "$W/view/shots" hero hub side top explode section open; }
start drawings mechanical/make_drawings.sh "$W/dwg"; start pictures pictures; finish
stage "Reports"
start reports python3 validation/collect.py; finish; start requirements scripts/check-gate1.sh; finish
stage "Done. Results: reports/results.md"
