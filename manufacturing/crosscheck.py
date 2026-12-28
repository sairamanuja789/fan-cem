"""Re-reads the exported files with small parsers of its own and compares them with the board and the schematic."""
import csv, json, math, os, re, sys
import pcbnew
H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H)
b = pcbnew.LoadBoard("../electronics/pcb/fan-controller.kicad_pcb"); mm = pcbnew.ToMM
rows = []


def check(name, got, want, ok=None): rows.append((name, got, want, bool(got == want if ok is None else ok)))


def excellon(path):
    tools, hits, cur = {}, {}, None
    for l in open(path):
        l = l.strip()
        if m := re.match(r"T(\d+)C([\d.]+)", l): tools[m[1]] = float(m[2])
        elif m := re.fullmatch(r"T(\d+)", l): cur = m[1]
        elif l.startswith("X") and cur: hits[tools[cur]] = hits.get(tools[cur], 0) + 1
    return hits


def gerber(path):
    s = open(path).read(); fmt = re.search(r"%FSLAX(\d)(\d)Y", s); div = 10 ** int(fmt[2])
    x = y = 0; pts, flash = [], 0
    for m in re.finditer(r"^(?:G0[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?D0([123])\*", s, re.M):
        x, y = (int(m[1]) / div if m[1] else x), (int(m[2]) / div if m[2] else y); pts.append((x, y)); flash += m[3] == "3"
    return pts, flash, s


# drills
want = {True: {}, False: {}}
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T: d = round(mm(t.GetDrillValue()), 3); want[True][d] = want[True].get(d, 0) + 1
for p in b.GetPads():
    if p.GetDrillSize().x: k = p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH; d = round(mm(p.GetDrillSize().x), 3); want[k][d] = want[k].get(d, 0) + 1
files = os.listdir("drill")
pth, npth = (next(f for f in files if f.endswith(f"-{k}.drl")) for k in ("PTH", "NPTH"))
check("Plated holes by size", dict(sorted(excellon(f"drill/{pth}").items())), dict(sorted(want[True].items())))
check("Unplated holes by size", dict(sorted(excellon(f"drill/{npth}").items())), dict(sorted(want[False].items())))
same = [open(f"drill/{f}", "rb").read() == open(f"gerbers/{f}", "rb").read() if os.path.exists(f"gerbers/{f}") else False for f in (pth, npth)]
check("Drill files beside the artwork are the same files", same, [True, True])
# gerbers
g = {f: gerber(f"gerbers/{f}") for f in sorted(os.listdir("gerbers")) if f.endswith(".gbr")}
edge = next(v for k, v in g.items() if "Edge" in k)
i = re.search(r"I(-?\d+)J(-?\d+)D01", edge[2]); r = math.hypot(int(i[1]), int(i[2])) / 1e6
check("Board diameter in the outline file, mm", round(2 * r, 2), 92.0)
check("Gerber layers", len(g), 11)
# each copper file must say it is the layer its name says (F = 1, In1 = 2, In2 = 3, B = 4), and the job file must list the files that exist
said = {k.split("-")[-1][:-4]: re.search(r"FileFunction,Copper,L(\d)", v[2]) for k, v in g.items() if k.endswith("_Cu.gbr")}
check("Copper files are the layers they are named after", {k: int(m[1]) if m else None for k, m in sorted(said.items())}, {"B_Cu": 4, "F_Cu": 1, "In1_Cu": 2, "In2_Cu": 3})
listed = {x["Path"] for x in json.load(open(next(f"gerbers/{f}" for f in os.listdir("gerbers") if f.endswith(".gbrjob"))))["FilesAttributes"]}
check("The job file lists the files that are there", sorted(listed ^ set(g)), [])


def region_area(text):
    """Copper area drawn as filled regions, by the shoelace formula."""
    total = 0.0
    for body in re.findall(r"G36\*(.*?)G37\*", text, re.S):
        p = [(int(a) / 1e6, int(c) / 1e6) for a, c in re.findall(r"X(-?\d+)Y(-?\d+)(?:I-?\d+J-?\d+)?D0[12]\*", body)]
        total += abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]))) / 2
    return total


for layer, zones in (("In1_Cu", ["GND plane"]), ("In2_Cu", ["3V3 plane", "24V inner"]), ("B_Cu", ["GND bottom"])):
    got = region_area(next(v[2] for k, v in g.items() if k.endswith(layer + ".gbr")))
    want_a = sum(z.GetFilledArea() / 1e12 for z in b.Zones() if z.GetZoneName() in zones)
    check(f"Plane copper on {layer}, mm2, file against board", round(got), round(want_a), abs(got - want_a) < 0.02 * want_a)
check("Copper layers with tracks, pads or planes", sum(len(v[0]) > 50 for k, v in g.items() if k.endswith("_Cu.gbr")), 4)
smd = sum(1 for p in b.GetPads() if p.IsOnLayer(pcbnew.F_Paste))
paste = next(v for k, v in g.items() if "F_Paste" in k)
check("Paste openings, top (flashes or shapes) against pads", paste[1] + paste[2].count("G36*"), smd)
check("Paste openings, bottom", next(v[1] for k, v in g.items() if "B_Paste" in k), 0)
# assembly
bom = list(csv.DictReader(open("bom/bom.csv"))); pos = list(csv.DictReader(open("assembly/pick-and-place.csv")))
refs = lambda s: {r for part in s.split(",") for r in ([part.strip()] if "-" not in part else [re.match(r"\D+", part)[0] + str(n) for n in range(int(re.search(r"\d+", part.split("-")[0])[0]), int(re.search(r"\d+", part.split("-")[1])[0]) + 1)])}
bom_refs = set().union(*(refs(r["Refs"]) for r in bom)); pos_refs = {r["Ref"] for r in pos if not re.match(r"(TP|H|FID)\d", r["Ref"])}
check("Parts in the BOM", len(bom_refs), sum(int(r["Qty"]) for r in bom))
check("Placement file covers the same parts as the BOM", sorted(bom_refs ^ pos_refs), [])
check("BOM lines without a part number", [r["Refs"] for r in bom if not r["MPN"]], [])
net = open("../reports/gate-3/fan-controller.net").read(); check("Board parts against schematic parts", len(b.GetFootprints()), net.count("\n\t\t(comp\n"))
off = [r["Ref"] for r in pos if math.hypot(float(r["PosX"]) - 100, float(r["PosY"]) + 100) > 46]
check("Parts placed outside the board", off, [])
job = json.load(open("gerbers/fan-controller-job.gbrjob"))
cu = [l["Thickness"] for l in job["MaterialStackup"] if l["Type"] == "Copper"]; di = [l["Thickness"] for l in job["MaterialStackup"] if l["Type"] == "Dielectric"]
check("Layer stack in the job file: copper, insulation, finish", (cu, di, job["GeneralSpecs"]["Finish"]), ([0.035] * 4, [0.21, 1.02, 0.21], "ENIG"))
check("Revision in the job file", job["GeneralSpecs"]["ProjectId"]["Revision"], "A")
os.makedirs("../reports/gate-7", exist_ok=True)
json.dump([dict(check=n, got=str(a), want=str(w), ok=o) for n, a, w, o in rows], open("../reports/gate-7/crosscheck.json", "w"), indent=1)
for n, a, w, o in rows: print("pass" if o else "FAIL", n, "|", str(a)[:110], "" if o else f"| wanted {w}")
sys.exit(not all(r[3] for r in rows))
