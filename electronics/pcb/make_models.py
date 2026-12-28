"""Simple 3D bodies for five parts that have no STEP model in KiCad. Sizes are from the makers' drawings."""
import os
from build123d import *
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
BLACK, WHITE, METAL, GREY = Color(0.08, 0.08, 0.09), Color(0.93, 0.92, 0.86), Color(0.78, 0.78, 0.76), Color(0.75, 0.73, 0.7)


def box(x1, x2, y1, y2, z1, z2, color, label):
    b = Pos((x1 + x2) / 2, (y1 + y2) / 2, (z1 + z2) / 2) * Box(x2 - x1, y2 - y1, z2 - z1)
    b.color, b.label = color, label
    return b


def save(name, parts):
    export_step(Compound(label=name, children=parts), f"{OUT}/{name}.step")
    print(name, "ok")

# TI PWP0024J: body 4.4 x 7.8, 1.2 max height, 6.4 across the leads, 0.65 pitch
legs = [box(s * 2.2 if s > 0 else -3.2, 3.2 if s > 0 else -2.2, y - 0.12, y + 0.12, 0, 0.6, METAL, "lead") for s in (-1, 1) for y in [-3.575 + 0.65 * i for i in range(12)]]
save("HTSSOP-24", [box(-2.2, 2.2, -3.9, 3.9, 0.1, 1.15, BLACK, "body")] + legs)
# JST VH top entry: width B = 7.86 / 11.82, depth 8.5, 10.9 high; footprint y is down, so STEP y is flipped
for n, b in ((2, 7.86), (3, 11.82)):
    cx = 3.96 * (n - 1) / 2
    parts = [box(cx - b / 2, cx + b / 2, -4.8, 3.7, 0, 3.0, WHITE, "base"), box(cx - b / 2, cx + b / 2, -4.8, -3.4, 3.0, 10.9, WHITE, "lock wall")]
    parts += [box(3.96 * i - 0.57, 3.96 * i + 0.57, -0.57, 0.57, -3.4, 8.5, METAL, "pin") for i in range(n)]
    save(f"JST_VH_{n}", parts)
# Littelfuse NANO2: 6.1 x 2.69 x 2.69
save("NANO2", [box(-1.55, 1.55, -1.3, 1.3, 0.05, 2.65, WHITE, "body"), box(-3.05, -1.55, -1.345, 1.345, 0, 2.69, METAL, "cap"), box(1.55, 3.05, -1.345, 1.345, 0, 2.69, METAL, "cap")])
# TSOP382xx with leads bent 90 degrees so the lens points away from the board. Body back sits 7 mm above it.
Z = 7.0
body = [box(0.04, 5.04, -8.6, -1.65, Z, Z + 2.8, BLACK, "body")]
dome = Pos(2.54, -7.2, Z + 2.8) * Sphere(2.0) + Pos(2.54, -4.4, Z + 2.8) * Rot(90, 0, 0) * Cylinder(2.0, 5.5)
dome &= Pos(2.54, -5, Z + 2.8 + 2) * Box(6, 9, 4)
dome.color, dome.label = BLACK, "lens"
leads = [box(2.54 * i - 0.25, 2.54 * i + 0.25, -0.25, 0.25, -3, Z + 1.45, METAL, "lead") for i in range(3)] + [box(2.54 * i - 0.25, 2.54 * i + 0.25, -1.7, 0.25, Z + 0.95, Z + 1.45, METAL, "lead") for i in range(3)]
save("TSOP382_LensOut", body + [dome] + leads)
