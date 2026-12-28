# Requirements matrix

Generated from `requirements/requirements.json` by `requirements/build_requirements.py`. Do not edit by hand.

**Threshold** is the least that is acceptable; **target** is the goal. Evidence `none` means nothing supports the requirement yet. Results and evidence are filled in by `validation/collect.py`.

## Performance

| ID | Requirement | Threshold | Target | Result so far | Evidence | How it must be verified |
|---|---|---|---|---|---|---|
| PERF-01 | Air delivery at top speed | ≥ 230 CMM | ≥ 250 CMM | About 250 CMM predicted (235 to 267) | analytical | Accredited IS 374:2019 air-delivery test |
| PERF-02 | AC input power at top speed, complete product | ≤ 38 W | ≤ 35 W | 35 W at 29 W DC, assuming a supply like TI's | analytical | Power analyser during the PERF-01 test |
| PERF-03 | Service value | ≥ 6.5 CMM/W | ≥ 7.14 CMM/W | 7.14 CMM/W predicted (6.7 to 7.6) | analytical | PERF-01 divided by PERF-02 |
| PERF-04 | DC input power of the 24 V prototype, all electronics included | – | ≤ 29 W | 29 W calculated | analytical | Bench supply and DC power meter |
| PERF-05 | Blade sweep | – | 1200 mm | 1200 mm in CAD | verified-software | CAD, then inspection |
| PERF-06 | Standby power at the wall, Wi-Fi connected | ≤ 1.0 W | ≤ 0.5 W | Not tested | none | Power analyser, 1 h average |
| PERF-07 | Noise at top speed | ≤ 55 dB(A) | ≤ 52 dB(A) | About 50 dB. Weak: a line fitted to makers' claims | analytical | Sound level meter at a fixed distance in a quiet room; method to be fixed before testing |
| PERF-08 | Power factor at rated load | ≥ 0.9 | ≥ 0.95 | Not tested | none | Power analyser |

## Motor control

| ID | Requirement | Threshold | Target | Result so far | Evidence | How it must be verified |
|---|---|---|---|---|---|---|
| CTRL-01 | Speed settings, not counting boost | – | 6 | Firmware left out | none | Firmware test on the simulated motor |
| CTRL-02 | Boost is the rated operating point, so it stays inside the power limit | – | ≤ 35 W AC | Firmware left out | none | Firmware power limit test, then bench test |
| CTRL-03 | Steady-state speed error | – | ≤ 2 % | Firmware left out. The driver alone holds 3% (datasheet), so the controller must trim it | none | Simulated motor, then tachometer |
| CTRL-04 | Successful starts from rest with full blade inertia | – | ≥ 100 % of 200 starts | Firmware left out | none | Simulated motor across parameter tolerances, then bench |
| CTRL-05 | Time from rest to top speed | – | 5 to 15 s | Firmware left out | none | Simulated motor, then bench |
| CTRL-06 | Restart while still spinning, forward or reverse, without a stop | – | Required | Firmware left out | none | Simulated motor, then bench |
| CTRL-07 | Stall detected and drive removed | – | ≤ 2 s | Firmware left out | none | Fault injection on the simulated motor, then bench |
| CTRL-08 | Attempts to restart after a stall before latching a fault | – | 3 | Firmware left out | none | Fault injection |
| CTRL-09 | Motor stops safely if the supervisory MCU stops responding | – | ≤ 5 s | Firmware left out | none | Fault injection: halt the MCU |

## Electrical

| ID | Requirement | Threshold | Target | Result so far | Evidence | How it must be verified |
|---|---|---|---|---|---|---|
| ELEC-01 | Supply voltage range of the prototype | – | 21.6 to 26.4 V DC | Motor voltage still fits at 21.6 V; input stage simulated at 26.4 V | analytical | Bench sweep |
| ELEC-02 | Isolated 24 V supply only; no mains on any project board | – | Required | The only supply input is J1, 24 V | verified-software | Schematic review |
| ELEC-03 | Reverse polarity, overcurrent and overvoltage protection at the DC input | – | Required | Reversed supply, plug-in and surge inside ratings; highest rail 31.8 V | simulated | ngspice, then bench |
| ELEC-04 | Component voltage derating | – | ≤ 80 % of rating | Highest is 79% | analytical | Derating table |
| ELEC-05 | DRC errors, ERC errors and unconnected nets | – | 0 | 0 found | verified-software | KiCad with zones refilled |
| ELEC-06 | Controller board fits the envelope fixed at Gate 2 | – | Required | Fits; nearest part is 1 mm from the cover | verified-software | Interference check in build123d |

## Thermal

| ID | Requirement | Threshold | Target | Result so far | Evidence | How it must be verified |
|---|---|---|---|---|---|---|
| THRM-01 | Ambient temperature range at the controller | – | 0 to 60 °C | Not tested | none | Environmental chamber |
| THRM-02 | Motor driver junction temperature at 60 °C ambient | – | ≤ 115 °C | 103 °C calculated | analytical | Analytical model, then thermocouple |
| THRM-03 | Power reduced automatically before the shutdown temperature | – | Required | Firmware left out | none | Fault injection, then chamber |

## Smart features

