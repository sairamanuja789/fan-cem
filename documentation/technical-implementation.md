# Technical implementation: smart BLDC ceiling fan

How the fan was designed, step by step: what each stage takes in, what it does, what it produces and how it is checked.
It also lists the tech stack and why each part was chosen. For a short, non-technical summary, read the
[project overview](project-overview.md).

**Status.** This is a design on the computer only. Nothing has been built, powered or measured, the motor is an assumed one,
and there is no firmware. Every result here is calculated, simulated or checked by software.

## Contents

[Words used in this document](#words-used-in-this-document)

1. [The system in brief](#1-the-system-in-brief)
2. [How the design flows from start to finish](#2-how-the-design-flows-from-start-to-finish)
3. [Tech stack and why](#3-tech-stack-and-why)
4. [Implementation, step by step](#4-implementation-step-by-step)
5. [How the fan would run](#5-how-the-fan-would-run)
6. [The later work: lighter version and stronger simulation](#6-the-later-work-lighter-version-and-stronger-simulation)
7. [Rebuilding and changing the design](#7-rebuilding-and-changing-the-design)
8. [Known gaps](#8-known-gaps)

## Words used in this document

| Word | Meaning |
|---|---|
| BLDC motor | A brushless motor. It uses less power than an ordinary fan motor, but needs electronics to run it |
| Driver | The chip that feeds the motor the right current at the right moment |
| Controller | The small computer on the board. It handles Wi-Fi, the remote and the speed setting |
| Firmware | The program that runs on the controller. It has not been written |
| CMM | Cubic metres of air moved per minute |
| Schematic | The drawing that shows how the parts of a circuit connect |
| Netlist | The list of every connection in the circuit. A *net* is one connection |
| Routing | Drawing the copper tracks that join the parts on the board |
| Simulation | Trying something out on the computer instead of on a real object |
| CAD | Computer software for 3D design. STEP, STL and DXF are its common file types |
| Script | A small program that does a task the same way every time |

## 1. The system in brief

A 1200 mm, three-blade ceiling fan. A 24 V supply, bought in, feeds one round controller board. The board drives a three-phase
brushless motor without position sensors, and has Wi-Fi, Bluetooth and an infrared receiver.

```mermaid
flowchart LR
  PSU["24 V isolated supply (bought in)"] --> PROT["Input protection: fuse, reverse-polarity switch, surge clamp"]
  PROT --> VM["24 V rail"]
  VM --> BUCK["3.3 V converter"]
  BUCK --> MCU["Controller with Wi-Fi (ESP32-C3)"]
  VM --> DRV["Motor driver (MCF8315D)"]
  IR["Infrared receiver"] --> MCU
  NTC["Temperature sensor"] --> MCU
  MCU -->|"speed, on/off, settings"| DRV
  DRV -->|"speed pulse, fault"| MCU
  DRV -->|"three phases"| MOTOR["Outer-rotor motor"]
  MOTOR --> BLADES["Three blades"]
```

| Item | Design value |
|---|---|
| Top speed (boost) | 265 RPM, 0.81 N·m, 22.5 W at the shaft |
| Input | 24 V DC ±10%; 29 W DC at boost, equal to 35 W at the wall with an assumed supply |
| Motor | Outer rotor, 12 slots, 14 poles, assumed values |
| Board | 92 mm round, 4 layers, 52 fitted parts in 28 parts-list lines, 37 nets |
| Mass | 5.19 kg |

## 2. How the design flows from start to finish

The design is written as code, not drawn by hand. A few settings files hold the numbers, and scripts turn them into the circuit, the board, the
3D model and the reports. Each stage reads the previous stage's output, so nothing is copied by hand between tools.

```mermaid
flowchart TD
  A["Step 1: Set up and test the tools"] --> B["Step 2: Research and requirements"]
  B --> C["Step 3: Feasibility and power budget"]
  C --> D["Step 4: Blade screening"]
  D --> E["Step 5: Motor, driver and speeds"]
  E -->|"design numbers"| F["Step 6: Schematic"]
  E -->|"design numbers"| G["Step 7: Circuit simulation"]
  F -->|"list of connections"| H["Step 8: Board placement and routing"]
  H --> I["Step 9: Board checks"]
  I --> J["Step 10: Manufacturing files"]
  J --> K["Step 11: Part ratings"]
  G --> K
  I -->|"3D model of the board"| L["Step 12: Mechanical model"]
  E -->|"design numbers"| L
  L --> M["Step 13: Fit checks"]
  L --> N["Step 14: Drawings, viewer, pictures"]
  J --> O["Step 15: Results, cost and requirements"]
  K --> O
  M --> O
  O --> P["Step 16: Risk review and test plan"]
```

Steps 3 to 15 are rebuilt by one command, [build-all.sh](../scripts/build-all.sh). It stops at the first stage that fails, so a
later result can never rest on a broken earlier one. Steps 1, 2 and 16 are one-time or written work.

The project was managed in eight gates. The table shows how they match the steps.

| Gate | Content | Steps | State |
|---|---|---|---|
| 1 | Research and requirements | 2, 3 | Done |
| 2 | Blades, motor, architecture | 4, 5 | Done |
| 3 | Schematic and parts | 6, 7, 11 | Done |
| 4 | Board layout | 8, 9 | Done |
| 5 | Firmware | none | Left out on purpose |
| 6 | Mechanical design | 12, 13, 14 | Done |
| 7 | Manufacturing files | 10 | Drafted, not approved for making |
| 8 | Test plan and gaps | 15, 16 | Plan written, no tests run |

## 3. Tech stack and why

Reasons marked † are not in the project's [decision log](decision-log.md) or reports. They explain the choice from how the
tool is used here.

### In the product

| Function | Choice | Why this one | What was passed over |
|---|---|---|---|
| Motor driver | TI MCF8315D | Quiet sine-wave control (field-oriented control, FOC) is built in, so no motor-control firmware is needed. It handles 3.5 A peak and boost needs 1.62 A. The leaded package can be inspected | MCF8316D: runs cooler, but leadless; it is the fallback for a larger motor. STM32G4 with separate driver and transistors: full control, many more parts. Six-step drivers: simpler, but audible at fan speeds |
| Controller | ESP32-C3-WROOM-02 | Wi-Fi, Bluetooth LE and antenna in one tested module | RP2040 and STM32: need a separate Wi-Fi chip |
| Position sensing | None (sensorless) | No sensor or extra wires in the motor | Hall sensors: easier starting, more parts to fail |
| 3.3 V supply | TI LMR51430 converter | The motor driver's own 3.3 V output gives 170 mA, but Wi-Fi peaks need about 350 mA | The driver's built-in output |
| Reverse-polarity protection | DMP6050SSD, two transistors in parallel | Loses 0.13 V together with the fuse at normal load. A diode would lose more† | Series diode† |
| Surge protection | SMBJ26A clamp | Keeps the 24 V rail below the driver's 40 V limit | A higher-voltage clamp: lets a braking motor push the rail closer to 40 V |
| Remote control input | TSOP38238, 38 kHz | Common carrier frequency for infrared remotes† | Not recorded |
| Board | 4 layers | A full ground layer spreads the driver's heat and shortens noisy current loops | 2 layers: cheaper, but hotter and noisier |
| Blade arms | 5 mm aluminium | Stiff enough to keep blade vibration away from the running speeds, at a third of steel's weight | Steel |

### In the engineering work

| Tool | Version | Used for | Why this one |
|---|---|---|---|
| Python | 3.12 for CAD and routing; system 3.14 for the rest | Calculations, generators, checks, reports | One language across KiCad scripting, CAD and maths†. CAD packages get a pinned 3.12, not the newer system version |
| KiCad and `kicad-cli` | 10.0.9 | Schematic, board, rule checks, manufacturing files | Checks the circuit and compares it with the board, and all of it can run from scripts. Installed from KiCad's own package source, because Ubuntu had only version 9 and the Flatpak version gets in the way of scripting |
| KiCadRoutingTools | 0.25.2 | Routing the signal tracks | Works from the command line, directly on KiCad boards† |
| ngspice | 45.2 | Circuit simulation | Runs without a window and reads plain text files, so results can be checked by script† |
| build123d | 0.15.0 | 3D model, STEP, DXF and drawings | Models are Python code driven by the same settings files as the electronics, so a changed number updates everything† |
| three.js | 0.170.0 | 3D viewer page | Packs into one HTML file that works offline |
| Google Chrome, headless | not pinned | Drawings to PDF, pictures of the viewer | Turns the generated pages into files without extra software† |
| Bash and `jq` | system | Running the stages, reading check results | Simple, and already on the machine† |
| uv | 0.14.0 | Python environments | Each tool gets its own locked environment, so they cannot break each other |
| Git | 2.53.0 | Version history | Standard† |
| FreeCAD, Gmsh, CalculiX | 26.3.0, 4.15.2, 2.23 | Second geometry check, blade strength | They share none of our CAD code, so they give an independent answer |
| Blender | 5.2.6 | Studio pictures of the fan and the restyled concept | Realistic pictures; not used for engineering |

Also installed:

- **Diode PCB** was tried first for the circuit. It was dropped because it makes no KiCad schematic, so KiCad could not check the
  circuit or compare it with the board.
- **Rust and the ARM toolchain** were installed and tested, but no part of the current design uses them.
- **OpenFOAM**, for airflow simulation, is installed. No fan airflow simulation has been run.
- **Backplane** is an optional viewer. No script depends on it.

AI coding agents wrote the scripts and made most design choices within limits a person set. The decision log shows who decided what.

## 4. Implementation, step by step

### Step 1. Set up and test the tools

**In plain words:** Before designing anything, we installed the software and gave each tool a small job with a known answer, to be sure it could be trusted.

- **Files:** [setup-system.sh](../scripts/setup-system.sh), [setup.sh](../scripts/setup.sh), [verify.sh](../scripts/verify.sh)
- **What happens:**
  1. Record the computer's state before installing anything.
  2. Install system packages (KiCad, ngspice, build tools) with one script that needs admin rights.
  3. Install everything else without admin rights. Versions are fixed, and the main downloads are compared with published checksums.
  4. Run a small real task in each tool, such as routing a sample board or simulating a circuit with a known answer.
- **Result:** all eight tool tests pass. See the [smoke test results](../reports/smoke-test-results.md).
- **What we learned:** the router's own "no errors" message cannot be trusted, because it saves copper areas unfilled. On one
  sample, KiCad found 42 missing connections until the areas were refilled. Every later board check refills them first.

### Step 2. Research and requirements

**In plain words:** We looked at what other fans offer and what the law asks for, then wrote down exactly what our fan must do.

- **Files:** [competitors.json](../requirements/competitors.json), [requirements.json](../requirements/requirements.json),
  [build_requirements.py](../requirements/build_requirements.py)
- **What happens:**
  1. Collect makers' published figures for eight fans, with sources. Conflicts between a maker's own pages are kept as ranges.
  2. Review certification rules, patents and registered designs.
  3. Write 43 requirements. Each has a target, often a least acceptable value, a reason and a way to verify it.
  4. A script checks the file: no missing fields, no duplicate numbers, and no claimed evidence without a file behind it.
- **Evidence labels:** each requirement is marked `none`, `published`, `analytical`, `simulated`, `verified-software` or
  `measured`. The script refuses `measured`, because nothing has been.
- **Result:** the [requirements matrix](../reports/gate-1/requirements-matrix.md), checked by 13 automatic tests.

### Step 3. Feasibility and power budget

**In plain words:** We checked whether the goal was realistic, and worked out how much power each part of the fan may use.

- **File:** [airflow_model.py](../requirements/airflow_model.py)
- **Question:** is 250 CMM (cubic metres of air per minute) at 35 W realistic?
- **Method:** airflow rises with speed, and power with speed cubed, so power ÷ airflow³ stays about constant for one fan. That
  lets every competitor be compared at the same power.
- **Result:** fans as good as today's would deliver about 237 CMM at 35 W. Reaching 250 needs about 15% less power.
- **Power budget:** TI's measured figures for a similar supply turn 35 W at the wall into **29 W DC**. All later steps use that limit.

### Step 4. Blade screening

**In plain words:** We compared three blade shapes on the computer and kept the one that should move enough air at the slowest, quietest speed.

- **File:** [screening.py](../mechanical/blades/screening.py)
- **Why blades come first:** they set the speed and torque that the motor must deliver.
- **What happens:**
  1. Define three original blade shapes by width and angle at the root and tip.
  2. Split each blade into 60 strips. For each strip, find the air speed at which the blade's lift equals the push on the air
     (a standard method called blade element momentum theory), then add up thrust and torque.
  3. Find the speed at which each shape absorbs the same shaft power.
  4. Turn thrust into rated airflow with a factor fitted to the published fans. Repeat 4,000 times with random efficiencies,
     and give a range instead of one number.
  5. Estimate noise from a line fitted through makers' noise claims against speed.

| Concept | RPM | Airflow, CMM (likely range) | Noise estimate |
|---|---|---|---|
| A: straight sheet | 279 | 233 (219 to 249) | 51 dB |
| B: tapered airfoil | 298 | 248 (233 to 265) | 53 dB |
| **C: wide, slow airfoil (chosen)** | **265** | **250 (235 to 267)** | **50 dB** |

- **Why C:** it moves as much air as B at the lowest speed, so it should be the quietest.
- **Limit:** the method ranks shapes. It ignores the ceiling and the hub, and does not prove the airflow.

### Step 5. Motor, driver and speeds

**In plain words:** Knowing the blades, we worked out what the motor must deliver, how much current it needs and how hot its driver chip gets.

- **File:** [design_model.py](../architecture/design_model.py)
- **What happens:**
  1. Assume the motor's electrical values: 0.8 Ω resistance and 2.0 mH inductance in each of its three windings, and 9.8 V
     generated by its own spinning at top speed (back-EMF).
  2. Search for the shaft power at which motor, driver and electronics together use exactly 29 W. The answer is 22.5 W.
  3. Work out current, voltage, copper loss and driver loss at each of the seven speeds.
  4. Calculate driver temperature: 60 °C room + 1.41 W × 30.5 °C/W = 103 °C, against a limit of 115 °C.
  5. Check that a motor of this size could really be wound to give the assumed values. It needs about 54 turns of 0.62 mm wire
     per coil, filling 44% of the slot.
- **Speeds:** about 95, 118, 140, 168, 208 and 254 RPM, plus boost at 265. They were moved after a check showed speed 6 within 4%
  of a blade vibration rate.
- **Result:** `architecture/parameters.json`, which every later stage reads, and the [design basis](../reports/gate-2/design-basis.md).
  All 8 checks pass.

### Step 6. Schematic

**In plain words:** We drew the circuit: which parts are used and how they connect. Two separate checks confirm the wiring is what we meant.

- **Files:** [build_schematic.py](../electronics/schematic/build_schematic.py), [kisch.py](../electronics/schematic/kisch.py),
  [parts.json](../electronics/components/parts.json)
- **What happens:**
  1. The script places each part from the parts database and connects its pins to named nets.
  2. It writes a KiCad schematic: a top sheet plus power, motor, controller and input/output sheets.
  3. It also saves a separate list of the connections we intended.
  4. KiCad runs its electrical rule check and exports the netlist, the list of every connection it sees.
  5. A second script compares KiCad's netlist with the intended list.
- **Result:** 0 rule violations and 0 differences. [Open the schematic](../manufacturing/assembly/schematic.pdf).

What each sheet does:

| Sheet | Contents |
|---|---|
| Power | Input plug J1, 3 A slow fuse F1, reverse-polarity switch Q1, surge clamp D1, two 220 µF capacitors, and the 3.31 V converter U1 |
| Motor | Driver U2 with its support parts, and motor plug J2 |
| Controller | ESP32-C3 module U3, start-up resistors, status light D3, pairing button SW1, programming pads J3 |
| Input/output | Infrared receiver U4 with a supply filter, temperature sensor TH1 beside the driver, 14 test points, 3 mounting holes |

**A deliberate change from TI's advice:** TI suggests holding the driver's off pin low. R8 holds it high, so the motor is not
driven when the controller is missing or resetting.

### Step 7. Circuit simulation

**In plain words:** We tried the circuit on the computer, including things that go wrong, such as connecting the supply backwards.

- **File:** [simulate.py](../electronics/simulation/simulate.py)
- **What happens:** ngspice runs seven cases at the same time, using simplified part models:

| Case | Question | Result |
|---|---|---|
| Reversed supply | Is the 24 V rail protected? | Yes, no reverse voltage reaches it |
| Normal load | How much is lost in the fuse and switch? | 0.13 V |
| Plug-in | Will the fuse survive the rush of current? | Yes, it sees about 3% of the energy that would melt it |
| Surge, 500 V through 42 Ω | Does the rail stay under 40 V? | Yes, 27.2 V |
| Braking into a blocked supply | Does the rail stay under 40 V? | Yes, 31.8 V |
| Motor bridge at boost | Do the currents match step 5? | Yes, within 3% |
| Surge, 500 V through 2 Ω | What about a long outdoor cable? | **No, 44 V.** A recorded limit: use a short indoor cable |

- **Result:** 11 of 11 checks pass; the last case is reported as a limit and not counted. See the
  [simulation report](../reports/gate-3/simulation.md).
- **Not simulated:** the driver chip's own control, start-up, stall, radio noise and heat.

### Step 8. Board placement and routing

**In plain words:** We turned the circuit into a real board layout: where each part sits and how the copper joins them.

- **Files:** [build_board.py](../electronics/pcb/build_board.py), [route.sh](../electronics/pcb/route.sh),
  [pours.json](../electronics/pcb/pours.json), [tracks.json](../electronics/pcb/tracks.json)
- **What happens:**
  1. Read the netlist from step 6 and stop if any part has no position, or any position has no part.
  2. Place each part at its set position on the 92 mm disc. The infrared receiver, light and antenna face the room; the plugs
     face the ceiling, where the wires come down.
  3. Add the layers: signals on top, a ground layer, a power layer (3.3 V, with a 24 V area) and ground with signals at the bottom.
  4. Draw wide copper areas for power and motor currents, and keep all copper away from the antenna.
  5. Add 15 copper-lined holes under the motor driver to carry its heat away, and more holes to connect the parts to the
     ground and power layers.
  6. Lay a few critical tracks at fixed positions.
  7. Fence off the power areas, so the router can only add signal tracks. It uses 0.2 mm tracks and gaps.
  8. Route, remove the fence, and write the title block and layer thicknesses.
  9. Run step 9. If it fails, try again, up to three times. The saved board is kept unless a new one passes everything.
- **Why the fence and the retries:** the router works to time limits, so two runs differ. An early failed run overwrote a good board.

### Step 9. Board checks

**In plain words:** We checked the finished board in four different ways, because one missed short circuit would ruin it.

- **File:** [check.sh](../electronics/pcb/check.sh)

| Check | What it catches | Result |
|---|---|---|
| KiCad design rule check, with copper refilled | Gaps, widths and holes that break our rules; missing connections | 0 violations, 0 unconnected |
| Board against schematic, by KiCad | A part or connection that differs | 0 differences |
| [audit.py](../electronics/pcb/audit.py) | Rules changed by the router, undersized tracks or holes, tracks cutting the inner layers | None |
| [copper_check.py](../electronics/pcb/copper_check.py) | Shorts, narrow gaps and breaks, worked out from the copper shapes themselves | 0 of each, across 37 nets |

- **Why our own rules are restored first:** the router loosened its copy of the rules, which made an early "clean" result worthless.
- **Why a second copper check:** KiCad 10.0's check can miss a short inside a filled area.

### Step 10. Manufacturing files

**In plain words:** We made the files a factory would need, then read them back to confirm they still match the design.

- **Files:** [export.sh](../manufacturing/export.sh), [crosscheck.py](../manufacturing/crosscheck.py)
- **What happens:**
  1. KiCad exports the artwork (Gerber), drill files, placement list, parts list, assembly drawings and IPC-2581, a single-file
     format that holds the whole board.
  2. Inner layers are renamed to the standard In1 and In2, because our own names looked like missing layers to a review tool.
  3. A separate script reads the exported files with its own code and compares them with the board: hole counts, outline,
     layer order, copper area, solder openings and parts.
- **Result:** 20 of 20 comparisons match. The files are **not released for making**. See the
  [manufacturing notes](../manufacturing/README.md) for the board specification and the nine-step assembly order.

### Step 11. Part ratings

**In plain words:** We made sure no main part is pushed close to its limit. Like a shelf, a part lasts longer when it is not fully loaded.

- **File:** [derating.py](../electronics/components/derating.py)
- **What happens:** for each capacitor, the script finds its voltage from the circuit's own connections. It then compares the worst
  case on the main parts with 80% of their rating, using step 7 for the surge values.
- **Why it runs after step 10:** it reads part numbers from the exported parts list, so it checks what would actually be ordered.
- **Result:** 22 of 22 pass. The highest is the motor driver during braking, at 79%. See the [ratings](../reports/gate-3/derating.md).

### Step 12. Mechanical model

**In plain words:** We built the whole fan in 3D, down to the screws, with the real circuit board inside.

- **Files:** [fan_model.py](../mechanical/fan_model.py), [parameters.json](../mechanical/parameters.json),
  [export_cad.py](../mechanical/export_cad.py)
- **What happens:** every part is built in code from the settings files.

| Group | How it is built |
|---|---|
| Fixed core | A hollow 17 mm shaft that does not turn, holding the stator. Motor wires run through it. Three retaining rings and two spacers hold everything in place |
| Rotor | Two aluminium housings around a steel ring and magnets, turning on two 6203 bearings |
| Blades | Seven airfoil sections blended into one shape, 190 mm wide at the root and 120 mm at the tip, on 5 mm aluminium arms |
| Controller pod | Fixed below the rotor. It holds the real board model exported from KiCad, and opens from below without touching the blades |
| Hanging parts | Coupler, downrod and ceiling cover |

- **Result:** STEP files for CAD programs, STL files for display, DXF outlines for flat parts, and the assembled and exploded fan.

### Step 13. Fit checks

**In plain words:** We checked that all the parts fit together, that nothing touches when the fan spins, and that the blades should not shake.

- **Files:** [verify_fan.py](../mechanical/verify_fan.py), [blade_arm.py](../mechanical/blade_arm.py)
- **What happens:**
  1. Test all 1,081 pairs of parts for overlap. Pairs whose outer boxes do not meet are skipped quickly; the rest are tested as solids.
  2. Measure the critical gaps: rotor to stator, board to cover, antenna to metal.
  3. Model the blade and arm as a bending beam to estimate stress and vibration rate at each speed.
  4. Add up the mass and write the mechanical parts list.
- **Result:** 17 of 17 pass, including 0 overlaps and a mass of 5.19 kg. See the [fit checks](../reports/gate-6/fit-checks.md).
- **Limit:** the beam model is an estimate. It is not a strength or safety approval.

### Step 14. Drawings, viewer and pictures

**In plain words:** We made the drawings and pictures people need to see and discuss the fan.

- **Files:** [drawings.py](../mechanical/drawings.py), [make_viewer.py](../mechanical/viewer/make_viewer.py)
- **What happens:** three A3 sheets are drawn from the 3D model and saved as one PDF. The model, the board and three.js are packed
  into one HTML page, and seven pictures are taken from it.
- **Result:** the [drawings](../mechanical/drawings/fan-drawings.pdf), and `mechanical/fan-3d-viewer.html`. The viewer is about 6 MB and is
  not stored in Git; the build creates it.

### Step 15. Results, cost and requirements

**In plain words:** One script gathers every check result into a single report, so nobody has to copy numbers by hand.

- **File:** [collect.py](../validation/collect.py)
- **What happens:** the script reads every check result, fills in the evidence for each requirement, and writes the
  [results](../reports/results.md) and the [cost estimate](../reports/cost-estimate.md). The numbers are read from result files,
  not typed in, so the report cannot drift from the checks.
- **Result:** 17 of 43 requirements have some evidence, none of it measured.

### Step 16. Risk review and test plan

**In plain words:** We listed what could go wrong, how serious it would be, and how to test a first real fan safely.

- **Files:** [fmea.md](../validation/fmea.md), [test-plan.md](../validation/test-plan.md)
- **What happens:** 18 possible failures are scored for severity and likelihood, with what limits each one now and what is
  still needed. The test plan has 12 stages, from a bare board to a 1,000-hour run. Each needs the one before it to pass.
- **Limit:** the scores are judgement, and a qualified engineer needs to review them.

## 5. How the fan would run

The hardware part of this flow is designed. The steps marked *firmware* do not exist yet, so the fan cannot run today.

```mermaid
sequenceDiagram
  participant S as 24 V supply
  participant P as Power section
  participant C as Controller
  participant D as Motor driver
  participant M as Motor
  S->>P: 24 V through fuse and polarity switch
  P->>C: 3.3 V
  Note over D: Motor stays off until the controller acts
  C->>C: Start up, load settings (firmware)
  C->>D: Send motor settings (firmware)
  C->>D: Allow the motor to run, set speed (firmware)
  D->>M: Smooth three-phase current
  D-->>C: Speed pulses and fault signal
  C->>D: Trim or change speed (firmware)
```

1. **Power on.** Current passes the fuse and polarity switch. The converter makes 3.3 V. The motor stays off.
2. **Start-up** *(firmware)*. The controller loads its settings and sends the motor values to the driver over I2C, a two-wire link.
3. **A command arrives** *(firmware)* by infrared remote, Wi-Fi or button.
4. **The motor turns.** The controller sets a speed. The driver works out the rotor position from the motor's own voltage and current.
5. **Feedback.** The driver returns a speed pulse and a fault signal. The driver alone holds speed within 3%, so the firmware must
   trim it to meet the 2% target.
6. **Something goes wrong.** The response depends on the fault:

| Event | Response | Where |
|---|---|---|
| Controller resets or loses power | Motor is not driven | Hardware |
| Supply connected backwards | Switch stays off | Hardware |
| Short circuit on the board | Fuse opens | Hardware |
| Stall, too much current, driver too hot | Driver detects it and signals a fault | Driver chip |
| Controller freezes while running | **Not covered yet**; needs a watchdog | Firmware |

## 6. The later work: lighter version and stronger simulation

After the main design was finished, it was saved as a protected baseline and two pieces of work began. **Neither is finished.**

**Lighter version** ([variants/lighter-wing](../variants/README.md)). It has swept, hollow blades and a smooth closed hub, and weighs 4.93 kg
in CAD. A FreeCAD check found the pod lens and light ring overlapping, and a spinning part that is not yet balanced (81 g·mm, against 0.35 for the
original). Strength, cooling, drawings and exports are still to do.

**Independent simulation.** New scripts check the geometry with FreeCAD and calculate blade strength with CalculiX.

- **Results can be traced:** each design gets a code made from the files that set its shape. Results are stored under that code, so an
  old result cannot be mistaken for a new one.
- **Geometry of the original fan:** FreeCAD found no overlaps and no problems.
- **Blade strength of the original fan,** from one run. Lower stress is better:

| | Beam estimate (step 13) | CalculiX |
|---|---|---|
| Stress in the arm | 5.2 MPa | 4.5 MPa away from the bolts, 5.6 MPa at the highest point |
| Blade vibrations per turn at top speed | 3.59 | 3.49 |

The two methods broadly agree, and stress is well below the 20 MPa limit. The lower vibration figure means the speed margins need
rechecking. The run leaves out air loads, fatigue and bolt slip, and a more detailed repeat was not completed.

**State of the tooling:** in `scripts/fan.py`, the commands `build`, `check`, `strength`, `jobs`, `cancel`, `note` and `watch` are written.
The help text also lists `status`, `regress`, `airflow`, `motor`, `render`, `compare` and `view`, which are not written yet.

## 7. Rebuilding and changing the design

```bash
sudo scripts/setup-system.sh   # once: KiCad, ngspice, build tools
scripts/setup.sh               # once: everything else
scripts/build-all.sh           # rebuild and check everything, about 2 minutes
scripts/build-all.sh --route   # the same, and place and route the board again
```

The setup scripts are written for Ubuntu 26.04. The build also needs Google Chrome, which they do not install.

| To change | Edit |
|---|---|
| Motor, speeds, board size | `architecture/design_model.py` |
| Blade width and angle | `mechanical/blades/screening.py` |
| Other mechanical sizes | `mechanical/parameters.json` |
| Circuit | `electronics/schematic/build_schematic.py` |
| Parts | `electronics/components/parts.json` |
| Placement, power copper, fixed tracks | `electronics/pcb/build_board.py`, `pours.json`, `tracks.json` |
| Board rules | `electronics/pcb/board-rules.json` |
| Cost assumptions | `manufacturing/cost-assumptions.json` |

After changing the circuit, parts placement or board size, use `--route`. Do not edit the generated reports by hand; the next build overwrites them.

## 8. Known gaps

| Gap | Effect | What closes it |
|---|---|---|
| The motor is assumed | Efficiency, settings and possibly the driver could change | Measure a real motor, update `design_model.py`, rebuild |
| No firmware | The fan cannot run, and 17 requirements cannot be tested | Write it, starting with safe start, stop and watchdog |
| Strength not proven | Not safe to hang or spin | Review and load tests by a qualified engineer |
| Airflow, noise and power not measured | Performance is a prediction | Accredited laboratory test to IS 374 |
| No mains supply | Needs an external 24 V supply | Choose or design one, then redo the power budget |
| 15 of 28 parts-list lines unconfirmed; two capacitors may be discontinued | Ordering could fail | Confirm with a supplier |
| Shape not compared with India's design register | Legal risk for a product | Search and side-by-side review |
