# Competitive report

Retrieved 2026-12-28. **All figures are makers' claims, not measurements.** Data and source
links are in `requirements/competitors.json`; airflow comparisons are in `feasibility.md`.

| Fan | Air (CMM) | Power (W) | CMM/W | RPM | Noise claim |
|---|---|---|---|---|---|
| **Project target** | **250** | **35** | **7.14** | set at Gate 2 | ≤ 52 dB(A) |
| Atomberg Renesa Halo | 235 | 35 | 6.71 | 360 | < 58 dB |
| Atomberg Renesa Elite | 230-235 | 35 | 6.57-6.71 | 360 | < 58 dB |
| Atomberg Studio Ventra | 250 | 38 | 6.58 | 330 | < 56 dB(A) |
| Atomberg Aris | 250 | 38-41 | 6.10-6.58 | 290 | < 52 dB |
| Atomberg Aris Contour | 250 | 41 | 6.10 | 300 | < 50 dB |
| Atomberg Aris Gladius Smart (retail listing) | 250 | 41 | 6.10 | 300 | 57 dB |
| Orient Ecotech Prime CX | 220-230 | 28-32 | 6.88-8.21 | 350 | not published |
| Havells Epic Signia BLDC+ | 225 | 30 | 7.50 | 350 | not published |

## What this means

1. **Atomberg is not the efficiency leader on paper.** Orient and Havells claim more air per
   watt, at slightly lower airflow. Beating Atomberg's efficiency does not mean leading the market.
2. **No fan here claims both 250 CMM and 35 W at 1200 mm.** Atomberg reaches that pair only with
   its 1400 mm fans.
3. **Slower fans are quieter.** The quietest claims (50-52 dB) come from the fans running at
   290-300 RPM. This favours wide, slow blades, to be tested in the Gate 2 screening.
4. **At the 2026-2028 limit of 6.5 CMM/W, 250 CMM needs 38.5 W or less.** Fans listed at 41 W for
   250 CMM work out below the 5-star limit.

## Features

The premium Atomberg models offer an IR remote, boost, sleep and timer modes, and Wi-Fi,
Bluetooth, app and voice control on the "Smart" versions. Warranty is 2 to 5 years and varies
between pages for the same model. Listed prices run from about ₹6,500 (Renesa Halo) to ₹10,000
(Aris Contour), from the January 2026 brochure.

The clearest openings for this project are a documented local API, full offline control and a
controller that can be replaced without removing the blades. We found no maker advertising all three,
but did not search for that systematically.

## Conflicts between sources

- Atomberg's Aris page gives both 38 W and 41 W; its Renesa Elite page gives 230 and 235 CMM.
- Orient's page gives 28, 30 and 32 W, and 220 and 230 CMM, for one fan.
- Studio Ventra is sold in the 1200 mm range but a retail site lists it as 1250 mm.
- Aris Gladius Smart has no current page we could find on Atomberg's site.

## Not published by any maker checked

Motor efficiency, standby power, airflow at lower speeds, field reliability, manufacturing cost
and the noise test method. No values are assumed for these.
