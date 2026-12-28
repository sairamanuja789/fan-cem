"""Parametric mounting plate: build, export, re-import, compare with hand calculation."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from build123d import (Box, BuildPart, GridLocations, Hole, export_step, export_stl,
                       import_step)

L, W, T, D, EDGE = 60.0, 40.0, 3.0, 3.2, 5.0
out = Path(sys.argv[1])

with BuildPart() as plate:
    Box(L, W, T)
    with GridLocations(L - 2 * EDGE, W - 2 * EDGE, 2, 2):
        Hole(D / 2)

export_step(plate.part, str(out / "plate.step"))
export_stl(plate.part, str(out / "plate.stl"), tolerance=0.01, angular_tolerance=0.05)

expected = L * W * T - 4 * math.pi * (D / 2) ** 2 * T
again = import_step(str(out / "plate.step"))
box = again.bounding_box().size

raw = (out / "plate.stl").read_bytes()
if raw[:5] == b"solid" and b"facet normal" in raw[:400]:
    pts = np.array([line.split()[1:] for line in raw.decode().splitlines()
                    if line.strip().startswith("vertex")], dtype=float).reshape(-1, 3, 3)
else:
    n = int.from_bytes(raw[80:84], "little")
    rec = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    pts = np.frombuffer(raw, rec, n, 84)["v"].astype(float)
mesh_volume = abs(np.einsum("ij,ij->i", pts[:, 0], np.cross(pts[:, 1], pts[:, 2])).sum() / 6)

checks = {
    "valid_solid": bool(again.is_valid) and len(again.solids()) == 1,
    "step_volume": abs(again.volume / expected - 1) < 1e-3,
    "bounding_box": all(abs(a - b) < 1e-3 * b for a, b in zip((box.X, box.Y, box.Z), (L, W, T))),
    "stl_volume": abs(mesh_volume / expected - 1) < 1e-3,
}
checks = {name: bool(ok) for name, ok in checks.items()}  # numpy booleans are not JSON types
print(json.dumps({"expected_mm3": round(expected, 3), "step_mm3": round(again.volume, 3),
                  "stl_mm3": round(mesh_volume, 3), "checks": checks}))
sys.exit(0 if all(checks.values()) else 1)
