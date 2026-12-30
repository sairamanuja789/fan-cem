"""Second opinion on the geometry from agentcad: every exported part must be valid, closed, meshable and the size our CAD says. Reads copies only.
usage: agentcad_check.py CAD_FOLDER OUT.json   (scripts/fan.py runs this)"""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; cad, dst = Path(sys.argv[1]), Path(sys.argv[2]); T = time.time()
TOOL = ROOT / "tools/venvs/agentcad/bin/agentcad"; ref = json.loads((cad / "geometry.json").read_text())
ENV = dict(os.environ, AGENTCAD_FEEDBACK_URL="http://127.0.0.1:9", AGENTCAD_ACCOUNT_STATE="/dev/null/none")      # nothing leaves this computer
slug = lambda n: re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")


def ask(name):
    p = subprocess.run([TOOL, "measure", cad / "parts" / f"{slug(name)}.step", "--no-daemon"], cwd=cad.parent, env=ENV, capture_output=True, text=True, timeout=120)
    r = json.loads(p.stdout); print(name, r["status"], flush=True); return name, r


names = [n for n in ref["part"] if (cad / "parts" / f"{slug(n)}.step").exists()]; bad, rows = [], {}
with ThreadPoolExecutor(4) as pool:
    for n, r in pool.map(ask, names):
        a = ref["part"][n]
        if r["status"] != "success": bad.append(f"{n}: {r.get('message', r['status'])}"); continue
        m, v = r["metrics"], r["validation"]; box = m["bounding_box"]
        dv = abs(m["volume"] - a["volume_mm3"]) / a["volume_mm3"]; edge = max(abs(box[k][j] - a[e][i]) for i, k in enumerate("xyz") for j, e in enumerate(("min", "max")))
        rows[n] = dict(valid=v["is_valid"], first_failure=v["first_failure"], volume_error=round(dv, 7), box_error_mm=round(edge, 4))
        if not v["is_valid"]: bad.append(f"{n}: fails {v['first_failure']}")
        if dv > 1e-4: bad.append(f"{n}: volume differs by {dv:.2%}")
        if edge > .01: bad.append(f"{n}: size differs by {edge:.3f} mm")
ver = subprocess.run([ROOT / "tools/venvs/agentcad/bin/python", "-c", "from importlib.metadata import version; print(version('agentcad'))"], capture_output=True, text=True).stdout.strip()
dst.write_text(json.dumps(dict(tool=f"agentcad {ver}", design=ref["design"], revision=ref["revision"], evidence="CAD model", parts=len(rows), problems=bad, seconds=round(time.time() - T, 1), part=rows), indent=1) + "\n")
print(len(rows), "parts,", len(bad), "problems"); [print(" ", b) for b in bad]
