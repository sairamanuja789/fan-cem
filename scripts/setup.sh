#!/usr/bin/env bash
# User-level tools, pinned and checksum-verified. No admin rights. Safe to run repeatedly.
# Privileged packages (KiCad, ngspice, cmake, ARM toolchain) are in setup-system.sh.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN="$HOME/.local/bin"
DL="$ROOT/tools/downloads"
export UV_CONCURRENT_BUILDS=2 CARGO_BUILD_JOBS=4

RUST_VERSION=1.101.0
RUSTUP_VERSION=1.29.4
RUSTUP_SHA=dd881cd289f588cae10e098b675fe77e2dc66cba7246a2ef2381f33a0f363c13
PYTHON_VERSION=3.12
BUILD123D_VERSION=0.15.0
PCB_LAUNCHER=v0.2.8
PCB_SHA=5ace234210287604a44d2757dce32c884aa9749257437b70a14af8ce939cefc8
THREE_VERSION=0.170.0
THREE_SHA=4a608a355dcaba72e0e5383cdc814303f5b6060b43c238cdf6932dceb699238d
KRT_TAG=v0.25.2
KRT_SHA=61bcba22a86e1097de4a0ab1b33679a4eef2911efb2fd242b66461e41908d656

[ "$(uname -sm)" = "Linux x86_64" ] || { echo "Only Linux x86_64 is supported" >&2; exit 1; }
avail_gb=$(df --output=avail -BG "$ROOT" | tail -1 | tr -dc 0-9)
[ "$avail_gb" -ge 8 ] || { echo "Only ${avail_gb} GB free; stopping." >&2; exit 1; }
mkdir -p "$BIN" "$DL" "$ROOT/tools/venvs"

step() { printf '\n== %s\n' "$*"; }
# fetch URL SHA256 DEST: reuse DEST if it already matches, else download and verify
fetch() {
  if [ -f "$3" ] && echo "$2  $3" | sha256sum -c --status; then return; fi
  curl --proto '=https' --tlsv1.2 -fsSL "$1" -o "$3.part"
  echo "$2  $3.part" | sha256sum -c --status || { rm -f "$3.part"; echo "Checksum mismatch: $1" >&2; exit 1; }
  mv "$3.part" "$3"
}

step "Rust $RUST_VERSION"
if [ ! -x "$HOME/.cargo/bin/rustup" ]; then
  fetch "https://static.rust-lang.org/rustup/archive/$RUSTUP_VERSION/x86_64-unknown-linux-gnu/rustup-init" "$RUSTUP_SHA" "$DL/rustup-init"
  chmod +x "$DL/rustup-init"
  "$DL/rustup-init" -y --profile minimal --default-toolchain "$RUST_VERSION" -c clippy -c rustfmt
fi
"$HOME/.cargo/bin/rustup" toolchain install "$RUST_VERSION" --profile minimal -c clippy -c rustfmt --no-self-update
"$HOME/.cargo/bin/rustc" "+$RUST_VERSION" --version

step "uv and Python $PYTHON_VERSION"
command -v uv >/dev/null || { echo "uv is missing: see https://docs.astral.sh/uv/" >&2; exit 1; }
uv python install "$PYTHON_VERSION"

step "build123d $BUILD123D_VERSION"
CAD="$ROOT/tools/venvs/cad"
[ -x "$CAD/bin/python" ] || uv venv --python "$PYTHON_VERSION" "$CAD"
if [ -f "$ROOT/tools/cad-requirements.lock" ]; then
  uv pip sync --python "$CAD/bin/python" "$ROOT/tools/cad-requirements.lock"
else
  uv pip install --python "$CAD/bin/python" "build123d==$BUILD123D_VERSION"
  uv pip freeze --python "$CAD/bin/python" > "$ROOT/tools/cad-requirements.lock"
fi
"$CAD/bin/python" -c 'import build123d; from importlib.metadata import version; print("build123d", version("build123d"))'

