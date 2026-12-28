#!/usr/bin/env bash
# Pictures of the viewer page. usage: render.sh WORKDIR view...
set -euo pipefail
cd "$(dirname "$0")/.."; W=$1; shift; mkdir -p "$W" renders
shoot(){ google-chrome --headless=new --no-first-run --user-data-dir="$W/chrome-$1" --use-angle=swiftshader --enable-unsafe-swiftshader --hide-scrollbars --force-device-scale-factor=1.5 \
  --window-size=1280,987 --virtual-time-budget=25000 --screenshot="$W/$1.png" "file://$PWD/fan-3d-viewer.html#shot=$1" >/dev/null 2>&1
  python3 -c "
from PIL import Image; import sys
im=Image.open('$W/$1.png').convert('RGB'); w,h=im.size; im.crop((0,0,w,int(h*900/987))).save('renders/$1.png',optimize=True)"; }
export -f shoot; export W
printf '%s\n' "$@" | xargs -P3 -I{} bash -c 'shoot {}'
ls renders
