"""Geometry fingerprint and regression check. Rebuilds a design from its CAD source in memory; never writes to its exports.
usage (CAD Python): geometry.py measure DESIGN OUT.json | export DESIGN DIR | compare BASE.json NEW.json | step FILE.step OUT.json | step-compare BASE.json STEP.json"""
import json, re, sys, time
from pathlib import Path
from revision import DESIGNS, revision

TOL_MM, TOL_REL = 0.01, 1e-4          # position in mm; volume and area as a share


def facts(shape):
    b = shape.bounding_box()
    r = lambda v: [round(v.X, 4), round(v.Y, 4), round(v.Z, 4)]
    return dict(solids=len(shape.solids()), faces=len(shape.faces()), valid=bool(shape.is_valid), volume_mm3=round(shape.volume, 3), area_mm2=round(shape.area, 3), min=r(b.min), max=r(b.max))


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def measure(design, export=None):
    """Rebuild a design and measure it. With export, also write a STEP file of each part and of the whole fan into that folder, for other tools to read."""
    d = DESIGNS[design] / "mechanical"; sys.path.insert(0, str(d)); t = time.time()
    import fan_model as F
    parts, ceiling = F.build()
    dens = F.M["density_g_cm3"]; out = {}
    for p in parts:
        f = facts(p["shape"]); f.update(material=p["material"], group=p["group"])
        if p["material"] in dens: f["mass_g"] = round(p["shape"].volume / 1000 * dens[p["material"]], 2)
        out[p["name"]] = f
    if export:
        from build123d import Compound, export_step
        (export / "parts").mkdir(parents=True, exist_ok=True)
        for p in parts:
            if p["name"] != "Controller board": export_step(p["shape"], str(export / "parts" / f"{slug(p['name'])}.step"))
        export_step(Compound(label=f"{design} {revision(design)}", children=[p["shape"] for p in parts]), str(export / "assembly.step"))
    total = sum(f.get("mass_g", 0) for n, f in out.items() if "Ceiling" not in n and "Suspension" not in n) + 45      # as in verify_fan.py: 45 g for the loaded board
    lo, hi = ([fn(f[k][i] for f in out.values()) for i in range(3)] for k, fn in (("min", min), ("max", max)))
    return dict(design=design, revision=revision(design), evidence="CAD model", parts=len(out), solids=sum(f["solids"] for f in out.values()), min=lo, max=hi, total_kg=round(total / 1000, 4),
                invalid=[n for n, f in out.items() if not f["valid"]], seconds=round(time.time() - t, 1), part=out)


def differences(a, b):
    """Every way b's parts differ from a's by more than the tolerances."""
    bad = [f"missing: {n}" for n in a["part"] if n not in b["part"]] + [f"new: {n}" for n in b["part"] if n not in a["part"]]
    for n, x in a["part"].items():
        y = b["part"].get(n)
        if not y: continue
        bad += [f"{n}: {k} {x[k]} -> {y[k]}" for k in ("solids", "valid", "material", "group") if k in x and k in y and x[k] != y[k]]
        bad += [f"{n}: {k} {x[k]} -> {y[k]}" for k in ("volume_mm3", "area_mm2") if abs(x[k] - y[k]) > TOL_REL * abs(x[k]) + 1e-3]
        bad += [f"{n}: {k} {x[k]} -> {y[k]}" for k in ("min", "max") if max(abs(p - q) for p, q in zip(x[k], y[k])) > TOL_MM]
    return bad


def step_differences(a, b):
    """The same test for a STEP file, matching parts by shape and position because STEP does not keep every name."""
    left, bad = dict(b["part"]), []
    for n, x in a["part"].items():
        hit = next((k for k, y in left.items() if y["solids"] == x["solids"] and y["valid"] and abs(x["volume_mm3"] - y["volume_mm3"]) <= TOL_REL * x["volume_mm3"] + 1e-3
                    and max(abs(p - q) for e in ("min", "max") for p, q in zip(x[e], y[e])) <= TOL_MM), None)
        if hit is None: bad.append(f"no match in STEP: {n}")
        else: del left[hit]
    return bad + [f"only in STEP: {k}" for k in left]


def read_step(path):
    from build123d import import_step
    s = import_step(path)
    out = {f"{i}: {c.label}": facts(c) for i, c in enumerate(s.children)}      # numbered: STEP gives identical parts, such as the blades, one shared name
    return dict(file=str(path), parts=len(out), solids=sum(f["solids"] for f in out.values()), part=out)


if __name__ == "__main__":
    job, *a = sys.argv[1:]
    if job in ("measure", "step"):
        r = measure(a[0]) if job == "measure" else read_step(a[0])
        Path(a[1]).write_text(json.dumps(r, indent=1) + "\n")
        print(json.dumps({k: v for k, v in r.items() if k != "part"}))
    elif job == "export":
        out = Path(a[1]).resolve(); out.mkdir(parents=True, exist_ok=True); r = measure(a[0], out)
        (out / "geometry.json").write_text(json.dumps(r, indent=1) + "\n")      # written last: its presence means the folder is complete
        print(json.dumps({k: v for k, v in r.items() if k != "part"}))
    elif job in ("compare", "step-compare"):
        x, y = (json.loads(Path(p).read_text()) for p in a); bad = (differences if job == "compare" else step_differences)(x, y)
        print(json.dumps(dict(same=not bad, base=x.get("revision"), new=y.get("revision", y.get("file")), parts=[x["parts"], y["parts"]], differences=bad[:20], count=len(bad)), indent=1))
        sys.exit(bool(bad))
    else: sys.exit(__doc__)
