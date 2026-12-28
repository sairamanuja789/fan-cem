"""CAD exports. Run one job per process: assembly | stl | mesh | drawings-data | dxf"""
import json, math, os, sys, struct, time
from build123d import *
import fan_model as F
H, job, t0 = F.HERE, sys.argv[1], time.time()

EXPLODE = {   # vertical offset for the exploded view; blades also move outward
    "Shaft (fixed, hollow)": 0, "Stator hub": 0, "Stator core (reference)": 0, "Windings (reference)": 0, "Magnets (reference)": 60, "Rotor ring": 60, "Upper housing": 125,
    "Lower housing": -75, "Bearing 6203 upper": 95, "Bearing spacer upper": 78, "Bearing spacer lower": -28, "Retaining ring 1": 135, "Retaining ring 2": -85, "Retaining ring 3": -112, "Bearing 6203 lower": -48, "Pod carrier plate": -105, "Pod upper housing": -130, "Controller board": -190,
    "Pod cover": -235, "Infrared window": -262, "Light guide": -262, "Coupler": 150, "Downrod": 175, "Canopy": 190, "Shaft bolt 1": 150, "Shaft bolt 2": 150,
    "Downrod bolt (reference)": 175, "Ceiling bracket (reference)": 235, "Suspension bolt (reference)": 235}


def offset(name):
    if name in EXPLODE: return (0, 0, EXPLODE[name])
    if name.startswith("Blade"):
        k = int(name[-1]) - 1; a = math.radians(120 * k); d = 60 if name.startswith("Blade arm") else 130 if "screws" not in name else 60
        return (d * math.cos(a), d * math.sin(a), 30 if "screws" not in name else 75)
    if name.startswith("Pod screw"): return (0, 0, -85)
    if name.startswith("Board screw"): return (0, 0, -212)
    if name.startswith("Cover screw"): return (0, 0, -290)
    raise KeyError(name)


if job == "assembly":
    parts, _ = F.build()
    asm = Compound(label="BLDC ceiling fan, test design", children=[p["shape"] for p in parts])
    export_step(asm, f"{H}/assemblies/fan-assembly.step")
    export_gltf(asm, f"{H}/assemblies/fan-assembly.glb", binary=True, linear_deflection=0.25, angular_deflection=0.35)
elif job == "exploded":
    parts, _ = F.build()
    export_step(Compound(label="Exploded", children=[Pos(*offset(p["name"])) * p["shape"] for p in parts]), f"{H}/assemblies/fan-exploded.step")
elif job == "stl":
    parts, _ = F.build(board=False)
    names = {"Pod upper housing": "pod-upper", "Pod cover": "pod-cover", "Pod carrier plate": "pod-carrier", "Infrared window": "ir-window", "Blade 1": "blade", "Blade arm 1": "blade-arm",
             "Upper housing": "housing-upper", "Lower housing": "housing-lower", "Canopy": "canopy", "Coupler": "coupler"}
    for p in parts:
        if (n := names.get(p["name"])):
            d = f"{H}/{'enclosure' if n[:3] in ('pod', 'ir-') else 'parts'}"; os.makedirs(d, exist_ok=True)
            export_stl(p["shape"], f"{d}/{n}.stl", tolerance=0.05, angular_tolerance=0.2); export_step(p["shape"], f"{d}/{n}.step")
elif job == "mesh":        # compact mesh for the picture renderer
    parts, ceiling = F.build(board=False)
    out, blob = [], bytearray()
    for p in parts:
        v, tri = p["shape"].tessellate(0.12 if p["name"].startswith("Blade") else 0.08, 0.2)
        vb = struct.pack(f"<{3 * len(v)}f", *(c for q in v for c in (q.X, q.Y, q.Z))); ib = struct.pack(f"<{3 * len(tri)}I", *(i for t in tri for i in t))
        out.append(dict(name=p["name"], group=p["group"], colour=p["colour"], rgb=F.C[p["colour"]], v=[len(blob), 3 * len(v)], i=[len(blob) + len(vb), 3 * len(tri)], explode=offset(p["name"])))
        blob += vb + ib
    d = sys.argv[2]; os.makedirs(d, exist_ok=True)
    open(f"{d}/fan.bin", "wb").write(blob); json.dump(dict(parts=out, board_z=F.BOARD_TOP, board_explode=EXPLODE["Controller board"], ceiling=ceiling), open(f"{d}/fan.json", "w"))
elif job == "dxf":
    parts, _ = F.build(board=False)
    get = lambda n: next(p["shape"] for p in parts if p["name"] == n)
    def dxf(name, faces):
        e = ExportDXF(unit=Unit.MM)
        for f in faces: e.add_shape(f)
        e.write(f"{H}/enclosure/{name}.dxf")
    r = F.PCB["diameter_mm"] / 2
    dxf("board-outline", [Circle(r) - [Pos(x, -y) * Circle(1.6) for x, y in F.HOLES]])
    z = F.PO["top"] - F.PO["top_t"] - 2
    dxf("pod-carrier", [Pos(0, 0, -z) * f for f in section(get("Pod carrier plate"), Plane.XY.offset(z)).faces()])
print(job, "done in", round(time.time() - t0, 1), "s")
