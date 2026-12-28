"""Builds the controller board from the schematic netlist: placement, outline, planes, power pours, vias.
Run with KiCad's python (/usr/bin/python3). Signals are routed afterwards by route.sh."""
import json, math, os, re, sys
import pcbnew
from pcbnew import FromMM as mm, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = json.load(open(f"{HERE}/../../architecture/parameters.json"))["pcb"]
CX, CY, RAD = 100.0, 100.0, ENV["diameter_mm"] / 2
UX, UY = 3.0, 8.0                       # motor driver centre
OUT = sys.argv[1]
P = lambda x, y: VECTOR2I(mm(CX + x), mm(CY + y))

# ref: (x, y, rotation, side). Origin is the board centre; y points down; F faces the room, B faces the ceiling.
PLACE = {
 "U3": (0, -31.4, 0), "C18": (-12.2, -36.6, 180), "C17": (-14, -33.4, 180), "R10": (-12.2, -30.6, 0), "C19": (-12.2, -28.9, 0),
 "R11": (13, -33.0, 180), "R16": (13, -37.0, 180), "C21": (13, -35.0, 180), "R13": (-12.2, -25.4, 180), "R12": (-12.2, -23.6, 180),
 "J3": (23.5, -34, 0),
 "J1": (-36, 1.5, 90, "B"), "F1": (-36.5, 10, 270), "Q1": (-29.6, 13.5, 180), "D2": (-29.6, 19.0, 180), "R1": (-29.6, 21.6, 0),
 "D1": (-21, 1.6, 180), "C1": (-18, 12, 180), "C2": (-18, 23.6, 180), "C3": (-9.6, 21.2, 270),
 "U1": (-19, -10, 0), "L1": (-26.4, -10.2, 180), "C8": (-33.6, -11.6, 180), "C9": (-33.6, -7.9, 180), "C7": (-19, -13.2, 180),
 "C6": (-19.4, -7.2, 180), "C4": (-19.8, -4.6, 180), "C5": (-13.2, -4.6, 0), "R2": (-13.4, -11.6, 0), "R3": (-13.4, -9.4, 180),
 "U2": (UX, UY, 0), "C13": (UX - 4.95, UY + 0.05, 90), "C11": (UX - 4.95, UY + 3.25, 270), "C12": (UX - 6.7, UY + 1.9, 270),
 "C10": (UX - 9.8, UY + 4.3, 270), "C15": (UX - 4.95, UY - 3.7, 90), "L2": (UX - 9.6, UY - 2.8, 180), "C16": (UX - 8.6, UY - 7.6, 0),
 "C14": (UX + 5.5, UY + 1.0, 270), "TH1": (UX + 8.2, UY + 5.4, 90),
 "R4": (12.5, 2.0, 90), "R5": (0.5, -1.8, 90), "R6": (14.6, 2.0, 90), "R7": (16.7, 2.0, 90), "R8": (12.5, 9.0, 270), "R9": (14.6, 9.0, 270),
 "J2": (-0.96, 27.5, 0, "B"),
 "U4": (28, 9, 0), "R15": (24.4, 5.4, 180), "C20": (30.5, 4.6, 0), "D3": (38.5, 1.5, 90), "R14": (35.6, 1.5, 90), "SW1": (38.6, -6.5, 90),
 "H1": (0, 40, 0), "H2": (34.64, -20, 0), "H3": (-34.64, -20, 0), "FID1": (-11, 36, 0), "FID2": (29.5, -31, 0), "FID3": (-27, -30, 0),
}
TPS = [(-25.9, 18.2), (20, 24), (25, 24), (30, 24), (35, 24), (15, 28.5), (20, 28.5), (25, 28.5), (30, 28.5), (15, 33), (20, 33), (25, 33), (12, 37.5), (17, 37.5)]
PLACE.update({f"TP{i + 1}": (x, y, 0) for i, (x, y) in enumerate(TPS)})
DIRS = {"fan": f"{HERE}/fan.pretty"}


