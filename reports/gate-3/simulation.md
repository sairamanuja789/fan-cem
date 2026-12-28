# Circuit simulation

ngspice results with simplified part models. They are predictions, not measurements.

| Check | Result | Limit | |
|---|---|---|---|
| Reversed 26.4 V supply: lowest voltage on the 24 V rail (V) | -0 | above -0.5 | pass |
| Normal load 1.21 A: loss in fuse and switch (V) | 0.13 | below 0.3 | pass |
| Switch gate-source voltage, limit 20 V (V) | 11.904 | below 16 | pass |
| Plug-in inrush energy, fuse melts at 20.2 A2s | 0.694 | below 8.064 | pass |
| Plug-in overshoot on the 24 V rail (V) | 26.397 | below 40 | pass |
| Surge 500 V / 42 ohm: peak on the 24 V rail (V) | 27.18 | below 40 | pass |
| Motor feeds 1.5 A back into a blocked supply: peak (V) | 31.759 | below 40 | pass |
| Phase current against the design value (ratio) | 0.994 | within 10% of 1 | pass |
| DC input current against the design value (ratio) | 0.977 | within 10% of 1 | pass |
| Ripple current in each bulk capacitor, rating 0.67 A (A rms) | 0.24 | below 0.536 | pass |
| Supply ripple at the driver (V peak to peak) | 0.143 | below 1 | pass |

## Known limit

A 500 V surge through only 2 ohm, the kind a long outdoor supply cable can pick up, would push the 24 V rail to 44 V. That is above the driver's 40 V rating. The prototype is meant for a short indoor cable from an isolated supply, so this is not a requirement, but the board must not be used on a long or outdoor cable without a bigger surge clamp.

## What was not simulated

- **The MCF8315D itself.** Its control algorithm, protection and current sensing have no ngspice model here. The bridge is ideal switches with the datasheet resistance, driven by ideal sine-wave commutation.
- **Start-up, stall and spinning restart.** These depend on the driver's algorithm and on a real motor.
- **The 3.3 V converter.** Parts follow the datasheet's table 9-1; loop stability was not simulated.
- **Radio noise and heating.** Neither can be judged from this model.
- Bulk capacitors are modelled at 80% of rated value, and the ceramic at 50% for DC bias (three in parallel).
