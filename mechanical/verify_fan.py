"""Fit checks on the CAD assembly. Writes reports/gate-6/fit-checks.{json,md}. CAD geometry only, no strength or safety result."""
import csv, itertools, json, math, multiprocessing as mp, os, sys, time
from build123d import *
import fan_model as F
import blade_arm

M, ROOT = F.M, f"{F.HERE}/.."
t0 = time.time()
parts, ceiling = F.build()
board = next(p for p in parts if p["name"] == "Controller board")
mech = [p for p in parts if p is not board]
bsol = list(board["shape"].solids())
bbb = [s.bounding_box() for s in bsol]
for p in mech:
    p["solids"] = list(p["shape"].solids()); p["bbs"] = [s.bounding_box() for s in p["solids"]]
index = {p["name"]: i for i, p in enumerate(mech)}
ANT = Pos(0, -41.9, F.BOARD_BOT - 1.6) * Box(18, 6.6, 3.2)      # antenna: outer 6.6 mm of the Wi-Fi module


def touch(a, b):
    return all(getattr(a.min, k) < getattr(b.max, k) and getattr(b.min, k) < getattr(a.max, k) for k in "XYZ")


def near(a, b, d=1.5):
    return all(getattr(a.min, k) - d < getattr(b.max, k) and getattr(b.min, k) - d < getattr(a.max, k) for k in "XYZ")


def side(j):
    return (bsol, bbb) if j < 0 else (mech[j]["solids"], mech[j]["bbs"])


def overlap(i, j):
    v = 0.0
    for s, sb in zip(*side(i)):
        for q, qb in zip(*side(j)):
            if touch(sb, qb):
                r = s & q
                v += sum(x.volume for x in r.solids()) if r else 0.0
    return v


def work(job):
    t = time.time(); kind, i, j = job
    if kind == "overlap": r = overlap(i, j)
    elif kind == "cover": r = mech[index["Pod cover"]]["shape"].distance_to(bsol[i])
    elif kind == "air": r = mech[index["Stator core (reference)"]]["shape"].distance_to(mech[index["Magnets (reference)"]]["solids"][i])
    elif kind == "gap": r = min(a.distance_to(b) for a, ab in zip(*side(i)) for b, bb in zip(*side(j)) if near(ab, bb))
    elif kind == "antenna": r = ANT.distance_to(mech[i]["shape"])
    return job, r, time.time() - t


