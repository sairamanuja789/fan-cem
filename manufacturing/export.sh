#!/usr/bin/env bash
# Prototype manufacturing files from the checked board, then an independent cross-check of what was written.
set -euo pipefail
cd "$(dirname "$0")"; B=../electronics/pcb/fan-controller.kicad_pcb; S=../electronics/pcb/fan-controller.kicad_sch
rm -f gerbers/* drill/*
kicad-cli pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --no-protel-ext -o gerbers/ $B >/dev/null
# KiCad names the inner layers after our labels (GND, PWR); board makers and Backplane look for the standard names
for n in GND:In1 PWR:In2; do
  mv "gerbers/fan-controller-${n%:*}_Cu.gbr" "gerbers/fan-controller-${n#*:}_Cu.gbr"
  sed -i "s/fan-controller-${n%:*}_Cu\.gbr/fan-controller-${n#*:}_Cu.gbr/" gerbers/fan-controller-job.gbrjob
done
kicad-cli pcb export drill --format excellon --excellon-units mm --excellon-separate-th --generate-map --map-format pdf -o drill/ $B >/dev/null
cp drill/*.drl gerbers/   # one complete set in one folder: board makers and Backplane read artwork and holes together
kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp -o assembly/pick-and-place.csv $B >/dev/null
kicad-cli pcb export ipc2581 -o assembly/fan-controller-ipc2581.xml $B >/dev/null 2>&1 || echo "IPC-2581 export not available"
kicad-cli sch export bom --fields 'Reference,Value,MPN,Manufacturer,Description,Footprint,${QUANTITY},${DNP}' --labels 'Refs,Value,MPN,Manufacturer,Description,Footprint,Qty,DNP' --group-by MPN,Value --sort-field Reference --exclude-dnp -o bom/bom.csv $S >/dev/null
kicad-cli sch export pdf -o assembly/schematic.pdf $S >/dev/null
for side in F B; do
  m=""; [ $side = B ] && m="--mirror"
  kicad-cli pcb export pdf --mode-single $m --layers $side.Fab,$side.Mask,$side.SilkS,$side.CrtYd,Edge.Cuts --black-and-white -o assembly/assembly-drawing-$side.pdf $B >/dev/null
done
/usr/bin/python3 crosscheck.py
