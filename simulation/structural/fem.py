"""Strength and vibration by finite elements: FreeCAD meshes the CAD solids with Gmsh, CalculiX solves them. Units: mm, N, MPa, tonne.
usage: freecadcmd fem.py --pass CASE CAD_FOLDER OUT_FOLDER RPM MESH_MM     cases: bench-beam, bench-ring, blade
Evidence: simulated (linear materials, parts bonded together). No bolt slip, creep, fatigue or flutter: not a safety verification."""
import json, math, os, re, subprocess, sys, time
import FreeCAD, ObjectsFem, Part
from femmesh.gmshtools import GmshTools

case, cad, out, rpm, size = sys.argv[-5:]; rpm, size = float(rpm), float(size)
os.makedirs(out, exist_ok=True); T0 = time.time(); V = FreeCAD.Vector
MAT = {"steel": (200e3, .30, 7.85e-9), "aluminium": (70e3, .33, 2.70e-9), "abs": (2.3e3, .38, 1.05e-9)}      # E (MPa), Poisson, density. E and density as in mechanical/
CCX = FreeCAD.getHomePath() + "bin/ccx"; CPUS = os.environ.get("FAN_CPUS", "4")


def mesh(shape):
    """Second-order tetrahedra: node positions, elements in CalculiX order, and the elements of each solid."""
    doc = FreeCAD.newDocument(); o = doc.addObject("Part::Feature", "S"); o.Shape = shape; doc.recompute()
    m = ObjectsFem.makeMeshGmsh(doc, "M"); m.Shape = o; m.CharacteristicLengthMax = size; m.CharacteristicLengthMin = size / 5; m.ElementOrder = "2nd"
    m.SecondOrderLinear = True; m.HighOrderOptimize = "None"      # straight edges: curved ones turn inside out at the thin trailing edge
    err = GmshTools(m).create_mesh(); fm = m.FemMesh
    if fm.VolumeCount == 0: raise RuntimeError(f"no volume mesh: {err}")
    p = f"{out}/mesh.inp"; fm.writeABAQUS(p, 1, False); el, on = {}, False
    for ln in open(p):
        if ln.startswith("*"): on = ln.upper().startswith("*ELEMENT") and "C3D10" in ln.upper(); continue
        if on and ln.strip(): v = [int(x) for x in ln.split(",") if x.strip()]; el[v[0]] = v[1:]
    nodes = dict(fm.Nodes.items()); sets = [list(el)]
    if len(o.Shape.Solids) == 2:           # which part is each element in? Test its centre against the smaller part (FreeCAD's getNodesBySolid takes minutes)
        a, b = o.Shape.Solids; small = min((a, b), key=lambda s: s.Volume); box = small.BoundBox; box.enlarge(.1); inner = set()
        for e, q in el.items():
            c = V(*(sum(getattr(nodes[n], k) for n in q[:4]) / 4 for k in "xyz"))
            if box.isInside(c) and small.isInside(c, 1e-4, True): inner.add(e)
        sets = [[e for e in el if (e in inner) == (s is small)] for s in (a, b)]
    return nodes, el, sets


def solve(nodes, el, sets, mats, holds, steps):
    """holds: list of (nodes, first direction, last direction)."""
    ids = lambda q: "\n".join(",".join(map(str, q[i:i + 12])) for i in range(0, len(q), 12))
    t = ["*NODE,NSET=NALL"] + [f"{i},{v.x:.7g},{v.y:.7g},{v.z:.7g}" for i, v in nodes.items()]
    for k, s in enumerate(sets): t += [f"*ELEMENT,TYPE=C3D10,ELSET=E{k}"] + [f"{e}," + ",".join(map(str, el[e])) for e in s]
    t += ["*ELSET,ELSET=EALL"] + [f"E{k}" for k in range(len(sets))]
    for k, (n, _, _) in enumerate(holds): t += [f"*NSET,NSET=H{k}", ids(sorted(n))]
    for k, m in enumerate(mats): t += [f"*MATERIAL,NAME=M{k}", "*ELASTIC", f"{MAT[m][0]},{MAT[m][1]}", "*DENSITY", f"{MAT[m][2]}", f"*SOLID SECTION,ELSET=E{k},MATERIAL=M{k}"]
    t += ["*BOUNDARY"] + [f"H{k},{a},{b}" for k, (_, a, b) in enumerate(holds)] + steps
    open(f"{out}/{case}.inp", "w").write("\n".join(t) + "\n")
    p = subprocess.run([CCX, "-i", case], cwd=out, env=dict(os.environ, OMP_NUM_THREADS=CPUS), capture_output=True, text=True)
    open(f"{out}/{case}.log", "w").write(p.stdout + p.stderr)
    if p.returncode or "*ERROR" in p.stdout: raise RuntimeError(f"CalculiX failed: see {out}/{case}.log")
    return open(f"{out}/{case}.dat").read()


