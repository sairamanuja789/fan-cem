# Architecture

Computer-only test design. Numbers come from [the design basis](../reports/gate-2/design-basis.md) and
[parameters.json](parameters.json). The motor is a provisional model, not a real part.

```mermaid
flowchart LR
  PSU["24 V isolated supply<br>(bought in, not designed here)"] --> J1
  subgraph Board["Controller board: 92 mm round, 4 layers, does not turn"]
    J1["J1 input plug"] --> F1["F1 fuse, 3 A"] --> Q1["Q1 reverse-polarity switch"] --> VM["24 V rail<br>surge clamp, 2 x 220 µF"]
    VM --> U1["U1 converter, 3.3 V"] --> U3["U3 ESP32-C3<br>Wi-Fi controller"]
    VM --> U2["U2 MCF8315D<br>motor driver"]
    U3 -- "speed, motor off, settings (I2C)" --> U2
    U2 -- "speed pulse, fault" --> U3
    U4["U4 infrared receiver"] --> U3
    TH1["TH1 temperature sensor"] --> U3
    SW1["SW1 pairing button"] --> U3
    U3 --> D3["D3 status light"]
  end
  U2 -- "3 phases, sensorless" --> M["Outer-rotor motor<br>12 slots, 14 poles"] --> B["3 blades, 1200 mm"]
```

## Main choices

| Choice | Picked | Why | What was passed over |
|---|---|---|---|
| Motor driver | TI MCF8315D | Quiet sine-wave (field-oriented) control is built into the chip, so the controller only sends settings and a speed. Rated 3.5 A peak; boost needs 1.62 A. Leaded package that can be inspected | **MCF8316D**: 8 A and 95 mΩ, runs cooler, but a 40-pin leadless package. It is the fallback if a real motor draws more. **STM32G4 with a gate driver and six transistors**: full control, but many more parts and its own motor firmware. **Six-step drivers**: simpler, but the torque pulses are audible at fan speeds |
| Controller | ESP32-C3-WROOM-02 | Wi-Fi, Bluetooth LE and antenna in one tested module | **RP2040** and **STM32**: both need a separate Wi-Fi chip |
| Board | 4 layers | A full ground layer under the driver spreads heat and shortens noisy current loops. The driver's 30.5 °C/W heat figure assumes such a board | **2 layers**: cheaper, but hotter and electrically noisier |
| Position sensing | None (sensorless) | No sensor or extra wires in the motor | Hall sensors: easier starting, more parts to fail |
| Circuit source | KiCad schematic, written by script | Lets KiCad check the circuit and compare it with the board | Diode PCB: makes no KiCad schematic |

## What happens when something goes wrong

| Event | Response in hardware |
|---|---|
| Controller dead, resetting or unplugged | R8 pulls the driver's off pin high, so the motor is not driven. This is deliberate and differs from TI's suggested pull-down |
| Supply connected backwards | Q1 stays off |
| Short circuit on the board | F1 opens |
| Motor stalled, over-current or driver too hot | Detected inside the driver, which reports on nFAULT |
| Controller frozen while still commanding speed | **Not covered in hardware.** It needs a watchdog in the firmware, which is out of scope |

## Mechanical layout

The shaft is fixed to the downrod and does not turn. The rotor, housings and blades spin around it on two 6203
bearings. The controller pod is fixed to the bottom of the shaft, below the rotor, so the board can be replaced
from below without touching the blades. Motor wires run through the hollow shaft.

## Measure on a real motor before trusting the design

Phase resistance and inductance, back-EMF (shape and size), pole count, no-load loss, cogging torque, rotor and
blade inertia, winding temperature rise. Then update `architecture/design_model.py` and rebuild.
