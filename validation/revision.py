"""Which design is this? A design's revision is a hash of every file that decides its geometry, so a result can always be traced to the shape it used."""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESIGNS = {"original": ROOT}
DESIGNS.update({p.name: p for p in sorted((ROOT / "variants").glob("*")) if (p / "mechanical/fan_model.py").exists()})


def inputs(design):
    """Files that decide the geometry. Checks, drawings and exports are left out: they read the shape, they do not make it."""
    d = DESIGNS[design] / "mechanical"
    own = [d / "fan_model.py", d / "parameters.json", d / "pcb-model/fan-controller.step", *[p for p in (d / "wing.py", d / "wing_parts.py") if p.exists()]]
    return own + [DESIGNS[design] / "architecture/parameters.json"]


def revision(design):
    h = hashlib.sha256()
    for p in inputs(design):
        h.update(p.name.encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()[:12]


if __name__ == "__main__":
    print(json.dumps({d: revision(d) for d in DESIGNS}, indent=1))