def main():
    pairs = list(itertools.combinations(range(len(mech)), 2)) + [(i, -1) for i in range(len(mech))]
    # pairs whose bounding boxes do not meet cannot overlap
    live = [("overlap", i, j) for i, j in pairs if any(touch(x, y) for x in side(i)[1] for y in side(j)[1])]
    metal = [i for i, p in enumerate(mech) if p["material"] in ("steel", "aluminium", "winding", "magnet") and min(b.min.Z for b in p["bbs"]) < 30]
    spinning, fixed = ([i for i, p in enumerate(mech) if p["group"] == g] for g in ("rotating", "stationary"))
    gaps = [("gap", i, j) for i in spinning for j in fixed if (mech[i]["name"][:7], mech[j]["name"][:8]) != ("Magnets", "Stator c") and any(near(x, y) for x in side(i)[1] for y in side(j)[1])]
    jobs = gaps + live + [("cover", i, 0) for i in range(len(bsol))] + [("air", i, 0) for i in range(3)] + [("antenna", i, 0) for i in metal]
    with mp.get_context("spawn").Pool(4) as pool:      # fork deadlocks the CAD kernel's threads
        res = pool.map(work, jobs, chunksize=1)
    for j, r, t in sorted(res, key=lambda r: -r[2])[:4]:
        print(f"  slow job {t:.1f}s {j[0]} {mech[j[1]]['name'] if j[0] in ('overlap', 'gap') else j[1]} / {mech[j[2]]['name'] if j[0] in ('overlap', 'gap') and j[2] >= 0 else j[2]}")
    dist = lambda k: [(r, j[1]) for j, r, t in res if j[0] == k]
    clash = [(mech[j[1]]["name"], "Controller board" if j[2] < 0 else mech[j[2]]["name"], round(r, 2)) for j, r, t in res if j[0] == "overlap" and r > 0.05]

    L, dens = M["limits"], M["density_g_cm3"]
    k = max(range(len(bsol)), key=lambda i: bbb[i].size.X * bbb[i].size.Y)
    zs = (bbb[k].min.Z, bbb[k].max.Z)
    comp = [b for i, b in enumerate(bbb) if i != k]
    lowest = min(b.min.Z for b in comp)
    below = min(b.min.Z for b in mech[index["Lower housing"]]["bbs"])
    pod_top = max(b.max.Z for p in mech if p["name"].startswith("Pod") for b in p["bbs"])
    wire_room = M["pod"]["top"] - M["pod"]["top_t"] - (F.BOARD_TOP + 16.5)       # 16.5 mm: mated height in the JST VH drawing
    ant, who = min((r, mech[i]["name"]) for r, i in dist("antenna"))
    mass = {p["name"]: p["shape"].volume / 1000 * dens[p["material"]] for p in mech}
    spin = sum(mass[p["name"]] for p in mech if p["group"] == "rotating")
    total = sum(v for n, v in mass.items() if "Ceiling" not in n and "Suspension" not in n) + 45      # 45 g: loaded board, estimate
    lens = min((b for b in comp if b.center().X > 20 and 10 < b.center().Y < 22), key=lambda b: b.min.Z).center()
    offs = math.hypot(lens.X - M["pod"]["ir_xy"][0], lens.Y - M["pod"]["ir_xy"][1])
    tight = min((r, f"{mech[j[1]]['name']} / {mech[j[2]]['name']}") for j, r, t in res if j[0] == "gap")
    arm_rows, arm = blade_arm.report()
    sweep = 2 * max(math.hypot(v.X, v.Y) for k in (1, 2, 3) for v in mech[index[f"Blade {k}"]]["shape"].tessellate(0.05, 0.1)[0])
    rows = [
        ("Overlapping part pairs", len(clash), "=", 0, ""),
        ("Invalid solids", sum(not p["shape"].is_valid for p in mech), "=", 0, ""),
        ("Board height in the pod, error", max(abs(zs[1] - F.BOARD_TOP), abs(zs[0] - F.BOARD_BOT)), "<=", 0.1, "mm"),
        ("Air gap, stator to magnets", min(dist("air"))[0], ">=", L["rotor_gap_min"], "mm"),
        (f"Smallest other gap, spinning to fixed ({tight[1].lower()})", tight[0], ">=", L["spin_gap_min"], "mm"),
        ("Gap, spinning housing to fixed pod", below - pod_top, ">=", L["pod_gap_min"], "mm"),
        ("Board and parts to pod cover, nearest", min(dist("cover"))[0], ">=", L["board_to_wall_min"], "mm"),
        ("Tallest part to cover floor", lowest - F.FLOOR_IN, ">=", L["cover_to_parts_min"], "mm"),
        ("Room above the mated plugs for bending wires", wire_room, ">=", 8, "mm"),
        (f"Antenna to nearest metal in the fan ({who.lower()})", ant, ">=", L["antenna_to_metal_min"], "mm"),
        ("Blade sweep, error", abs(sweep - F.B["sweep_mm"]), "<=", 0.5, "mm"),
        ("Thinnest blade wall over the arm", F.blade_skin(), ">=", L["blade_skin_min"], "mm"),
        ("Infrared lens to window centre", offs, "<=", 2.5, "mm"),
        ("Blade bending frequency, times per turn at top speed (estimate)", min(r[3] / r[2] for r in arm_rows), ">=", L["flap_per_rev_min"], "x"),
        ("Closest any speed comes to 1-6 blade vibrations per turn (estimate)", min(abs(r[3] / r[2] - h) / h * 100 for r in arm_rows for h in range(1, 7)), ">=", L["flap_clear_percent"], "%"),
        ("Arm stress from weight and spin (estimate)", arm["stress_mpa"], "<=", L["arm_stress_max_mpa"], "MPa"),
        ("Total mass with solid blades", total / 1000, "<=", L["mass_max_kg"], "kg"),
    ]
    ok = lambda v, op, l: v == l if op == "=" else v >= l - 1e-6 if op == ">=" else v <= l + 1e-6
    out = [dict(check=a, value=round(float(v), 3), op=op, limit=l, unit=u, ok=bool(ok(v, op, l))) for a, v, op, l, u in rows]
    dst = f"{ROOT}/reports/gate-6"; os.makedirs(dst, exist_ok=True)
    json.dump(dict(checks=out, clashes=clash, flap=[[str(r[0]), round(float(r[3] / r[2]), 2)] for r in arm_rows], mass_g={n: round(v, 1) for n, v in mass.items()}, rotating_kg=round(spin / 1000, 2), total_kg=round(total / 1000, 2)),
              open(f"{dst}/fit-checks.json", "w"), indent=1)
    groups = {}
    for p in mech: groups.setdefault(p["name"].rstrip(" 0123456789") if p["name"][-1].isdigit() else p["name"], []).append(p)
    SPEC = {"Shaft (fixed, hollow)": "17 mm steel tube, 10 mm bore", "Bearing 6203 upper": "6203, 17 x 40 x 12, shielded", "Bearing 6203 lower": "6203, 17 x 40 x 12, shielded", "Retaining ring": "DIN 471, 17 x 1",
            "Blade screws": "Set per blade: 4 x M5 x 16 with nut (arm to housing), 3 x M5 through-screw (blade to arm)", "Pod screw": "M3 x 8", "Cover screw": "M3 x 35", "Board screw": "M3 x 10",
            "Shaft bolt": "M6 x 40 with locknut", "Downrod bolt (reference)": "M6 x 40 with split pin", "Suspension bolt (reference)": "M10 x 44 with split pin", "Downrod": "26.7 x 2.6 mm steel tube"}
    with open(f"{ROOT}/manufacturing/bom/mechanical-bom.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["Part", "Qty", "Material", "Mass each (g, CAD)", "Specification"])
        for n, ps in groups.items(): w.writerow([n, len(ps), ps[0]["material"], round(mass[ps[0]["name"]], 1), SPEC.get(n, "Made to the CAD model")])
    word = {">=": "at least", "<=": "at most", "=": "exactly"}
    md = ["# Mechanical fit checks", "", "Measured on the CAD model, with KiCad's 3D export of the real board fitted in the pod. They show that the parts fit together on screen. "
          "They say nothing about strength, balance, heat or safety when hung from a ceiling.", "", "| Check | Result | Limit | |", "|---|---|---|---|"]
    md += [f"| {o['check']} | {o['value']:g} {o['unit']} | {word[o['op']]} {o['limit']:g} {o['unit']} | {'pass' if o['ok'] else '**FAIL**'} |" for o in out]
    if clash: md += ["", "Overlaps: " + "; ".join(f"{a} / {b} ({v} mm3)" for a, b, v in clash)]
    md += ["", f"{len(pairs)} part pairs were tested for overlap. Spinning mass is about {spin / 1000:.1f} kg."]
    open(f"{dst}/fit-checks.md", "w").write("\n".join(md) + "\n")
    for o in out: print("pass" if o["ok"] else "FAIL", o["value"], o["unit"], o["op"], o["limit"], "|", o["check"])
    for c in clash[:30]: print("  overlap", c)
    print(f"{len(pairs)} pairs, {len(live)} needed solid checks; board z {zs[0]:.2f}..{zs[1]:.2f}; {time.time() - t0:.0f} s")
    return all(o["ok"] for o in out)


if __name__ == "__main__":
    sys.exit(not main())
