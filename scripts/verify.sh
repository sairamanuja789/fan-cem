#!/usr/bin/env bash
# Functional smoke tests. Writes reports/smoke-test-results.{json,md}.
# Tests run one at a time so that times and memory figures are not distorted.
# Usage: scripts/verify.sh            all tests
#        scripts/verify.sh --one NAME  one test, no report
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SMOKE="$ROOT/validation/smoke"
OUT="$SMOKE/out"
CAD="$ROOT/tools/venvs/cad/bin/python"
KRT="$ROOT/tools/KiCadRoutingTools"
KRT_PY="$ROOT/tools/venvs/routing/bin/python"
DEMOS=/usr/share/kicad/demos
BP_HUB="$HOME/.local/share/backplane/builds/v0.17.3/backplane-hub"
export PATH="$HOME/.cargo/bin:$HOME/.local/bin:$PATH"
TESTS="rust kicad diode_pcb build123d ngspice kicad_routing_tools stm32_toolchain backplane_hub"

# Each test runs in its own empty folder. Its last output line becomes the report detail.
t_rust() {
  cargo build --release --quiet --manifest-path "$SMOKE/rust/Cargo.toml" --target-dir "$PWD/target" || return 1
  local got; got=$(./target/release/smoke); echo "$got"
  [ "$got" = "sum=5000050000" ]
}

t_kicad() {
  local b=$DEMOS/pic_programmer/pic_programmer.kicad_pcb full bare v u rc vrml
  kicad-cli pcb drc --format json --severity-all --refill-zones -o drc.json "$b" || return 1
  v=$(jq '.violations|length' drc.json) && u=$(jq '.unconnected_items|length' drc.json) || return 1
  # KiCad returns 2 but still writes the file when a part only has a VRML model, as two
  # parts of this demo do. Accept that case alone; any other error fails the test.
  kicad-cli pcb export step --subst-models -o full.step "$b" > step.log 2>&1; rc=$?
  cat step.log; vrml=$(grep -c 'Cannot use VRML models' step.log)
  [ "$rc" = 0 ] || { [ "$rc" = 2 ] && [ "$vrml" -gt 0 ] && ! grep -v VRML step.log | grep -qiE 'error|cannot|could not|fail'; } || return 1
  kicad-cli pcb export step --board-only -o bare.step "$b" || return 1
  full=$(grep -c MANIFOLD_SOLID_BREP full.step); bare=$(grep -c MANIFOLD_SOLID_BREP bare.step)
  echo "DRC: $v violations, $u unconnected (demo's own); STEP: $full solids with parts, $bare without, $vrml VRML-only parts skipped"
  [ "$full" -gt "$bare" ]
}

t_diode_pcb() {
  cp "$SMOKE/blinky.zen" . && pcb build blinky.zen && pcb layout --no-open blinky.zen || return 1
  local b=layout/blinky/blinky.kicad_pcb fps u
  kicad-cli pcb drc --format json --severity-all -o drc.json "$b" || return 1
  fps=$(grep -c '(footprint ' "$b"); u=$(jq '.unconnected_items|length' drc.json)
  echo "KiCad opened the layout: $fps parts, $u connection to route (expected 2 and 1; no board outline yet)"
  [ "$fps" = 2 ] && [ "$u" = 1 ]
}

t_build123d() { "$CAD" "$SMOKE/plate.py" "$PWD"; }

t_ngspice() {
  ngspice -b "$SMOKE/divider.cir" > sim.log 2>&1; cat sim.log
  local v; v=$(awk '/^v\(out\)/{print $3}' sim.log)
  awk -v v="$v" 'BEGIN{ if (v=="") exit 1; e=(v-8)/8; if(e<0)e=-e; printf "v(out)=%.6f V, calculated 8.000000 V\n",v; exit !(e<0.001)}'
}

