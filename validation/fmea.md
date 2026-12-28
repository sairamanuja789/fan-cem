# Preliminary failure review (FMEA)

Severity (S) and likelihood (L) run from 1 to 5. They are judgement, not data, and need review by a qualified engineer.

## Design

| Failure | S | L | What limits it now | Still needed |
|---|---|---|---|---|
| Fan falls: bolt, downrod, shaft or ring 2 fails | 5 | 2 | Cross-bolts with split pins; a retaining ring on each side of the rotor | Strength calculation and a hanging load test; a second safety wire is not designed |
| Blade comes off: screws loosen or plastic cracks | 5 | 2 | Three through-screws; at least 1.1 mm of plastic over the arm | Fatigue and creep tests; metal inserts |
| Blades shake because their own frequency meets a multiple of the turning speed | 3 | 3 | Every speed is set at least 6% clear of the first six multiples, by calculation | Measure a real blade, then adjust the speeds |
| Real motor differs from the assumed one | 3 | 4 | Driver has spare current; motor settings are adjustable | Measure a motor and rebuild the numbers |
| Controller freezes while the fan runs | 3 | 3 | Motor stops if the controller resets or loses power | Watchdog in firmware |
| Winding overheats when stalled | 4 | 2 | Driver detects a locked rotor | Temperature cut-out in the winding |
| Driver overheats | 3 | 2 | 103 °C calculated at 60 °C ambient; driver shuts itself down | Measure at full load |
| Supply rail rises when the motor is braked | 3 | 2 | Surge clamp holds it to about 32 V in simulation | Enable the driver's own anti-surge setting; bench test |
| Large surge on a long supply cable | 3 | 2 | Clamp is enough for an indoor cable only | Bigger clamp if the cable is long or outdoors |
| Wire insulation wears at the shaft holes | 4 | 3 | One hole for each wire | Smooth edges and sleeving; insulation test |
| Supply connected backwards | 3 | 3 | Reverse-polarity switch | Bench test |
| Dust and insects in the vents | 2 | 3 | Vents are 2 mm slots | Dust test |

## Manufacturing

| Failure | S | L | What limits it now | Still needed |
|---|---|---|---|---|
| Retaining ring or split pin left out | 5 | 2 | Assembly order lists each one | Mandatory second check with a photo |
| Rotor out of balance | 3 | 3 | None | Match blades by weight; balance each rotor |
| Magnet comes loose | 4 | 2 | Bonded inside a steel ring | Overspeed test; retaining sleeve |
| Poor solder under the driver | 3 | 3 | Filled and capped vias specified | X-ray the first boards |
| Infrared receiver bent wrongly | 2 | 3 | Bend described in the notes | Bending jig; look through the window |
| Discontinued or wrong capacitor fitted | 2 | 3 | Doubtful parts are marked | Confirm before ordering |
