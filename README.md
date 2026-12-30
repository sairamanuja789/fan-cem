# BLDC ceiling fan: computer-only test design

An original 1200 mm smart ceiling fan with a brushless motor, designed on the computer: circuit, circuit board,
3D parts and manufacturing files. **Do not build, power or hang it.** Nothing has been tested on real hardware,
the motor is an assumed one, and firmware is left out on purpose.

![The fan](mechanical/renders/hero.png)

## Start here

| To see | Open |
|---|---|
| The whole project in plain words: what, how, results, risks | [documentation/project-overview.md](documentation/project-overview.md) |
| How it was built, step by step, and the tech stack with reasons | [documentation/technical-implementation.md](documentation/technical-implementation.md) |
| What was built and what the checks say | [reports/results.md](reports/results.md) |
| The fan in 3D, in a browser (works offline) | [mechanical/fan-3d-viewer.html](mechanical/fan-3d-viewer.html) |
| Dimensioned drawings | [mechanical/drawings/fan-drawings.pdf](mechanical/drawings/fan-drawings.pdf) |
| The circuit | [manufacturing/assembly/schematic.pdf](manufacturing/assembly/schematic.pdf) |
| The circuit board, in KiCad 10 | [electronics/pcb/fan-controller.kicad_pro](electronics/pcb/fan-controller.kicad_pro) |
| The 3D model, in any CAD program | [mechanical/assemblies/fan-assembly.step](mechanical/assemblies/fan-assembly.step) |
| How it works and why | [architecture/ARCHITECTURE.md](architecture/ARCHITECTURE.md) |

## See it in Backplane

Open the project `bldc-fan-engineering` in Backplane. The buttons beside the conversation show:

| Button | Shows |
|---|---|
| Schematic, Board, 3D | The circuit, the circuit board, and the board with its parts |
| Mech | The whole fan; pick the exploded view or a single part from the list |
| Gerbers | The manufacturing files, layer by layer |
| Files | Everything else. Drawings: `mechanical/drawings/fan-drawings.pdf` |

- **Look, but do not save in its KiCad.** Backplane's own KiCad (10.99) saves files that KiCad 10.0 and the scripts here
  cannot open. If it happens, `scripts/build-all.sh --route` rebuilds the board.
- **Do not press "Buy it".** The board is not approved for making. Settings > Ordering turns the button off.

## Commands

```bash
scripts/build-all.sh           # rebuild everything and run every check, about 2 minutes
scripts/build-all.sh --route   # the same, and place and route the board again
scripts/verify.sh              # test the installed tools
sudo scripts/setup-system.sh   # first-time setup: KiCad 10, ngspice, build tools
scripts/setup.sh               # first-time setup: everything that needs no admin rights
```

To change the design, edit a parameter file and rebuild:

| File | Controls |
|---|---|
| `architecture/design_model.py` | Blades, motor, speeds, board size |
| `mechanical/parameters.json` | Every other mechanical size |
| `electronics/schematic/build_schematic.py`, `electronics/components/parts.json` | Circuit and parts |
| `electronics/pcb/build_board.py`, `electronics/pcb/board-rules.json` | Placement and board rules |

## Folders

| Path | Contents |
|---|---|
| `requirements/`, `architecture/` | What the fan must do; the calculations and main choices |
| `electronics/`, `mechanical/` | Design sources and results |
| `manufacturing/` | Gerbers, drill, parts lists, placement, build notes |
| `validation/` | Risk review, test plan, results collector |
| `reports/` | Check results by stage, cost estimate, usage |
| `documentation/` | Brief and decision log |
| `firmware/` | Empty: out of scope |
