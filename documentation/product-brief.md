# Product brief: smart BLDC ceiling fan

Merged from the original project prompt and the corrections agreed on 2026-12-28.
Where the two disagreed, the corrections are already applied here. Numeric requirements
live in `requirements/requirements.json`; that file wins if a number differs.

## Purpose and limits

- Design an original 1200 mm smart BLDC ceiling fan that aims to match or beat premium
  Atomberg fans, worked through as a professional product development programme.
- **This is a test project.** No product sale, certification application, hardware order or
  manufacturing release is planned. Regulations are still treated as design requirements.
- Everything here is a digital prototype until physical tests say otherwise.
- **Updated 2026-12-28:** no hardware exists, so everything stays on the computer and the motor is a
  provisional model. Firmware (Gate 5) is skipped. The gates run through without a stop between them.

### Hard boundaries

- 24 V DC isolated prototype only. Do not design, energise or test a mains power stage.
- Do not buy anything, power hardware, or build or spin blade assemblies.
- Use public information only. Do not use any company's confidential data, and do not copy
  competitors' PCB layouts, firmware, industrial design or blade shapes.
- Do not claim BIS, BEE, EMC or other certification, installation safety, or performance
  better than Atomberg. Each needs formal or comparative physical testing.
- Never invent competitor figures, motor parameters or test results.

### Evidence labels