step "Diode PCB launcher $PCB_LAUNCHER"
# The official installer also registers a URL handler; that part is skipped here.
fetch "https://pcb.api.diode.computer/pcb/pcb/$PCB_LAUNCHER/pcb-x86_64-unknown-linux-musl" "$PCB_SHA" "$DL/pcb-$PCB_LAUNCHER"
install -m 755 "$DL/pcb-$PCB_LAUNCHER" "$BIN/pcb"
"$BIN/pcb" --version

step "KiCadRoutingTools $KRT_TAG"
# Kept in a hidden folder with a link to it, so that Backplane does not offer the tool's sample boards as this project's own.
KRT="$ROOT/tools/KiCadRoutingTools"; KRT_REAL="$ROOT/tools/.KiCadRoutingTools"
if [ -d "$KRT" ] && [ ! -L "$KRT" ] && [ ! -e "$KRT_REAL" ]; then mv "$KRT" "$KRT_REAL"; fi
if [ ! -d "$KRT_REAL/.git" ]; then
  git clone -q --depth 1 --branch "$KRT_TAG" --filter=blob:none https://github.com/drandyhaas/KiCadRoutingTools.git "$KRT_REAL"
fi
[ -e "$KRT" ] || ln -s .KiCadRoutingTools "$KRT"
git -C "$KRT" describe --tags --exact-match
KRTV="$ROOT/tools/venvs/routing"
[ -x "$KRTV/bin/python" ] || uv venv --python "$PYTHON_VERSION" "$KRTV"
if [ -f "$ROOT/tools/routing-requirements.lock" ]; then
  uv pip sync --python "$KRTV/bin/python" "$ROOT/tools/routing-requirements.lock"
else
  uv pip install --python "$KRTV/bin/python" -r "$KRT/requirements.txt"
  uv pip freeze --python "$KRTV/bin/python" > "$ROOT/tools/routing-requirements.lock"
fi
fetch "https://github.com/drandyhaas/KiCadRoutingTools/releases/download/$KRT_TAG/grid_router-linux-x86_64.so" "$KRT_SHA" "$DL/grid_router-$KRT_TAG.so"
(cd "$KRT" && "$KRTV/bin/python" build_router.py --tag "$KRT_TAG")
installed=$(find "$KRT/rust_router" -maxdepth 1 -name 'grid_router*.so' | head -1)
cmp "$DL/grid_router-$KRT_TAG.so" "$installed" && echo "router binary matches the published checksum"

step "three.js $THREE_VERSION (3D viewer page)"
fetch "https://registry.npmjs.org/three/-/three-$THREE_VERSION.tgz" "$THREE_SHA" "$DL/three-$THREE_VERSION.tgz"
mkdir -p "$DL/three" && tar -xzf "$DL/three-$THREE_VERSION.tgz" -C "$DL/three" package/LICENSE package/build/three.module.min.js package/examples/jsm/{utils/BufferGeometryUtils,controls/OrbitControls,loaders/GLTFLoader,environments/RoomEnvironment}.js
ls "$DL/three/package/build"

step "KiCad default library tables"
# Without these, kicad-cli warns that every footprint library is missing. Existing tables are kept.
KCFG="$HOME/.config/kicad/10.0"
mkdir -p "$KCFG"
for t in fp-lib-table sym-lib-table; do
  if [ -f "$KCFG/$t" ]; then echo "$t: kept"
  elif [ -f "/usr/share/kicad/template/$t" ]; then cp "/usr/share/kicad/template/$t" "$KCFG/$t"; echo "$t: added"
  else echo "$t: KiCad is not installed yet; run setup.sh again afterwards"; fi
done

step "System packages (setup-system.sh)"
missing=0
for t in kicad-cli ngspice cmake ninja pkg-config arm-none-eabi-gcc openocd; do
  command -v "$t" >/dev/null || { echo "missing: $t"; missing=1; }
done
[ "$missing" -eq 0 ] && echo "all present" || echo "Run: sudo scripts/setup-system.sh"
echo "USER SETUP DONE"
