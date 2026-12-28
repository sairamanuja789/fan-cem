# Phase 1: engineering environment setup

You are setting up Phase 1 of my BLDC ceiling fan project: install, configure and
verify a lightweight PCB and 3D CAD environment. Set up tools only. Do not design
the fan controller and do not build an orchestration layer.

## Context

- Agent: Codex CLI with GPT-6.3 Astra. Everything runs locally.
- Machine: Ubuntu 26.04 x86_64, 16 GB RAM (often only about 6 GB free), system Python 3.14.
- Project root: `/home/sai/Desktop/cem/bldc-fan-engineering`. Write project files only here.
- Tools may also install under `~/.local`, `~/.cargo` and `~/.rustup`.

## Rules

- Follow each project's official documentation. Do not invent commands or flags.
- Download remote install scripts to a file and read them before running them.
  Verify checksums where they are published.
- **Admin rights:** never run `sudo` yourself. Put every privileged command in
  `scripts/setup-system.sh`, finish everything that does not need it, then stop and
  ask me to run that script. Continue once I confirm.
- Prefer prebuilt binaries. If you must compile, use at most 4 parallel jobs.
- Keep at least 8 GB of disk free. Stop and tell me if an install would go below that.
- Leave no background services running that I did not ask for.
- Do not overwrite existing projects, push to a remote, or use paid services.
- Never invent results. If a test fails or is skipped, record it with the actual output.

## Step 1: Audit

Record in `reports/environment-audit.md`: distribution, kernel, CPU (physical and
logical cores), RAM and swap (total and available), free disk, GPU and driver, and the
version or absence of every tool below. Reuse compatible versions already installed.

## Step 2: System packages (through `scripts/setup-system.sh`)

- Build tools: `build-essential cmake ninja-build pkg-config curl jq git zstd time`
- `ngspice`
- KiCad 10.0.x from the official PPA `ppa:kicad/kicad-10.0-releases`. Ubuntu's own
  repository only has KiCad 9. Do not use Flatpak: its sandbox gets in the way of
  `kicad-cli` automation.
  - Packages: `kicad kicad-symbols kicad-footprints kicad-packages3d kicad-demos`
  - The 3D models take about 3.3 GB. Do not install `kicad-dbg` or the language docs.
- STM32 toolchain: `gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi openocd`

## Step 3: User-level tools

| Tool | How |
|---|---|
| Rust | rustup, stable, minimal profile plus clippy and rustfmt |
| Python 3.12 | `uv`, pinned. Do not use system Python 3.14 for CAD packages |
| build123d | Its own uv environment in `tools/venvs/cad`, version pinned |
| Diode PCB (`pcb`) | Official release binary, checksum verified |
| KiCadRoutingTools | Pinned release tag in `tools/`, own uv environment, prebuilt router |
| Backplane (optional) | Evaluate last, using the criteria below |

**Backplane passes only if** all of these hold; otherwise record why and leave it out:
1. The release installs without admin rights and its checksum matches.
2. Its hub starts and stops cleanly, and nothing keeps running afterwards.
3. Its MCP server lists its tools, and one read-only call on a KiCad board returns a
   valid result.
4. Usage statistics are turned off.

No other tool may depend on Backplane.

KiCad's command line also needs default library tables. If they are missing, copy
`fp-lib-table` and `sym-lib-table` from `/usr/share/kicad/template/` to
`~/.config/kicad/10.0/`. Never replace existing ones.

## Step 4: Smoke tests (`scripts/verify.sh`)

Run every test under `/usr/bin/time -v`. Record elapsed time and maximum resident
memory from its output.

| Tool | Test | Pass condition |
|---|---|---|
| Rust | Build and run a small `--release` program | Expected output |
| KiCad | On a `kicad-demos` board: DRC as JSON, then STEP export | Report parses; STEP contains component models, not only the bare board. Exit code 2 is acceptable only when the cause is VRML-only parts; report how many were skipped |
| Diode PCB | Build an LED circuit and generate its layout | `kicad-cli` opens the generated board |
| build123d | 60 x 40 x 3 mm plate with four 3.2 mm holes; export STEP and STL | Valid solid; re-imported STEP matches the analytical volume and bounding box within 0.1% |
| ngspice | 12 V across 1 kohm + 2 kohm divider, batch mode | Output is 8.000 V within 0.1% |
| KiCadRoutingTools | Route a small unrouted board | `kicad-cli pcb drc --refill-zones` reports 0 unconnected items, and no violations beyond those on the unrouted input. The refill matters: the router saves zones unfilled |
| STM32 toolchain | Compile a minimal Cortex-M4F program | `readelf` shows an ARM ELF with the hard-float ABI |
| Backplane | The criteria above | All four hold |

A demo board may contain DRC violations of its own. Report them; the KiCad test checks
that DRC runs, not that the demo is clean.

## Step 5: Reproducibility

Create the following. Scripts must be safe to run repeatedly.

- `README.md`, `AGENTS.md`
- `scripts/setup-system.sh`, `scripts/setup.sh`, `scripts/verify.sh`
- `tools/versions.json`: exact versions, sources and install methods
- `reports/environment-audit.md`, `reports/installation-report.md`
- `reports/smoke-test-results.md` and `reports/smoke-test-results.json`

Project folders: `tools/ scripts/ benchmarks/ electronics/ mechanical/ firmware/
simulation/ manufacturing/ validation/ documentation/ reports/`. Run `git init` if
needed; ignore environments, downloads and generated test output.

## Stop here

Phase 1 ends when `scripts/verify.sh` has run and the reports are written. Finish with:

1. A table: Tool | Version | Installed | Functional test | Time | Peak RAM | Issues
2. Disk space used and disk space left
3. Remaining blockers
4. Whether Phase 2 can start, and why