t_kicad_routing_tools() {
  /usr/bin/python3 "$SMOKE/unroute.py" $DEMOS/ecc83/ecc83-pp.kicad_pcb in.kicad_pcb || return 1
  "$KRT_PY" "$KRT/py_router/autoroute.py" in.kicad_pcb out.kicad_pcb > route.log 2>&1 || { tail -5 route.log; return 1; }
  # The router saves zones unfilled, so KiCad must refill them before it checks connections.
  local f
  for f in in out; do
    kicad-cli pcb drc --refill-zones --format json --severity-all -o $f.json $f.kicad_pcb >/dev/null || return 1
  done
  local u0 u1 new
  u0=$(jq '.unconnected_items|length' in.json); u1=$(jq '.unconnected_items|length' out.json)
  # Violation types whose count went up compared with the unrouted board
  new=$(jq -n --slurpfile a in.json --slurpfile b out.json '
    def n: [.violations[].type] | group_by(.) | map({key: .[0], value: length}) | from_entries;
    ($a[0]|n) as $x | ($b[0]|n) | to_entries | map(select(.value > ($x[.key] // 0))) | length') || return 1
  echo "KiCad check: $u0 unconnected before, $u1 after; $new violation types increased"
  [ "$u0" -gt 0 ] && [ "$u1" = 0 ] && [ "$new" = 0 ]
}

t_stm32_toolchain() {
  arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard -O2 -Wall \
    --specs=nano.specs --specs=nosys.specs "$SMOKE/arm/main.c" -lm -o main.elf || return 1
  arm-none-eabi-readelf -h main.elf | grep -q 'Machine: *ARM' || return 1
  arm-none-eabi-readelf -h main.elf | grep -q 'hard-float ABI' || return 1
  openocd -f interface/stlink.cfg -f target/stm32g4x.cfg -c shutdown || return 1
  echo "Cortex-M4F ELF with hard-float ABI; OpenOCD loads its ST-Link and STM32G4 scripts (no hardware used)"
}

t_backplane_hub() {
  [ -x "$BP_HUB" ] || { echo "not installed (optional)"; return 77; }
  local port=3897 home code=000 pid i
  # A temporary home: onboarding is never completed there, so no usage statistics are sent.
  home=$(mktemp -d); trap 'kill "$pid" 2>/dev/null; rm -rf "$home"' RETURN
  curl -s -m1 -o /dev/null "http://127.0.0.1:$port/" && { echo "port $port is in use"; return 1; }
  BACKPLANE_NO_UPDATE=1 "$BP_HUB" --home "$home" --port $port --host 127.0.0.1 --no-tailscale \
    --foreground --headless --no-tray > hub.log 2>&1 &
  pid=$!
  for i in $(seq 40); do
    code=$(curl -s -m1 -o /dev/null -w '%{http_code}' "http://127.0.0.1:$port/")
    [ "$code" = 200 ] && break; sleep 0.25
  done
  kill -TERM "$pid"; wait "$pid" 2>/dev/null
  sleep 0.5; ! pgrep -f "$home" >/dev/null || { echo "a hub process is still running"; return 1; }
  echo "hub answered HTTP $code on localhost and stopped cleanly; MCP not covered by this test"
  [ "$code" = 200 ]
}

if [ "${1:-}" = "--one" ]; then
  case " $TESTS " in *" ${2:-} "*) ;; *) echo "Unknown test. Choose from: $TESTS" >&2; exit 2 ;; esac
  "t_$2"; exit $?
fi

mkdir -p "$OUT" "$ROOT/reports"
: > "$OUT/results.jsonl"
fails=0
for t in $TESTS; do
  d="$OUT/$t"; rm -rf "$d"; mkdir -p "$d"
  (cd "$d" && /usr/bin/time -v -o time.txt timeout 120 "$ROOT/scripts/verify.sh" --one "$t" > test.log 2>&1)
  rc=$?
  case $rc in 0) s=pass ;; 77) s=skipped ;; *) s=fail; fails=$((fails + 1)) ;; esac
  secs=$(awk -F'): ' '/Elapsed/{n=split($2,a,":"); s=0; for(i=1;i<=n;i++) s=s*60+a[i]; print s}' "$d/time.txt")
  mb=$(awk '/Maximum resident/{printf "%.0f", $NF/1024}' "$d/time.txt")
  detail=$(grep -v '^$' "$d/test.log" | tail -1)
  jq -nc --arg t "$t" --arg s "$s" --argjson sec "${secs:-null}" --argjson mb "${mb:-null}" --arg d "$detail" \
    '{test:$t,status:$s,seconds:$sec,peak_rss_mb:$mb,detail:$d}' >> "$OUT/results.jsonl"
  printf '%-22s %-8s %7ss %6s MB  %s\n' "$t" "$s" "$secs" "$mb" "$detail"
done

jq -s --arg date "$(date -Iseconds)" '{generated:$date,method:"/usr/bin/time -v, one run each, sequential; peak_rss_mb is the largest single process",results:.}' \
  "$OUT/results.jsonl" > "$ROOT/reports/smoke-test-results.json"
{
  echo "# Smoke test results"
  echo
  echo "Generated by \`scripts/verify.sh\` on $(date '+%Y-%m-%d %H:%M'). One run per test, one at a time, measured with \`/usr/bin/time -v\`. Peak RAM is the largest single process."
  echo
  echo "| Test | Result | Time (s) | Peak RAM (MB) | Detail |"
  echo "|---|---|---|---|---|"
  jq -r '"| \(.test) | \(.status) | \(.seconds) | \(.peak_rss_mb) | \(.detail | gsub("\\|"; "/")) |"' "$OUT/results.jsonl"
  echo
  echo "Full logs and generated files: \`validation/smoke/out/<test>/\` (not tracked by git)."
} > "$ROOT/reports/smoke-test-results.md"
echo; [ "$fails" -eq 0 ] && echo "ALL TESTS PASSED" || { echo "$fails FAILED"; exit 1; }