def netlist(path):
    s = open(path).read()
    comps = {}
    for b in re.split(r"\n\t\t\(comp\n", s[s.index("(components"):s.index("(libparts")])[1:]:
        g = lambda k: re.search(rf'\({k} "([^"]*)"\)', b).group(1)
        sp = re.search(r'\(sheetpath\s+\(names "([^"]*)"\)\s+\(tstamps "([^"]*)"\)', b)
        ts = re.findall(r'\(tstamps "?([0-9a-f-]{36})"?', b[sp.end():]) or re.findall(r'\(tstamps\s+"([^"]+)"', b[sp.end():])
        fields = {k: v or "" for k, v in re.findall(r'\(field\s+\(name "([^"]+)"\)\s*(?:"([^"]*)")?\s*\)', b)}
        comps[g("ref")] = dict(value=g("value"), fp=g("footprint"), sheet=sp.groups(), ts=ts, fields=fields, desc=(re.search(r'\(description "([^"]*)"\)', b) or [0, ""])[1],
                               dnp='(name "dnp")' in b, nobom='(name "exclude_from_bom")' in b, sheetfile=(re.search(r'\(name "Sheetfile"\)\s+\(value "([^"]*)"\)', b) or [0, ""])[1])
    nets = {}
    for b in re.split(r"\(net\s", s[s.index("(nets"):])[1:]:
        nets[re.search(r'\(name "([^"]*)"', b).group(1)] = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"', b)
    return comps, nets


