"""Second opinion on the geometry from FreeCAD, a separate program: volumes, sizes, validity, mass and part-to-part overlap, read from the exported STEP files.
usage: freecadcmd freecad_check.py --pass CAD_FOLDER OUT.json I N   (scripts/fan.py runs N of these side by side, each testing every Nth pair)"""
import itertools, json, os, sys, time
import FreeCAD, Part

cad, dst, I, N = sys.argv[-4:]; I, N = int(I), int(N); t = time.time()
ref = json.load(open(f"{cad}/geometry.json")); import re
slug = lambda n: re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")
rows, solids, bad = {}, {}, []
for n, a in ref["part"].items():
    f = f"{cad}/parts/{slug(n)}.step"
    if not os.path.exists(f): continue                 # the circuit board is only in the assembly file
    s = Part.read(f); b = s.BoundBox; solids[n] = s.Solids
    lo, hi = [b.XMin, b.YMin, b.ZMin], [b.XMax, b.YMax, b.ZMax]
    dv = abs(s.Volume - a["volume_mm3"]) / a["volume_mm3"]
    c = s.CenterOfGravity if hasattr(s, "CenterOfGravity") else s.Solids[0].CenterOfGravity
    rows[n] = dict(valid=s.isValid(), solids=len(s.Solids), volume_mm3=round(s.Volume, 3), volume_error=round(dv, 7), centre=[round(v, 3) for v in c], mass_g=round(s.Volume / a["volume_mm3"] * a.get("mass_g", 0), 2))
    if not s.isValid(): bad.append(f"{n}: not valid")
    if len(s.Solids) != a["solids"]: bad.append(f"{n}: {len(s.Solids)} solids, CAD has {a['solids']}")
    if dv > 1e-4: bad.append(f"{n}: volume differs by {dv:.2%}")
    # FreeCAD's box may be slightly loose on curved faces, never tight
    if any(p > q + .01 for p, q in zip(lo, a["min"])) or any(p < q - .01 for p, q in zip(hi, a["max"])): bad.append(f"{n}: box is smaller than in CAD")
clash, tested = [], 0
meet = [(n, m, [(a, b) for a in A for b in B if a.BoundBox.intersect(b.BoundBox)]) for (n, A), (m, B) in itertools.combinations(solids.items(), 2)]
meet = sorted((x for x in meet if x[2]), key=lambda x: -sum(len(a.Faces) + len(b.Faces) for a, b in x[2]))[I::N]      # biggest first, so the shares are even
for n, m, touching in meet:
    tested += len(touching); v = sum(a.common(b).Volume for a, b in touching)
    if v > .05: clash.append([n, m, round(v, 2)])
g = lambda grp: [(r["mass_g"], r["centre"]) for n, r in rows.items() if ref["part"][n]["group"] == grp]
spin = g("rotating"); M = sum(m for m, _ in spin); off = [sum(m * c[i] for m, c in spin) / M for i in range(3)]
out = dict(tool="FreeCAD " + ".".join(FreeCAD.Version()[:3]), revision=ref["revision"], design=ref["design"], evidence="CAD model", parts=len(rows), problems=bad, overlaps=clash, solid_pairs_tested=tested,
           rotating_g=round(M, 1), rotor_centre_mm=[round(v, 4) for v in off], imbalance_g_mm=round(M * (off[0] ** 2 + off[1] ** 2) ** .5, 2), seconds=round(time.time() - t, 1), part=rows)
json.dump(out, open(dst, "w"), indent=1)
print("RESULT", json.dumps({k: v for k, v in out.items() if k != "part"})); sys.stdout.flush()
os._exit(0)
