#!/usr/bin/env bash
# Three drawing sheets -> one PDF. Stops if any sheet fails. usage: make_drawings.sh WORKDIR
set -euo pipefail
cd "$(dirname "$0")"; W=$1; mkdir -p "$W" drawings; P=../tools/venvs/cad/bin/python
rm -f "$W"/{ga,pod,blade}.svg; pids=()
for s in ga pod blade; do $P drawings.py $s "$W" & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
{ echo '<!DOCTYPE html><meta charset="utf-8"><style>@page{size:420mm 297mm;margin:0}body{margin:0}svg{display:block;page-break-after:always}</style>'; cat "$W/ga.svg" "$W/pod.svg" "$W/blade.svg"; } > "$W/drawings.html"
rm -f drawings/fan-drawings.pdf
google-chrome --headless=new --no-first-run --user-data-dir="$W/chrome" --no-pdf-header-footer --print-to-pdf=drawings/fan-drawings.pdf "file://$W/drawings.html" >/dev/null 2>&1
pdfinfo drawings/fan-drawings.pdf | grep -E '^Pages: +3$'
