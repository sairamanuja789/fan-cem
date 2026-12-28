#!/usr/bin/env python3
"""Validate requirements.json and render reports/gate-1/requirements-matrix.md."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = {"none", "published", "analytical", "simulated", "verified-software", "measured"}
KINDS = {"min", "max", "range", "exact", "bool"}


def load(name):
    return json.loads((ROOT / "requirements" / name).read_text())


def problems(data):
    """Return a list of defects; an empty list means the file is usable."""
    out, seen = [], set()
    for r in data["requirements"]:
        rid = r.get("id", "?")
        if rid in seen:
            out.append(f"{rid}: duplicate id")
        seen.add(rid)
        for key in ("id", "area", "title", "kind", "target", "unit", "verify", "gate", "evidence", "basis"):
            # A unit may be empty (counts, ratios, yes/no) but must be stated
            if key not in r or (r[key] == "" and key != "unit"):
                out.append(f"{rid}: missing {key}")
        if r.get("kind") not in KINDS:
            out.append(f"{rid}: unknown kind {r.get('kind')}")
        if r.get("evidence") not in LABELS:
            out.append(f"{rid}: unknown evidence label {r.get('evidence')}")
        if r.get("evidence") not in ("none", None) and not (ROOT / r.get("evidence_file", "missing")).is_file():
            out.append(f"{rid}: evidence '{r['evidence']}' has no file behind it")
        if r.get("evidence") not in ("none", None) and not r.get("result"):
            out.append(f"{rid}: evidence without a result")
        if r.get("evidence") == "measured":
            out.append(f"{rid}: nothing has been measured in this project yet")
        if r.get("kind") in ("min", "max") and "threshold" in r:
            better = r["target"] >= r["threshold"] if r["kind"] == "min" else r["target"] <= r["threshold"]
            if not better:
                out.append(f"{rid}: target is weaker than its threshold")
    return out


def show(r, key):
    if key not in r:
        return "–"
    v = r[key]
    sign = {"min": "≥ ", "max": "≤ "}.get(r["kind"], "")
    if r["kind"] == "range":
        v = f"{v[0]} to {v[1]}"
    if r["kind"] == "bool":
        return "Required"
    return f"{sign}{v} {r['unit']}".strip()


def render(data):
    lines = ["# Requirements matrix", "",
             "Generated from `requirements/requirements.json` by `requirements/build_requirements.py`. Do not edit by hand.", "",
             "**Threshold** is the least that is acceptable; **target** is the goal. "
             "Evidence `none` means nothing supports the requirement yet. Results and evidence are filled in by `validation/collect.py`.", ""]
    for area in dict.fromkeys(r["area"] for r in data["requirements"]):
        lines += [f"## {area}", "", "| ID | Requirement | Threshold | Target | Result so far | Evidence | How it must be verified |",
                  "|---|---|---|---|---|---|---|"]
        for r in (x for x in data["requirements"] if x["area"] == area):
            lines.append(f"| {r['id']} | {r['title']} | {show(r, 'threshold')} | {show(r, 'target')} | "
                         f"{r.get('result', '–')} | {r['evidence']} | {r['verify']} |")
        lines.append("")
    lines += ["## Basis for each value", "", "| ID | Basis |", "|---|---|"]
    lines += [f"| {r['id']} | {r['basis']} |" for r in data["requirements"]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    spec = load("requirements.json")
    bad = problems(spec)
    if bad:
        sys.exit("\n".join(bad))
    out = ROOT / "reports/gate-1/requirements-matrix.md"
    out.write_text(render(spec))
    print(f"{len(spec['requirements'])} requirements valid; wrote {out.relative_to(ROOT)}")
