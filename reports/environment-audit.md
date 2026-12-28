# Environment audit

Taken on 2026-12-28, before anything was installed.

| Item | Value |
|---|---|
| OS | Ubuntu 26.04.1 LTS, kernel 7.0.0-48, x86_64, GNOME |
| CPU | Intel Core i5-12450H: 8 physical cores, 12 logical |
| RAM | 14 GiB usable, 5.7 GiB available at the time |
| Swap | 11 GiB (4 GiB file, 7.4 GiB zram) |
| Disk | 127 GB, 22 GB free |
| GPU | Intel UHD (Alder Lake) and NVIDIA RTX 3050 6 GB Laptop |
| NVIDIA driver in use | nouveau (open source); `nvidia-smi` not installed |
| Admin rights | `sudo` needs a password |

**Already present:** git 2.53.0, gcc/g++ 15.2.0, Python 3.14.4, uv 0.14.0, Node 22.22.1,
curl, jq, Docker 29.1.3, Codex CLI 0.178.0, Claude Code 2.1.358.

**Missing:** Rust, CMake, Ninja, pkg-config, KiCad, ngspice, Diode PCB, build123d,
KiCadRoutingTools, Backplane, the ARM toolchain, OpenOCD, FreeCAD, Blender.

Ubuntu 26.04 offers only KiCad 9.0.8, so KiCad 10 comes from the official KiCad PPA.