| ID | Requirement | Threshold | Target | Result so far | Evidence | How it must be verified |
|---|---|---|---|---|---|---|
| SMRT-01 | Every fan function works with no internet and no Wi-Fi | – | Required | Firmware left out | none | Integration test with the network off |
| SMRT-02 | IR remote: speeds, boost, sleep, timer, power | – | Required | Firmware left out | none | Decoder unit tests, then range test |
| SMRT-03 | IR range | ≥ 6 m | ≥ 8 m | Not tested | none | Range test |
| SMRT-04 | Local command to speed change begins | – | ≤ 300 ms | Firmware left out | none | Integration test |
| SMRT-05 | Local API refuses unauthenticated commands | – | Required | Firmware left out | none | Security tests |
| SMRT-06 | Only signed firmware installs, and a failed update rolls back | – | Required | Firmware left out | none | Tampered image and power-loss tests |
| SMRT-07 | No credentials in source or binaries | – | Required | Firmware left out | none | Automated secret scan |
| SMRT-08 | Settings survive a power cut | – | Required | Firmware left out | none | Power-loss test |

## Mechanical

| ID | Requirement | Threshold | Target | Result so far | Evidence | How it must be verified |
|---|---|---|---|---|---|---|
| MECH-01 | Controller module replaceable without removing the blades | – | Required | Pod and board come off downwards; 6 screws and 2 plugs | verified-software | Assembly sequence review |
| MECH-02 | Total mass | ≤ 5.5 kg | ≤ 5.0 kg | 5.19 kg from CAD: within the threshold, over the target | analytical | CAD mass estimate, then scale |
| MECH-03 | Part interference in the assembly | – | 0 | 0 overlaps in 1081 pairs | verified-software | build123d interference check |
| MECH-04 | Clear zone around the Wi-Fi antenna, free of metal | – | ≥ 15 mm | 25 mm | verified-software | CAD check |
| MECH-05 | Outer shape is original in overall appearance | – | Required | Own shape, but not compared with India's design register | none | Side-by-side design review against registered designs |

## Compliance (design constraints, not claims)

| ID | Requirement | Threshold | Target | Result so far | Evidence | How it must be verified |
|---|---|---|---|---|---|---|
| COMP-01 | Designed to IS 374:2019 with amendments; BIS licence before any sale | – | Required | Not tested | none | Clause checklist, then BIS testing |
| COMP-02 | BEE star label: 5-star level | – | Required | Not tested | none | BEE registration with accredited tests |
| COMP-03 | Wi-Fi hardware has Equipment Type Approval before any sale | – | Required | Not tested | none | Approval certificate |
| COMP-04 | EMC requirements for the mains version identified | – | Required | Not tested | none | Standards review with a test laboratory |

## Basis for each value

| ID | Basis |
|---|---|
| PERF-01 | Target from the brief. Threshold is the Renesa Elite figure; the IS 374 minimum for 1200 mm is 210 CMM. |
| PERF-02 | Target from the brief, defined at the wall. Threshold keeps the 5-star rating at 250 CMM. |
| PERF-03 | 250/35. Threshold is the 5-star limit for 2026-2028, S.O. 3471(E). |
| PERF-04 | 35 W AC through a supply like TI TIDA-010951 (25-35 W rows, 230 V). |
| PERF-05 | Brief. |
| PERF-06 | Provisional project value. Competitors do not publish theirs. |
| PERF-07 | Provisional. Makers claim 50-58 dB without stating a method, so the figures may not be comparable. |
| PERF-08 | Atomberg brochure claims 0.95. Applies to the future mains version only. |
| CTRL-01 | Brief. |
| CTRL-02 | Running above the rated speed would break PERF-02: 10% more speed needs about 33% more power. |
| CTRL-03 | Provisional. |
| CTRL-04 | Provisional. |
| CTRL-05 | Provisional; long enough for a smooth start. |
| CTRL-06 | TI demonstrates this on TIDA-010951. |
| CTRL-07 | Provisional. |
| CTRL-08 | Provisional. |
| CTRL-09 | Provisional. Smart features must not affect safety. |
| ELEC-01 | 24 V, plus or minus 10%. The 26 V surge clamp has to stay below the driver's 40 V limit, which a 28 V supply would not leave room for (decision 11). |
| ELEC-02 | Brief, hard boundary. |
| ELEC-03 | Brief. |
| ELEC-04 | Provisional. Common engineering practice. |
| ELEC-05 | Brief. |
| ELEC-06 | Correction to the brief. |
| THRM-01 | Provisional. The motor housing runs hotter than the room. |
| THRM-02 | Provisional. Leaves margin to a typical 150 °C limit; confirm in the datasheet at Gate 2. |
| THRM-03 | Brief. |
| SMRT-01 | Brief. |
| SMRT-02 | Brief. |
| SMRT-03 | Provisional. |
| SMRT-04 | Provisional. |
| SMRT-05 | Brief. |
| SMRT-06 | Brief. |
| SMRT-07 | Brief. |
| SMRT-08 | Brief. |
| MECH-01 | Brief: serviceability. |
| MECH-02 | Provisional. Listed competitor weights run from about 3 to 5.2 kg. |
| MECH-03 | Brief. |
| MECH-04 | Provisional. 15 mm is the usual advice for this kind of antenna; confirm in Espressif's hardware design guidelines. |
| MECH-05 | See reports/gate-1/ip-and-certification.md. |
| COMP-01 | Mandatory: Electric Ceiling Type Fans (Quality Control) Order 2023, S.O. 3641(E). |
| COMP-02 | S.O. 246(E) and S.O. 3471(E), Ministry of Power, 2024. |
| COMP-03 | Department of Telecommunications, licence-exempt wireless equipment. |
| COMP-04 | Open. Applicable standard not yet confirmed. |
