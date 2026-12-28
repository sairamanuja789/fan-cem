"""Second opinion on shorts, gaps and breaks, worked out from the copper shapes themselves instead of KiCad's rule checker.
usage: copper_check.py BOARD [OUT.json]"""
import json, sys, time
import pcbnew
t0 = time.time(); b = pcbnew.LoadBoard(sys.argv[1]); MM = 1e6
GAP = 0.2; ERR = pcbnew.FromMM(0.002); INSIDE = pcbnew.ERROR_INSIDE
layers = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
pads = [p for f in b.GetFootprints() for p in f.Pads()]; tracks = list(b.GetTracks())
vias = [t for t in tracks if t.Type() == pcbnew.PCB_VIA_T]
name = lambda i: i.GetNetname().lstrip("/") or f"(no net at {pcbnew.ToMM(i.GetPosition().x):.1f}, {pcbnew.ToMM(i.GetPosition().y):.1f})"


def barrel(ps, pos, drill):
    c = pcbnew.SHAPE_POLY_SET(); c.NewOutline()
    import math
    for k in range(32): c.Append(int(pos.x + drill / 2 * math.cos(k * math.pi / 16)), int(pos.y + drill / 2 * math.sin(k * math.pi / 16)))
    ps.BooleanAdd(c)


copper = {}      # layer -> net -> filled shape of everything on that net
for l in layers:
    nets = copper[l] = {}
    get = lambda n: nets.setdefault(n, pcbnew.SHAPE_POLY_SET())
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(l): get(name(z)).BooleanAdd(z.GetFilledPolysList(l))
    for t in tracks:
        if t.Type() == pcbnew.PCB_VIA_T:
            if t.FlashLayer(l): t.TransformShapeToPolygon(get(name(t)), l, 0, ERR, INSIDE)
            else: barrel(get(name(t)), t.GetPosition(), t.GetDrillValue())
        elif t.GetLayer() == l: t.TransformShapeToPolygon(get(name(t)), l, 0, ERR, INSIDE)
    for p in pads:
        if p.IsOnLayer(l) and p.FlashLayer(l): p.TransformShapeToPolygon(get(name(p)), l, 0, ERR, INSIDE)
        elif p.GetDrillSize().x: barrel(get(name(p)), p.GetPosition(), p.GetDrillSize().x)
    for ps in nets.values(): ps.Simplify()

shorts, close = [], []
for l in layers:
    items = sorted(copper[l].items(), key=lambda kv: -abs(kv[1].Area()))
    for i, (n, ps) in enumerate(items):
        if i == 0: continue
        fat = pcbnew.SHAPE_POLY_SET(ps); fat.Inflate(pcbnew.FromMM(GAP - 0.01), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, ERR)
        for m, other in items[:i]:
            if not fat.BBox().Intersects(other.BBox()): continue
            x = pcbnew.SHAPE_POLY_SET(fat); x.BooleanIntersection(other)
            if x.OutlineCount() == 0 or abs(x.Area()) / MM ** 2 < 1e-5: continue
            c = x.Outline(0).Centre() if hasattr(x.Outline(0), "Centre") else x.BBox().Centre()
            y = pcbnew.SHAPE_POLY_SET(ps); y.BooleanIntersection(other)
            hit = (b.GetLayerName(l), n, m, round(pcbnew.ToMM(c.x), 2), round(pcbnew.ToMM(c.y), 2))
            (shorts if y.OutlineCount() and abs(y.Area()) / MM ** 2 > 1e-6 else close).append(hit)

breaks = []      # every pad of a net must sit on one connected piece of copper, joined between layers only by plated holes
for n in sorted({name(p) for p in pads if p.GetNetname()}):
    parent = {}
    def find(a):
        while parent.setdefault(a, a) != a: a = parent[a]
        return a
    def pieces(pos): return [(l, i) for l in layers if n in copper[l] for i in range(copper[l][n].OutlineCount()) if copper[l][n].Contains(pos, i)]
    for h in [v for v in vias if name(v) == n] + [p for p in pads if name(p) == n and p.GetDrillSize().x]:
        q = pieces(h.GetPosition())
        for a in q[1:]: parent[find(a)] = find(q[0])
    mine = [p for p in pads if name(p) == n]
    roots = {}
    for p in mine:
        q = [a for a in pieces(p.GetPosition()) if p.IsOnLayer(a[0])]
        roots.setdefault(find(q[0]) if q else ("none", id(p)), []).append(f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}")
    if len(roots) > 1: breaks.append((n, [r[:4] for r in sorted(roots.values(), key=len)]))

res = dict(shorts=shorts, gaps_under_0_19_mm=close, broken_nets=breaks, nets=len({name(p) for p in pads if p.GetNetname()}), seconds=round(time.time() - t0, 1))
if len(sys.argv) > 2: json.dump(res, open(sys.argv[2], "w"), indent=1)
print(f"Copper check: {len(shorts)} shorts, {len(close)} gaps under {GAP - .01:.2f} mm, {len(breaks)} broken nets out of {res['nets']} ({res['seconds']} s)")
for x in shorts[:8]: print("  SHORT", x)
for x in close[:8]: print("  CLOSE", x)
for x in breaks[:8]: print("  BREAK", x)
sys.exit(bool(shorts or close or breaks))