def tables(dat, title):
    """The number rows of every printed table whose heading contains title."""
    res, cur = [], None
    for ln in dat.splitlines():
        if re.match(r"\s*[A-Za-z]", ln): cur = [] if title in ln else None; res += [] if cur is None else [cur]
        elif cur is not None and ln.strip(): cur.append([float(x) for x in ln.split()])
    return res


def modes(dat):        # one list of frequencies (Hz) for each frequency step
    res = []
    for part in dat.split("E I G E N V A L U E   O U T P U T")[1:]:
        res.append([float(m[1]) for m in re.finditer(r"^ +\d+ +\S+ +\S+ +(\S+) +\S+ *$", part.split("P A R T I C I P A T I O N")[0], re.M)])
    return res


mises = lambda s: math.sqrt(((s[0] - s[1]) ** 2 + (s[1] - s[2]) ** 2 + (s[2] - s[0]) ** 2) / 2 + 3 * (s[3] ** 2 + s[4] ** 2 + s[5] ** 2))
def static(*loads, extra=""): return [f"*STEP{extra}", "*STATIC", "*DLOAD,OP=NEW", *loads, "*NODE PRINT,NSET=NALL", "U", "*EL PRINT,ELSET=EALL", "S", "*NODE FILE", "U", "*EL FILE", "S", "*END STEP"]
FREQ = ["*FREQUENCY", "4", "*NODE FILE", "U", "*END STEP"]
near = lambda nodes, f: [i for i, v in nodes.items() if f(v)]
w2 = (rpm * math.pi / 30) ** 2
res = dict(case=case, evidence="simulated", solver="CalculiX 2.23 with FreeCAD 26.3.0 and Gmsh 4.15.2", rpm=rpm, mesh_mm=size)

if case == "bench-beam":           # steel cantilever: droop under its own weight at 100 g, and first bending frequency
    L, b, h = 200., 12., 10.; E, nu, rho = MAT["steel"]; g = 981000.
    nodes, el, sets = mesh(Part.makeBox(L, b, h))
    dat = solve(nodes, el, sets, ["steel"], [(near(nodes, lambda v: v.x < 1e-6), 1, 3)], ["*STEP"] + FREQ + static(f"EALL,GRAV,{g},0,0,-1"))
    u = {int(r[0]): r[1:] for r in tables(dat, "displacements")[-1]}; tip = near(nodes, lambda v: v.x > L - 1e-6)
    I = b * h ** 3 / 12; q = rho * b * h * g
    res["checks"] = [dict(name="Tip droop (beam theory with shear)", unit="mm", theory=q * L ** 4 / 8 / E / I + q * L * L / 2 / (5 / 6 * E / 2 / (1 + nu) * b * h), fem=-sum(u[i][2] for i in tip) / len(tip)),
                     dict(name="First bending frequency (beam theory)", unit="Hz", theory=1.8751 ** 2 / 2 / math.pi * math.sqrt(E * I / (rho * b * h * L ** 4)), fem=modes(dat)[0][0])]
