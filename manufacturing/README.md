# Manufacturing notes, revision A

**Not released for manufacture.** Nothing here has been ordered, built or reviewed by a second engineer.

## Files

| Folder | Contents |
|---|---|
| `gerbers/` | The complete board set: artwork for every layer, plus the drill files |
| `drill/` | The same drill files, with printable hole maps |
| `assembly/` | Placement list, assembly drawings, schematic, IPC-2581 |
| `bom/bom.csv`, `bom/mechanical-bom.csv` | Electronic and mechanical parts |
| `../mechanical/enclosure/`, `../mechanical/parts/` | STEP and STL for each made part, DXF for flat parts |
| `../mechanical/drawings/fan-drawings.pdf` | Dimensioned drawings |

## Board specification

| Item | Value |
|---|---|
| Size | 92 mm round, 1.6 mm thick, FR-4 |
| Layers | 4, with 35 µm copper on each |
| Stack | Copper, 0.21 mm insulation, ground plane, 1.02 mm core, power plane, 0.21 mm insulation, copper |
| Finish | ENIG (flat gold) |
| Smallest track and gap | 0.2 mm and 0.2 mm |
| Smallest hole | 0.2 mm (12 in the Wi-Fi module's pad); 0.3 mm elsewhere |
| Vias under U2 | 15, to be **filled and capped** (IPC-4761 type VII), or solder drains away from the driver's heat pad |

## Board assembly

- All surface-mount parts are on the side that faces the room; J1 and J2 are on the ceiling side.
- U4 (infrared receiver): bend the leads so the lens faces the room, with the body 7 mm above the board.
- J3 (programming header) is not fitted; its pads are for a test clip.
- No firmware exists, so an assembled board would power up with the motor off and do nothing else.

## Fan assembly order

1. Press the wound stator and its hub onto the shaft. Feed one phase wire through each of the three shaft holes.
2. Fit a spacer on each side, then the upper bearing and retaining ring 1.
3. Bond the magnets into the rotor ring. Lower the rotor ring and upper housing over the stator, onto the upper bearing.
4. Fit the lower housing and lower bearing from below, then retaining ring 2. **This ring carries the spinning weight.**
5. Bolt the three arms through both housings, 4 x M5 each. Fix each blade with 3 x M5. Balance the rotor.
6. Slide the pod carrier plate onto the shaft flat and fit retaining ring 3. Screw the pod's upper half to it.
7. Plug the motor and supply wires into the board, tie them to the bar, and fit the board with 3 x M3.
8. Fit the cover with 3 x M3.
9. Bolt the coupler to the shaft (2 x M6) and the downrod to the coupler (1 x M6, split pin).

To replace the controller, undo step 8, then step 7. The blades stay on.

## Before anyone orders parts

- Confirm the part numbers marked `unchecked` in `../electronics/components/parts.json`.
- Two Murata capacitors may be discontinued: GRM31CR71H475KA12L and GRM32ER71E226KE15L.
- Have the footprints of U2, U4, F1, J1 and J2 checked against the makers' drawings by a second person. They were drawn for this project.
