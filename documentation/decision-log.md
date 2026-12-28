# Decision log

| # | Date | Decision | Why | Decided by |
|---|---|---|---|---|
| 1 | 2026-12-28 | Treat this as a test project: no sale, certification or hardware orders | User's instruction | User |
| 2 | 2026-12-28 | One gate per session, then review (**replaced by 8**) | Keeps quality and context under control | User |
| 3 | 2026-12-28 | 35 W means AC input to the complete product; the prototype budget is 29 W DC | Comparable with published ratings, which are at the wall | Agent, from the agreed corrections |
| 4 | 2026-12-28 | Keep 250 CMM at 35 W as the target, and add thresholds of 230 CMM and 6.5 CMM/W | The target is about 15% beyond typical fans; thresholds keep a 5-star design valid if it falls short | Agent, **to confirm** |
| 5 | 2026-12-28 | Boost is the rated top speed, not an extra above it | 10% more speed would need about 33% more power and break the 35 W limit | Agent, **to confirm** |
| 6 | 2026-12-28 | Public information only | Default, as no other permission was given | Agent, **to confirm** |
| 7 | 2026-12-28 | No unit cost limit yet; costs will be reported as estimates | No figure was given | Agent, **to confirm** |
| 8 | 2026-12-28 | Plan and build the remaining gates straight through | User asked to plan and build it | User |
| 9 | 2026-12-28 | No hardware: the motor is a provisional model and nothing is measured | User has no hardware | User |
| 10 | 2026-12-28 | Skip firmware (Gate 5); the board still carries the Wi-Fi controller | User's instruction | User |
| 11 | 2026-12-28 | Supply range narrowed from 20-28 V to 21.6-26.4 V (24 V +/-10%) | A 26 V surge clamp must stay below the driver's 40 V limit, which a 28 V input does not leave room for | Agent |
| 12 | 2026-12-28 | Blade concept C: three straight-taper blades, 190 to 120 mm chord, 265 RPM | Best calculated airflow per watt of three concepts, and the slowest and quietest | Agent |
| 13 | 2026-12-28 | Motor driver MCF8315D in HTSSOP-24, controller ESP32-C3-WROOM-02 | 1.6 A is needed and 3.5 A is available; far fewer parts than an STM32G4 with a separate gate driver and bridge | Agent |
| 14 | 2026-12-28 | KiCad schematic is the single source for the circuit, written by a script | Diode PCB makes no KiCad schematic, so ERC and schematic-to-board checks could not run on it | Agent |
| 15 | 2026-12-28 | The driver's off pin is pulled **up**, not down as TI suggests | With no working controller the motor must stay off | Agent |
| 16 | 2026-12-28 | Parts on the room side of the board, plugs on the ceiling side | The infrared receiver, light and antenna face the room, and wires come down the shaft | Agent |
| 17 | 2026-12-28 | Blade arms are 5 mm aluminium | Stiff enough to keep the blades' bending frequency above 3.3 times per turn, at a third of steel's weight | Agent |
| 18 | 2026-12-28 | Accept a known limit: a strong surge on a long cable can exceed the driver's rating | The prototype uses a short indoor cable; a bigger clamp costs space | Agent, **to confirm** |
| 19 | 2026-12-28 | Board rules are kept in `board-rules.json` and restored before every check | The router loosened them on its own, which made an early "clean" result worthless | Agent |
| 20 | 2026-12-28 | The fan turns anticlockwise seen from below | The usual direction for ceiling fans in India | Agent |
| 21 | 2026-12-28 | Retaining rings and spacers hold the bearings, stator and pod on the shaft | The first model had nothing holding them along the shaft | Agent |
| 22 | 2026-12-28 | Layer stack fixed: 0.21 / 1.02 / 0.21 mm insulation, 35 µm copper, ENIG | KiCad's default stack was going into the manufacturing files | Agent |
| 23 | 2026-12-28 | Speeds moved to about 95, 118, 140, 168, 208 and 254 RPM, boost 265 | Speed 6 was within 4% of a blade vibration multiple | Agent |
| 24 | 2026-12-28 | One track, from the driver's converter pin to its capacitor (BK_OUT), is laid by hand | The router left it open in some runs | Agent |
| 25 | 2026-12-28 | A new route replaces the saved board only if it passes every check | A failed route once overwrote the good board | Agent |
| 26 | 2026-12-28 | The copper gets a second opinion: our own test on the copper shapes, and once a rule check by Backplane's newer KiCad (0 shorts, 0 open) | KiCad 10.0's rule check can miss a short inside a filled area | Agent |
| 27 | 2026-12-28 | Inner copper files are named In1 and In2, and `gerbers/` also holds the drill files | Backplane's review read our own labels (GND, PWR) as two missing layers; a board maker could too | Agent |
| 28 | 2026-12-28 | Backplane shows the project through `.backplane.json` and the links `mech` and `mfg`; the routing tool moved to a hidden folder | Backplane looks in fixed folder names, and offered the tool's sample boards as ours | Agent, after the user asked to open everything in it |
