# Mechanical fit checks

Measured on the CAD model, with KiCad's 3D export of the real board fitted in the pod. They show that the parts fit together on screen. They say nothing about strength, balance, heat or safety when hung from a ceiling.

| Check | Result | Limit | |
|---|---|---|---|
| Overlapping part pairs | 0  | exactly 0  | pass |
| Invalid solids | 0  | exactly 0  | pass |
| Board height in the pod, error | 0.09 mm | at most 0.1 mm | pass |
| Air gap, stator to magnets | 1 mm | at least 0.9 mm | pass |
| Smallest other gap, spinning to fixed (lower housing / retaining ring 2) | 1 mm | at least 0.9 mm | pass |
| Gap, spinning housing to fixed pod | 6.2 mm | at least 5 mm | pass |
| Board and parts to pod cover, nearest | 1 mm | at least 1 mm | pass |
| Tallest part to cover floor | 2.705 mm | at least 1.5 mm | pass |
| Room above the mated plugs for bending wires | 9.5 mm | at least 8 mm | pass |
| Antenna to nearest metal in the fan (pod carrier plate) | 25.118 mm | at least 15 mm | pass |
| Blade sweep, error | 0 mm | at most 0.5 mm | pass |
| Thinnest blade wall over the arm | 1.146 mm | at least 1 mm | pass |
| Infrared lens to window centre | 0.175 mm | at most 2.5 mm | pass |
| Blade bending frequency, times per turn at top speed (estimate) | 3.592 x | at least 3.3 x | pass |
| Closest any speed comes to 1-6 blade vibrations per turn (estimate) | 6.817 % | at least 6 % | pass |
| Arm stress from weight and spin (estimate) | 5.19 MPa | at most 20 MPa | pass |
| Total mass with solid blades | 5.193 kg | at most 5.5 kg | pass |

1081 part pairs were tested for overlap. Spinning mass is about 2.9 kg.
