#!/usr/bin/env bash
# Privileged part of the setup: apt packages only. Safe to run repeatedly.
# Usage: sudo scripts/setup-system.sh
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
export DEBIAN_FRONTEND=noninteractive

[ "$(id -u)" -eq 0 ] || { echo "Run with: sudo $0" >&2; exit 1; }

avail_gb=$(df --output=avail -BG / | tail -1 | tr -dc 0-9)
[ "$avail_gb" -ge 14 ] || command -v kicad-cli >/dev/null || {
  echo "Only ${avail_gb} GB free on /; need 14 GB so that 8 GB stays free." >&2; exit 1; }

command -v add-apt-repository >/dev/null || { apt-get update; apt-get install -y software-properties-common; }
grep -rqs 'kicad/kicad-10.0-releases' /etc/apt/sources.list.d/ ||
  add-apt-repository -y ppa:kicad/kicad-10.0-releases
apt-get update

# No recommends: they pull in docs and C++ libraries for ARM that are not needed.
apt-get install -y --no-install-recommends \
  build-essential cmake ninja-build pkg-config curl jq git zstd time ca-certificates \
  ngspice \
  kicad kicad-symbols kicad-footprints kicad-packages3d kicad-demos \
  gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi openocd

echo "SYSTEM SETUP OK"