def main():
    comps, nets = netlist(f"{HERE}/../../reports/gate-3/fan-controller.net")
    b = pcbnew.CreateEmptyBoard()
    b.SetCopperLayerCount(4)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(mm(ENV["thickness_mm"]))
    for l, n in ((pcbnew.In1_Cu, "GND.Cu"), (pcbnew.In2_Cu, "PWR.Cu")):
        b.SetLayerName(l, n)
    ni = {}
    for n in nets:
        ni[n] = pcbnew.NETINFO_ITEM(b, n); b.Add(ni[n])
    pin_net = {(r, p): n for n, ps in nets.items() for r, p in ps}
    missing = set(comps) ^ set(PLACE)
    assert not missing, f"placement and netlist differ: {missing}"
    fps = {}
    for ref, c in comps.items():
        lib, name = c["fp"].split(":")
        f = pcbnew.FootprintLoad(DIRS.get(lib, f"/usr/share/kicad/footprints/{lib}.pretty"), name)
        f.SetFPID(pcbnew.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(c["value"])
        b.Add(f)
        x, y, rot, *side = PLACE[ref]
        f.SetPosition(P(x, y))
        if side:
            f.Flip(P(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(rot)
        f.SetPath(pcbnew.KIID_PATH(c["sheet"][1] + c["ts"][0]))
        f.SetSheetname(c["sheet"][0]); f.SetSheetfile(c["sheetfile"])
        for k, v in c["fields"].items():
            if k not in ("Footprint", "Reference", "Value"):
                f.SetField(k, v); f.GetField(k).SetVisible(False)
        f.SetExcludedFromBOM(c["nobom"]); f.SetDNP(c["dnp"])
        for p in f.Pads():
            if (n := pin_net.get((ref, p.GetNumber()))):
                p.SetNet(ni[n])
        fps[ref] = f

    # ---- outline
    o = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_CIRCLE); o.SetLayer(pcbnew.Edge_Cuts); o.SetWidth(mm(0.1))
    o.SetCenter(P(0, 0)); o.SetEnd(P(RAD, 0)); b.Add(o)

    # ---- zones
    def zone(net, layer, pts, prio, name, thermal=False, clearance=0.25):
        z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(ni[net]); z.SetZoneName(name)
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in pts: ch.Append(P(x, y))
        ch.SetClosed(True); z.Outline().AddOutline(ch)
        z.SetAssignedPriority(prio); z.SetLocalClearance(mm(clearance)); z.SetMinThickness(mm(0.25))
        z.SetPadConnection({True: pcbnew.ZONE_CONNECTION_THERMAL, False: pcbnew.ZONE_CONNECTION_FULL, "tht": pcbnew.ZONE_CONNECTION_THT_THERMAL}[thermal])
        z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        b.Add(z); return z
    disc = [((RAD - 0.6) * math.cos(a * math.pi / 60), (RAD - 0.6) * math.sin(a * math.pi / 60)) for a in range(120)]
    F, B_, I1, I2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
    for l, n in ((F, "GND top"), (I1, "GND plane"), (B_, "GND bottom")):
        zone("GND", l, disc, 0, n, thermal=(l != I1) or "tht")
    zone("+3V3", I2, disc, 0, "3V3 plane", thermal="tht")
    k = json.load(open(f"{HERE}/pours.json"))
    for name, z in k.items():
        zone(z["net"], {"F": F, "I2": I2, "B": B_}[z["layer"]], z["pts"], z["prio"], name, thermal="tht")

    def keepout(pts, layers, name, tracks=True, fill=True, vias=True):
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName(name)
        ls = pcbnew.LSET()
        for l in layers: ls.AddLayer(l)
        z.SetLayerSet(ls)
        z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(vias); z.SetDoNotAllowZoneFills(fill)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in pts: ch.Append(P(x, y))
        ch.SetClosed(True); z.Outline().AddOutline(ch); b.Add(z)
    keepout([(-14.3, -46), (14.3, -46), (14.3, -38.4), (-14.3, -38.4)], [F, I1, I2, B_], "Antenna: no copper")

    # ---- vias, placed only where they clear every other net
    vias, tracks = [], []
    allpads = [(p, p.GetNetname(), p.GetBoundingBox()) for f in b.GetFootprints() for p in f.Pads()]
    holes = [(pcbnew.ToMM(p.GetPosition().x) - CX, pcbnew.ToMM(p.GetPosition().y) - CY, pcbnew.ToMM(p.GetDrillSize().x) / 2) for p, _, _ in allpads if p.GetDrillSize().x]
    pour_polys = [(z["net"], z["layer"], z["pts"], z["prio"]) for z in k.values()]

    def inside(x, y, pts):
        c = False
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
        return c

    def free(x, y, net, r, drill, same_pad_ok=False):
        if math.hypot(x, y) > RAD - 0.6 - r or (abs(x) < 14.3 + r and y < -38.4 + r): return False
        for p, n, bb in allpads:
            l, t = pcbnew.ToMM(bb.GetLeft()) - CX, pcbnew.ToMM(bb.GetTop()) - CY
            rr, bt = pcbnew.ToMM(bb.GetRight()) - CX, pcbnew.ToMM(bb.GetBottom()) - CY
            d = math.hypot(max(l - x, 0, x - rr), max(t - y, 0, y - bt))
            if n != net and d < r + 0.22: return False
            if n == net and not same_pad_ok and d < r + 0.05: return False
        if any(math.hypot(x - hx, y - hy) < hr + drill / 2 + 0.3 for hx, hy, hr in holes): return False
        for vx, vy, vr, vd, vn in vias:
            d = math.hypot(x - vx, y - vy)
            if d < (0.05 if vn == net else 0.25) + r + vr or d < drill / 2 + vd / 2 + 0.3: return False
        for x1, y1, x2, y2, w, n, l in tracks:
            if n != net:
                L = (x2 - x1) ** 2 + (y2 - y1) ** 2
                t = 0 if L == 0 else max(0, min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / L))
                if math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1)) < r + w / 2 + 0.22: return False
        for n, l, pts, prio in pour_polys:          # do not punch holes in another net's power pour
            if n != net and l == "F" and any(inside(x + dx, y + dy, pts) for dx in (-r, 0, r) for dy in (-r, 0, r)): return False
        return True

    def via(x, y, net, size=0.6, drill=0.3):
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(size)); v.SetDrill(mm(drill)); v.SetNet(ni[net]); b.Add(v)
        vias.append((x, y, size / 2, drill, net))

    def track(x1, y1, x2, y2, net, w, layer=F):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(ni[net]); b.Add(t)
        tracks.append((x1, y1, x2, y2, w, net, layer))

    def pad_xy(ref, num):
        p = next(p for p in fps[ref].Pads() if p.GetNumber() == num)
        return pcbnew.ToMM(p.GetPosition().x) - CX, pcbnew.ToMM(p.GetPosition().y) - CY, pcbnew.ToMM(p.GetBoundingBox().GetWidth()) / 2, pcbnew.ToMM(p.GetBoundingBox().GetHeight()) / 2

    # thermal vias under the motor driver
    for i in range(3):
        for j in range(5):
            via(UX + (i - 1) * 1.05, UY + (j - 2) * 1.05, "GND")
    # power hand-off vias listed with the pours
    n_power = 0
    for z in k.values():
        for x, y in z.get("vias", []):
            assert free(x, y, z["net"], 0.4, 0.4, True), f"power via blocked at {x},{y} {z['net']}"
            via(x, y, z["net"], 0.8, 0.4); n_power += 1
    for t in json.load(open(f"{HERE}/tracks.json")):
        pts = [pad_xy(*t["from"])[:2], *map(tuple, t["pts"])] + ([pad_xy(*t["to"])[:2]] if "to" in t else [])
        for a, c in zip(pts, pts[1:]): track(*a, *c, t["net"], t["w"])

    # every ground and 3.3 V surface pad gets its own short drop to the plane
    drops, failed = 0, []
    for ref, f in fps.items():
        if ref.startswith(("TP", "FID", "H")) and ref not in ("TP2", "TP3", "TP4"): continue
        for num in sorted({p.GetNumber() for p in f.Pads()}):
            net = pin_net.get((ref, num))
            if net not in ("GND", "+3V3") or (ref, num) in (("U2", "25"), ("U3", "19")) or (ref == "U2" and num in ("3", "5", "11", "16", "22", "23", "24")): continue
            p = next(p for p in f.Pads() if p.GetNumber() == num)
            if p.GetDrillSize().x: continue
            x, y, hw, hh = pad_xy(ref, num)
            want = 4 if hw * hh > 2 else 2 if hw * hh > 0.6 else 1
            cands = sorted(((math.hypot(dx, dy), x + dx, y + dy) for i in range(72) for e in (0.0, 0.2, 0.45, 0.8, 1.2)
                            for dx, dy in [((hw + 0.4 + e) * math.cos(i * math.pi / 36), (hh + 0.4 + e) * math.sin(i * math.pi / 36))]))
            got = 0
            for d, vx, vy in cands:
                if got == want: break
                if not free(vx, vy, net, 0.3, 0.3): continue
                w = min(0.5, 1.5 * min(hw, hh))
                clash = False
                for q, n, bb in allpads:         # the stub itself must clear other nets
                    if n == net: continue
                    l, t = pcbnew.ToMM(bb.GetLeft()) - CX, pcbnew.ToMM(bb.GetTop()) - CY
                    rr, bt = pcbnew.ToMM(bb.GetRight()) - CX, pcbnew.ToMM(bb.GetBottom()) - CY
                    for s in range(11):
                        sx, sy = x + (vx - x) * s / 10, y + (vy - y) * s / 10
                        if math.hypot(max(l - sx, 0, sx - rr), max(t - sy, 0, sy - bt)) < w / 2 + 0.26: clash = True
                if clash: continue
                track(x, y, vx, vy, net, w); via(vx, vy, net); got += 1; drops += 1
            if not got: failed.append((ref, num, net))

    # ---- labels
    def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, mirror=False):
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer); t.SetTextSize(VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(size * 0.15)); t.SetTextAngleDegrees(rot); t.SetMirrored(mirror); b.Add(t)
    for t in json.load(open(f"{HERE}/labels.json")):
        text(t["s"], t["x"], t["y"], t.get("size", 1.0), pcbnew.B_SilkS if t.get("back") else pcbnew.F_SilkS, t.get("rot", 0), bool(t.get("back")))
    taken = [(l, t, r, bt) for _, _, bb in allpads for l, t, r, bt in [(pcbnew.ToMM(bb.GetLeft()) - CX, pcbnew.ToMM(bb.GetTop()) - CY, pcbnew.ToMM(bb.GetRight()) - CX, pcbnew.ToMM(bb.GetBottom()) - CY)]]
    def body(f):
        bb = f.GetCourtyard(f.GetLayer() if False else (pcbnew.F_CrtYd if not f.IsFlipped() else pcbnew.B_CrtYd)).BBox()
        return pcbnew.ToMM(bb.GetLeft()) - CX, pcbnew.ToMM(bb.GetTop()) - CY, pcbnew.ToMM(bb.GetRight()) - CX, pcbnew.ToMM(bb.GetBottom()) - CY
    taken += [body(f) for r, f in fps.items() if not f.IsFlipped() and not r.startswith(("H", "TP", "FID"))]
    for d in b.GetDrawings():
        if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() == pcbnew.F_SilkS:
            bb = d.GetBoundingBox(); taken.append((pcbnew.ToMM(bb.GetLeft()) - CX, pcbnew.ToMM(bb.GetTop()) - CY, pcbnew.ToMM(bb.GetRight()) - CX, pcbnew.ToMM(bb.GetBottom()) - CY))
    for ref, f in fps.items():
        f.Value().SetVisible(False)
        r = f.Reference(); r.SetTextSize(VECTOR2I(mm(0.8), mm(0.8))); r.SetTextThickness(mm(0.12))
        if ref.startswith("TP"):
            r.SetVisible(False); text(comps[ref]["value"], PLACE[ref][0], PLACE[ref][1] - 1.7, 0.8)
            x, y = PLACE[ref][:2]; taken.append((x - 2.4, y - 2.3, x + 2.4, y + 1.1)); continue
        if ref.startswith(("H", "FID")):
            r.SetVisible(False); continue
        if f.IsFlipped(): continue
        l, t, rr, bt = body(f); w, h = 0.72 * len(ref) + 0.1, 0.95
        spots = []
        for g in (0.1, 0.5, 1.0):
            for sh in (0, -0.6, 0.6, -1.2, 1.2, -2, 2):
                spots += [((l + rr) / 2 + sh, t - g - h / 2, 0), ((l + rr) / 2 + sh, bt + g + h / 2, 0), (l - g - w / 2, (t + bt) / 2 + sh, 0), (rr + g + w / 2, (t + bt) / 2 + sh, 0),
                          (l - g - h / 2, (t + bt) / 2 + sh, 90), (rr + g + h / 2, (t + bt) / 2 + sh, 90)]
        def clear(x, y, a):
            hw, hh = (w / 2, h / 2) if a == 0 else (h / 2, w / 2)
            return math.hypot(abs(x) + hw, abs(y) + hh) < RAD - 0.5 and not any(x - hw < q[2] and x + hw > q[0] and y - hh < q[3] and y + hh > q[1] for q in taken)
        spot = next((q for q in spots if clear(*q)), None)
        if spot is None:
            r.SetVisible(False); print("no room for label", ref); continue
        x, y, a = spot; hw, hh = (w / 2, h / 2) if a == 0 else (h / 2, w / 2)
        r.SetPosition(P(x, y)); r.SetTextAngleDegrees(a); r.SetKeepUpright(True); taken.append((x - hw, y - hh, x + hw, y + hh))
    # stitching between the ground layers, last so that no hole lands on printed text
    texts = [d for d in b.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT)] + [f.Reference() for f in b.GetFootprints() if f.Reference().IsVisible()]
    boxes = [t.GetBoundingBox() for t in texts if t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
    boxes = [[pcbnew.ToMM(v) - c for v, c in ((q.GetLeft(), CX), (q.GetTop(), CY), (q.GetRight(), CX), (q.GetBottom(), CY))] for q in boxes]
    on_text = lambda x, y: any(q[0] - .2 < x < q[2] + .2 and q[1] - .2 < y < q[3] + .2 for q in boxes)
    stitch = 0
    for i in range(-8, 9):
        for j in range(-8, 9):
            for dx, dy in ((0, 0), (0, 1.3), (0, -1.3), (1.6, 0), (-1.6, 0)):      # step aside for a label
                x, y = i * 5.2 + dx, j * 5.2 + dy
                if not on_text(x, y): break
            if not on_text(x, y) and free(x, y, "GND", 0.3, 0.3) and not any(inside(x, y, pts) for n, l, pts, pr in pour_polys if n != "GND"):
                via(x, y, "GND"); stitch += 1
    b.SetFileName(OUT)
    pcbnew.SaveBoard(OUT, b)
    print(f"{len(fps)} parts, {len(nets)} nets, {drops} plane drops, {stitch} stitching vias, {n_power} power vias; pads without a drop: {failed}")


main()
