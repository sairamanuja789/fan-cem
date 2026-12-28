# Design variants

The original fan (`mechanical/`) is the protected baseline. Each variant here has its own CAD source and its own outputs, so building
or checking one never touches the original. Motor, board and requirements are links to the project's own files.

| Variant | What it is | State |
|---|---|---|
| `lighter-wing/` | Swept, hollow three-part blades and a smooth closed hub | **Unfinished.** The CAD builds with no invalid parts, 4.93 kg against 5.19 kg. Overlap checks, spinning stress, cooling, drawings and exports are still to do |

`geometry.json` records the measured parts of each variant and the revision they came from.
To add one, copy `lighter-wing/` or `mechanical/` into a new folder here with the same layout; `scripts/fan.py status` lists it.