Every result carries one: `target`, `published` (a maker's claim), `analytical`, `simulated`,
`verified-software`, `measured`. Nothing is `measured` in this project yet.

## 1. Competitive research (Gate 1)

Compare Atomberg Renesa Halo, Renesa Elite, Aris Gladius and other relevant premium fans on:
input power, air delivery, service value, RPM, airflow by speed, noise, motor efficiency,
smart features, standby power, dimensions, weight, reliability, warranty, cost and
serviceability. Prefer makers' own pages. Record conflicts between sources and write
"not published" where there is no figure.

Include a patent and registered-design search.

## 2. Performance targets

- 1200 mm sweep, three blades, three-phase BLDC/PMSM motor, sensorless FOC
- Air delivery 250 CMM or higher; service value 7.14 CMM/W or higher
- **35 W or less, measured as AC input to the complete product.** The prototype runs on 24 V
  DC, so its budget is **29 W DC including all electronics**. That assumes a supply like TI's
  reference design (83.3% efficient at 230 V). Revise it when a supply is chosen.
- Six speeds, boost, sleep mode, timer
- Low noise and vibration, smooth acceleration and deceleration, reliable startup,
  high efficiency across the speed range
- IR remote, Wi-Fi, local-network control, full offline operation, optional smart-home
  integration, secure updates, replaceable controller module

Every requirement needs a measurable acceptance criterion. Optimise airflow per watt, not RPM.

**Airflow predictions:** simple actuator-disc theory applied to rated air delivery gives an
impossible power figure, because the rating counts more air than passes through the blades.
Calibrate against published 1200 mm fans and report ranges, never achieved values.

## 3. System architecture (Gate 2)

Subsystems: power, inverter and control, motor, supervisory MCU, wireless, remote control,
thermal, housing, blades, mounting, firmware and IoT, manufacturing and diagnostics.

Produce: system architecture, electrical block diagram, mechanical interface diagram, power
budget, thermal budget, communication architecture, requirements traceability. Account for
future AC-DC losses in every complete-product efficiency figure.

## 4. Blade screening, then motor (Gate 2)

**Blades come first,** because they set the torque and speed the motor must deliver.

1. Screen original blade concepts analytically: length, chord, pitch, twist, airfoil,
   thickness, curvature, count, material, mass, drag and noise.
2. Fix the target operating points (torque and RPM at each speed) from that screening.
3. Then select a documented reference motor or a clearly labelled provisional model.

Motor aspects to evaluate: outer-rotor architecture, stator and rotor geometry, pole count,
magnets, winding, phase resistance and inductance, back-EMF, torque-speed curve, cogging,
inertia, copper and iron losses, thermal behaviour, dimensions. Keep them in a motor parameter
database with a source for each value, and list the measurements needed before final driver
selection and tuning. Custom electromagnetic design is a later option, only if needed.

Consider OpenFOAM only once the geometry and scope justify it. CFD does not replace
standard air-delivery tests.

## 5. Motor control (Gate 2)

Electrical reference: TI TIDA-010951, **its 24 V motor-drive section only**. That board takes
85-265 V AC; its mains stage is outside this project.

Compare:

- A: MCF8315C and the newer MCF8315D
- B: MCF8316A and the newer MCF8316C and MCF8316D
- C: STM32G4 with a separate gate driver and power stage
- D: other documented motor-control solutions

Criteria: sensorless performance, current sensing accuracy, startup under load, low-speed
stability, windmilling, noise, thermal performance, motor compatibility, part count, cost,
firmware effort, long-term availability, manufacturability. Do not choose on peak current alone.

Required behaviour: closed-loop speed, smooth start, controlled acceleration and deceleration,
fault detection, stall protection, thermal derating, restart policy, windmilling handling.
Validate with models and offline tests. Final tuning needs a characterised motor.

## 6. PCB (Gates 3 and 4)

Tools: Diode PCB, KiCad 10, KiCadRoutingTools, ngspice.

- **Gate 3 starts by choosing one schematic source of truth.** Diode PCB produced a board and a
  netlist in Phase 1, but no KiCad schematic, and KiCad's ERC and schematic parity checks need
  one. Show how both checks will run before drawing circuits.
- **Fix the PCB outline and height envelope from the housing concept before Gate 4.**
- Modules: DC input protection, motor controller, power regulation, motor feedback and
  diagnostics, temperature, supervisory controller, Wi-Fi, IR receiver, fault handling,
  programming interface, production test points.
- Compare 2-layer and 4-layer boards on performance, thermal, EMC and cost.
- Engineer: power distribution, return paths, ground, switching loops, thermal copper,
  derating, decoupling, signal integrity, antenna keepout, connector retention, testability.
- Review placement and routing by hand. Refill zones before every DRC.
- Required: valid outline, no shorts, no unconnected nets, schematic parity, footprints and
  pins checked against datasheets, documented ratings, no unjustified exclusions.

## 7. Efficiency and thermal

Loss budget for copper, magnetic, driver, regulator, communication, standby, mechanical and
future power-conversion losses, at several speeds. Analytical thermal models first. List the
measurements needed to confirm each prediction.

## 8. Firmware (Gate 5) - skipped, out of scope for now

Evaluate ESP32-C3 or another suitable wireless MCU. Modules: motor interface, speed control,
six speeds, boost, sleep, timer, IR, Wi-Fi provisioning, local commands, state sync, offline
operation, stored settings, diagnostics, safe restart, watchdog, factory reset, version report.

Security: authenticated local control, secure provisioning, protected credentials, encryption
where applicable, signed updates with rollback, no hardcoded credentials, no needless internet
dependency. Provide a local API and a responsive web interface. Evaluate MQTT and Matter.

Energy features (adaptive speed, comfort modes, energy estimates, sleep profiles, condition
monitoring, thermal protection) only where real sensors support them. Label power figures as
estimated or measured. Smart features must never affect motor control or safe fault handling.

## 9. Mechanical (Gate 6)

build123d, shared parameter files, separate editable parts: motor housing, stator and rotor
references, PCB, PCB enclosure, top and bottom housing, blade mounts, blades, downrod, canopy,
connectors, cable routing, fasteners.

Outputs: assembly, exploded view, sections, dimensioned drawings, STEP, STL (display only), GLB,
assembly instructions, mechanical BOM. Checks: valid solids, interference, PCB and connector
clearance, component height, assembly sequence.

Suspension and rotating parts always need qualified mechanical safety validation.

## 10. Manufacturing and reliability (Gates 7 and 8)

- BOM with manufacturer part numbers and alternatives, PCB specification, assembly drawings,
  pick-and-place, Gerber, drill, test points, programming and configuration procedures,
  quality checklist.
- Cost estimates at 10, 100, 1,000 and 10,000 units, keeping quotations and estimates apart.
- Design and manufacturing FMEA, traceability, derating review, and test plans for electrical,
  motor, thermal, noise, vibration, air delivery, smart features, fault injection, endurance
  and mechanical safety.

## 11. Gates

| Gate | Content |
|---|---|
| 1 | Competitive research, requirements, IP and certification review |
| 2 | Blade screening, reference motor, electrical architecture, PCB envelope |
| 3 | Schematic and component selection |
| 4 | Verified PCB layout and electrical analysis |
| 5 | Firmware and IoT prototype |
| 6 | Mechanical design and integrated assembly |
| 7 | Prototype manufacturing files and validation review |
| 8 | Physical validation plan and production gap assessment |

Each gate review lists completed work, actual verification results, unresolved assumptions,
risks and next actions. A gate is not passed just because its files exist.

Pause for missing critical requirements, hardware safety decisions, paid actions and
manufacturing release.

## 12. Working method

- Installed tools only; no new ones without a reason. Backplane stays optional.
- Keep large CAD and PCB files out of the AI context. Use parameter files, reusable modules,
  incremental builds and deterministic checks.
- No standalone tool benchmarking. Log time, tool calls and tokens per gate with
  `scripts/usage.py`.
- At most two KiCad jobs at once. Keep at least 5 GB of disk free.