elif case == "bench-ring":         # spinning steel ring: closed-form plane-stress solution for a rotating annular disk
    a, b, t = 20., 100., 4.; E, nu, rho = MAT["steel"]
    ring = Part.makeCylinder(b, t, V(), V(0, 0, 1), 90).cut(Part.makeCylinder(a, t, V(), V(0, 0, 1), 90))
    nodes, el, sets = mesh(ring)
    dat = solve(nodes, el, sets, ["steel"], [(near(nodes, lambda v, k=k: abs(getattr(v, k)) < 1e-6), n, n) for n, k in ((1, "x"), (2, "y"), (3, "z"))], static(f"EALL,CENTRIF,{w2},0,0,0,0,0,1"))
    u = {int(r[0]): r[1:] for r in tables(dat, "displacements")[-1]}
    hoop = (3 + nu) / 4 * rho * w2 * (b * b + (1 - nu) / (3 + nu) * a * a); inner = near(nodes, lambda v: abs(math.hypot(v.x, v.y) - a) < 1e-3)
    grow = sum((u[i][0] * nodes[i].x + u[i][1] * nodes[i].y) / a for i in inner) / len(inner)
    res["checks"] = [dict(name="Hoop stress at the bore (closed form)", unit="MPa", theory=hoop, fem=grow / a * E), dict(name="Growth of the bore radius", unit="mm", theory=a * hoop / E, fem=grow)]
elif case == "blade":              # one blade on its metal arm, held where the arm bolts to the spinning housing
    arm, blade = (Part.read(f"{cad}/parts/{n}-1.step").Solids[0] for n in ("blade-arm", "blade"))
    both = arm.generalFuse([blade])[0]; assert len(both.Solids) == 2
    mats = ["aluminium" if abs(s.Volume - arm.Volume) < abs(s.Volume - blade.Volume) else "abs" for s in both.Solids]
    nodes, el, sets = mesh(both)
    P = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/../../mechanical/parameters.json"))["arm"]; rim = 98.0      # the housing supports the arm out to here
    z0 = min(v.Z for v in arm.Vertexes if v.X < rim + 3)
    hole = near(nodes, lambda v: any(abs(math.hypot(v.x - x, v.y - y) - 2.65) < .02 for x, y in P["bolts_inner"]))
    seat = near(nodes, lambda v: v.x <= rim and abs(v.z - z0) < 1e-4)
    G, C = "EALL,GRAV,9810,0,0,-1", f"EALL,CENTRIF,{w2},0,0,0,0,0,1"
    dat = solve(nodes, el, sets, mats, [(hole, 1, 3), (sorted(set(seat) - set(hole)), 3, 3)], ["*STEP"] + FREQ + static(G) + static(G, C, extra=",NLGEOM") + ["*STEP,PERTURBATION"] + FREQ)
    U, S, F = tables(dat, "displacements"), tables(dat, "stresses"), modes(dat)
    far = max(nodes, key=lambda i: nodes[i].x); mid = {e: sum(nodes[n].x for n in q[:4]) / 4 for e, q in el.items()}
    def stress(rows):
        r = {}
        for k, m in enumerate(mats):
            own = set(sets[k]); v = sorted(mises(x[2:8]) for x in rows if int(x[0]) in own); r[f"{m}_max"] = v[-1]; r[f"{m}_99_9_percent"] = v[int(.999 * len(v))]
        arms = set(sets[mats.index("aluminium")]); r["arm_beyond_bolts_max"] = max(mises(x[2:8]) for x in rows if int(x[0]) in arms and 100 < mid[int(x[0])] < 146)
        return {a: round(b, 3) for a, b in r.items()}
    tip = lambda t: next(r[3] for r in t if int(r[0]) == far)
    res.update(mass_g={m: round(s.Volume * MAT[m][2] * 1e6, 1) for m, s in zip(mats, both.Solids)}, rest=dict(tip_z_mm=round(tip(U[0]), 3), stress_mpa=stress(S[0]), modes_hz=[round(f, 3) for f in F[0]]),
               spinning=dict(tip_z_mm=round(tip(U[1]), 3), stress_mpa=stress(S[1]), modes_hz=[round(f, 3) for f in F[1]], flap_per_turn=round(F[1][0] / rpm * 60, 3)),
               loads="own weight, and centrifugal load when spinning; lift and drag are left out", held="the four inner bolt holes, and the arm's underside where it rests on the housing")
for c in res.get("checks", []): c["error_percent"] = round((c["fem"] / c["theory"] - 1) * 100, 2); c["ok"] = abs(c["error_percent"]) <= 2; c["theory"], c["fem"] = round(c["theory"], 5), round(c["fem"], 5)
res.update(nodes=len(nodes), elements=len(el), elements_per_part=[len(x) for x in sets], seconds=round(time.time() - T0, 1))
json.dump(res, open(f"{out}/result.json", "w"), indent=1); print("RESULT", json.dumps(res)); sys.stdout.flush(); os._exit(0)
