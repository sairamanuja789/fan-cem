# Test plan for a future prototype

Nothing here has been done; there is no hardware. Each stage needs the one before it to pass, and approval from
a qualified person before anything is powered, spun or hung.

| # | Stage | What to do | Pass when |
|---|---|---|---|
| 1 | Bare board | Continuity and short test against the netlist; measure thickness and holes | No shorts or opens |
| 2 | Assembled board, no power | Inspect; X-ray U2's pad; check U4's position; measure 24 V rail to ground resistance | No defects; no short |
| 3 | First power, no motor | Isolated bench supply at 24 V, limited to 0.2 A | 3.3 V rail within 3.2 to 3.4 V; nothing warms up; motor off |
| 4 | Input protection | Reversed supply; plug-in at 26.4 V; slow sweep 21.6 to 26.4 V | No damage; rail stays below 40 V |
| 5 | Motor on the bench, no blades | Measure resistance, inductance and back-EMF; update the model; spin behind a guard | Current and speed within 10% of the updated model |
| 6 | Fault response | Lock the rotor; stop the controller; block the supply while braking | Motor off within 2 s after a stall; rail below 40 V |
| 7 | Heat | Full load at 25 °C, then 60 °C ambient, until steady | Driver below 115 °C; winding below its insulation limit |
| 8 | Structure, not spinning | Hanging load and torque tests set by a qualified engineer; blade pull test | Limits set by that engineer and IS 374 |
| 9 | Blades, inside a guarded cell | Balance; measure blade frequency; raise speed in steps, then overspeed | No resonance within 5% of a running speed; no cracks or loosening |
| 10 | Performance | Air delivery and power at an accredited laboratory (IS 374:2019) | 250 CMM and 35 W target; 230 CMM and 6.5 CMM/W minimum |
| 11 | Noise | Sound level in a quiet room; distance and method fixed beforehand | 52 dB(A) target, 55 maximum |
| 12 | Long run | 1,000 h, with 10,000 starts on a second unit | No failure; mass, balance and noise unchanged |

Stages 6 and later also need firmware, which this project leaves out.
