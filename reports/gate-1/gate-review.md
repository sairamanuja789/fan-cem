# Gate 1 review: research and requirements

**Status: ready for your review. Not passed until you accept it.**

## Completed

| Output | File |
|---|---|
| Product brief with all corrections merged | `documentation/product-brief.md` |
| Competitive report, 8 fans | `reports/gate-1/competitive-report.md` |
| Requirements matrix, 43 requirements | `reports/gate-1/requirements-matrix.md` |
| Feasibility model | `reports/gate-1/feasibility.md` |
| IP and certification notes | `reports/gate-1/ip-and-certification.md` |

## Verification

`scripts/check-gate1.sh` rebuilds the reports and runs 13 tests. All pass. They check that the
requirements are complete and agree with each other, that the model matches hand calculations and
TI's measured points, and that the reports match their data.

They do not show that the fan will meet any requirement. All 43 still have evidence `none`.

## Main findings

1. The target is a stretch. Fans like today's best would deliver about 237 CMM at 35 W; 250 CMM
   needs about 15% less power than that.
2. 35 W at the wall leaves about 29 W at 24 V. A 90% efficient supply would leave about 31.5 W.
3. Orient and Havells already claim better airflow per watt than Atomberg.
4. An October 2026 appeal ruling enforced one of Atomberg's fan designs, so originality is a
   real design constraint.

## Unresolved

| Item | Needed by |
|---|---|
| No motor data. Without a motor to measure, Gate 2 can only use a provisional model | Gate 2 |
| Unit cost limit | Gate 3 |
| Noise test method, so that 52 dB(A) can be compared with competitors | Gate 8 |
| Official Indian patent and design database search | Gate 6 |
| Full text of IS 374:2019, and the EMC standard | Gate 8 |

## Main risks

| Risk | Effect | Response |
|---|---|---|
| Blades fall short of the assumed performance | Misses 250 CMM | Thresholds of 230 CMM and 6.5 CMM/W; compare several blade concepts |
| Competitor figures are optimistic | Model is optimistic too | Report ranges; confirm by test |
| Provisional motor differs from a real one | Driver and tuning change | Choose the driver with margin; list the measurements needed |

## Next: Gate 2

1. Screen at least three original blade concepts and fix torque and RPM at each speed.
2. Build the motor parameter database and choose a reference or provisional motor.
3. Compare the motor-control options and choose the architecture.
4. Write the power and thermal budgets and fix the PCB envelope.
