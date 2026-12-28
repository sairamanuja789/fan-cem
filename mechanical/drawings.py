"""Dimensioned drawings from the CAD model: drawings.py SHEET OUTDIR writes one SVG sheet (ga | pod | blade). A3 landscape, mm."""
import json, math, os, sys, time, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
from build123d import *
from nanocct.BRepMesh import BRepMesh_IncrementalMesh
from nanocct.HLRAlgo import HLRAlgo_Projector
from nanocct.HLRBRep import HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape
from nanocct.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt
import fan_model as F
sheet, out, t0 = (sys.argv + ["", ""])[1], (sys.argv + ["", ""])[2], time.time()
PO, B = F.PO, F.B
svg = []
INK, DIM, HID = "#1b2625", "#a23c22", "#8b9795"
MAT = {"steel": ("s", 45), "aluminium": ("a", -45), "abs": ("p", 30), "pc": ("c", -30), "pa_gf": ("g", 60), "winding": ("w", 0), "magnet": ("m", 90)}
f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")


class View:
    """Maps model millimetres to sheet millimetres."""
    def __init__(s, x, y, scale): s.x, s.y, s.k = x, y, scale
    def __call__(s, u, v): return s.x + u * s.k, s.y - v * s.k

    def path(s, pts, w=0.35, colour=INK, fill="none", dash=""):
        d = "M" + "L".join(f"{f(a)} {f(b)}" for a, b in (s(*p) for p in pts))
        svg.append(f'<path d="{d}" fill="{fill}" stroke="{colour}" stroke-width="{w}"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')

    def edges(s, edges, w=0.35, colour=INK, dash=""):
        for pts in polylines(edges, s.k): s.path(pts, w, colour, dash=dash)

    def dim(s, a, b, off, label=None, vertical=False, pre="", at=.5):
        """Linear dimension between model points; off is the sheet offset of the dimension line."""
        (x1, y1), (x2, y2) = s(*a), s(*b)
        val = label or f(abs(b[1] - a[1]) if vertical else abs(b[0] - a[0]))
        if vertical:
            X = off; line((x1, y1), (X, y1), .18); line((x2, y2), (X, y2), .18); arrow((X, y1), (X, y2)); y = y1 + (y2 - y1) * at; text(X - 1.2, y, pre + val, rot=-90, colour=DIM, anchor="middle")
        else:
            Y = off; line((x1, y1), (x1, Y), .18); line((x2, y2), (x2, Y), .18); arrow((x1, Y), (x2, Y)); text(x1 + (x2 - x1) * at, Y - 1.2, pre + val, colour=DIM, anchor="middle")

    def leader(s, p, to, label):
        x, y = s(*p); line((x, y), to, .2); svg.append(f'<circle cx="{f(x)}" cy="{f(y)}" r=".6" fill="{DIM}"/>')
        r = to[0] >= x; line(to, (to[0] + (3 if r else -3), to[1]), .2); text(to[0] + (4 if r else -4), to[1] + 1, label, colour=DIM, anchor="start" if r else "end")


def polylines(edges, k):
    if edges and isinstance(edges[0], list): return edges
    res = []
    for e in edges:
        n = 1 if e.geom_type == GeomType.LINE else max(6, min(60, int(e.length * k / 1.2)))
        res.append([(q.X, q.Y) for q in (e.position_at(i / n) for i in range(n + 1))])
    return res


def line(a, b, w=.35, colour=DIM): svg.append(f'<line x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}" stroke="{colour}" stroke-width="{w}"/>')
def arrow(a, b): svg.append(f'<line x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}" stroke="{DIM}" stroke-width=".2" marker-start="url(#ar)" marker-end="url(#ar)"/>')
def text(x, y, s, size=3.2, colour=INK, anchor="start", rot=0, bold=False):
    s = str(s).replace("&", "&amp;").replace("<", "&lt;")
    svg.append(f'<text x="{f(x)}" y="{f(y)}" font-size="{size}" fill="{colour}" text-anchor="{anchor}"{" font-weight=" + chr(34) + "600" + chr(34) if bold else ""}{f" transform={chr(34)}rotate({rot} {f(x)} {f(y)}){chr(34)}" if rot else ""}>{s}</text>')


def project(names, eye, up):
    """Visible and hidden lines seen from the direction `eye`. Works on a fine mesh: seconds, where the exact method takes over a minute."""
    ax = gp_Ax2(); ax.SetAxis(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(*eye))); ax.SetYDirection(gp_Dir(*up))
    algo = HLRBRep_PolyAlgo()
    for p in parts:
        if any(p["name"].startswith(n) for n in names):
            BRepMesh_IncrementalMesh(p["shape"].wrapped, .1, False, .12, True); algo.Load(p["shape"].wrapped)
    algo.Projector(HLRAlgo_Projector(ax)); algo.Update()
    h = HLRBRep_PolyHLRToShape(); h.Update(algo)
    def lines(*cs):
        ends = [[(v.X, v.Y) for v in e.vertices()] for c in cs if c and not c.IsNull() for e in Compound(c).edges()]
        return [q for q in ends if len(q) == 2 and math.dist(*q) > 1e-3]      # the mesh leaves some zero-length edges
    return lines(h.VCompound(), h.OutLineVCompound()), lines(h.HCompound(), h.OutLineHCompound())


def cut(names, plane, view, uv, w=.35, turn=0):
    for p in parts:
        if not any(p["name"].startswith(n) for n in names): continue
        try: sec = section(Rot(0, 0, turn) * p["shape"] if turn else p["shape"], plane)
        except Exception: continue
        for face in sec.faces():
            d = ""
            for wire in [face.outer_wire()] + list(face.inner_wires()):
                pts = []
                for e in wire.order_edges() if hasattr(wire, "order_edges") else wire.edges():
                    n = 1 if e.geom_type == GeomType.LINE else 14
                    pts += [uv(e.position_at(i / n)) for i in range(n + 1)]
                d += "M" + "L".join(f"{f(a)} {f(b)}" for a, b in (view(*q) for q in pts)) + "Z"
            pid = MAT.get(p["material"], ("s", 45))[0]
            svg.append(f'<path d="{d}" fill="url(#h{pid})" fill-rule="evenodd" stroke="{INK}" stroke-width="{w}"/>')


def frame(title, number, scale, notes):
    svg.insert(0, f'<rect x="8" y="8" width="404" height="281" fill="none" stroke="{INK}" stroke-width=".5"/>')
    x, y = 282, 257
    svg.append(f'<rect x="{x}" y="{y}" width="130" height="32" fill="#fff" stroke="{INK}" stroke-width=".5"/>')
    text(x + 4, y + 8, title, 5, bold=True); text(x + 4, y + 15, f"Sheet {number} of 3, scale {scale}, sizes in mm, {time.strftime('%Y-%m-%d')}", 3)
    text(x + 4, y + 21, "BLDC ceiling fan, computer-only test design, rev A", 3); text(x + 4, y + 27, "NOT FOR MANUFACTURE. Strength and safety not verified.", 3.2, DIM, bold=True)
    for i, n in enumerate(notes): text(14, 284 - 5 * (len(notes) - 1 - i), n, 3)


def main():
    global parts
    parts, ceiling = F.build(board=(sheet == "pod"))
    fan = ["Blade", "Upper housing", "Lower housing", "Pod upper", "Pod cover", "Coupler", "Downrod", "Canopy", "Shaft (", "Infrared"]
    fan_nos = [n for n in ("Blade 1", "Blade 2", "Blade 3", "Blade arm", "Upper housing", "Lower housing", "Pod upper", "Pod cover", "Coupler", "Downrod", "Canopy", "Shaft (", "Infrared")]
    R = B["sweep_mm"] / 2
    if sheet == "ga":
        fc = f"{F.HERE}/../reports/gate-6/fit-checks.json"; mass = json.load(open(fc))["total_kg"] if os.path.exists(fc) else "?"
        v = View(118, 150, .155)
        below, side_ = project(fan_nos, (0, 0, -1), (0, 1, 0))[0], project(fan_nos, (0, -1, 0), (0, 0, 1))[0]
        v.edges(below, .25)
        v.path([(R * math.cos(a / 40 * math.pi), R * math.sin(a / 40 * math.pi)) for a in range(81)], .18, HID, dash="3 1.5")
        text(118, 40, "View from below", 4, anchor="middle", bold=True); v.dim((-R, 0), (R, 0), 256, "1200 sweep", pre="Ø")
        v.leader((-PO["od"] / 2 * .5, PO["od"] / 2 * .866), (92, 98), "Controller pod Ø" + f(PO["od"]))
        s = View(309, 178, .155)
        s.edges(side_, .25)
        line(s(-420, ceiling), s(420, ceiling), .5, INK); text(*s(-415, ceiling + 14), "Ceiling", 3)
        text(309, 40, "Side view", 4, anchor="middle", bold=True)
        lo = F.FLOOR_OUT; x0 = 205
        s.dim((-62, ceiling), (-56, lo), 222, None, True); s.dim((-R * .5, F.Z_ARM), (-62, ceiling), 233, f(ceiling - F.Z_ARM) + " to blades", True, at=.35)
        s.dim((-F.RO["ring_r"], 0), (F.RO["ring_r"], 0), 222, None, pre="Ø"); s.dim((-PO["od"] / 2, lo), (PO["od"] / 2, lo), 212, None, pre="Ø"); s.dim((-F.CA["od"] / 2, ceiling), (F.CA["od"] / 2, ceiling), 110, None, pre="Ø")
        frame("General arrangement", 1, "1:6.45", [f"Three blades at 120°. Top speed {F.A['speeds'][-1]['rpm']:.0f} RPM, anticlockwise seen from below.", f"Downrod length is a parameter ({f(F.DR['length'])} mm here).", f"Mass about {mass} kg with solid blades (CAD estimate)."])
    elif sheet == "pod":
        k = 1.0; v = View(112, 142, k)
        svg.append('<clipPath id="hub"><rect x="10" y="28" width="201" height="200"/></clipPath><g clip-path="url(#hub)">')
        names = ["Pod upper", "Pod carrier", "Pod cover", "Infrared", "Shaft (", "Light", "Upper housing", "Lower housing", "Bearing", "Stator", "Windings", "Rotor ring", "Coupler", "Downrod", "Blade arm 1", "Retaining"]
        pl = Plane.XZ        # y = 0, seen from the front
        cut(names, pl, v, lambda q: (q.X, q.Z), .25)
        cut(["Magnets"], pl, v, lambda q: (q.X, q.Z), .25, turn=180 / F.RO["poles"])      # turned half a pole so the cut meets a magnet
        zt, zb = F.BOARD_TOP, F.BOARD_BOT; r = F.PCB["diameter_mm"] / 2
        v.path([(-r, zt), (r, zt), (r, zb), (-r, zb), (-r, zt)], .3, "#2f7d4f", "#cfe6d6")
        for solid in parts[-1]["shape"].solids():
            bb = solid.bounding_box()
            if bb.size.Z < 40 and bb.size.X < 60: v.path([(bb.min.X, bb.min.Z), (bb.max.X, bb.min.Z), (bb.max.X, bb.max.Z), (bb.min.X, bb.max.Z), (bb.min.X, bb.min.Z)], .15, "#2f7d4f")
        svg.append("</g>")
        text(112, 20, "Section through the hub (board parts shown as outlines)", 4, anchor="middle", bold=True)
        v.leader((13, 104), (150, 38), "Downrod Ø" + f(F.DR["od"])); v.leader((15.5, 72), (150, 52), "Coupler"); v.leader((7.5, 40), (150, 66), "Fixed shaft Ø" + f(F.SH["od"]) + ", wires inside")
        v.leader((-10.5, 25), (90, 40), "Retaining ring"); v.leader((62, 25), (182, 86), "Rotor housing"); v.leader((88, F.Z_ARM), (196, 100), "Arm")
        v.leader((-14, 19), (84, 52), "Two 6203 bearings"); v.leader((-26, 3), (72, 66), "Stator"); v.leader((-42, 11), (60, 80), "Winding"); v.leader((-57, 6), (46, 94), "Magnet, iron ring")
        v.leader((-26, PO["top"] - PO["top_t"] - 2), (46, 188), "Carrier plate"); v.leader((-r + 1, zt - .8), (46, 206), "Controller board"); v.leader((-40, F.FLOOR_OUT + 1), (46, 222), "Cover")
        v.dim((-F.RO["ring_r"], -F.RO["half_height"]), (-F.RO["ring_r"], F.RO["half_height"]), 13, None, True)
        ro = PO["od"] / 2
        v.dim((-ro, F.FLOOR_OUT), (ro, F.FLOOR_OUT), v(0, F.FLOOR_OUT)[1] + 9, None, pre="Ø"); v.dim((-r, zb), (r, zb), v(0, F.FLOOR_OUT)[1] + 17, None, pre="board Ø")
        v.dim((ro, PO["top"]), (ro, F.FLOOR_OUT), v(ro, 0)[0] + 24, None, True); v.dim((ro, F.BOARD_TOP), (ro, PO["top"] - PO["top_t"]), v(ro, 0)[0] + 12, None, True); v.dim((ro, zb), (ro, F.FLOOR_IN), v(ro, 0)[0] + 12, None, True)
        v.dim((-ro, -F.RO["half_height"]), (-ro, PO["top"]), v(-ro, 0)[0] - 5, None, True)
        b = View(320, 100, .95)
        vis, hid = project(["Pod cover", "Infrared", "Light", "Cover screw"], (0, 0, -1), (0, 1, 0)); b.edges(vis, .3)
        text(320, 15, "Pod from below", 4, anchor="middle", bold=True)
        # seen from below with +Y up, X runs to the left
        m = lambda x, y: (-x, y)
        b.leader(m(*PO["ir_xy"]), (262, 62), "Infrared window Ø14"); b.leader(m(*PO["led_xy"]), (258, 100), "Light Ø3"); b.leader(m(*PO["button_xy"]), (258, 112), "Pairing button hole Ø2.6")
        a = math.radians(PO["cover_screw_angles"][0]); b.leader(m(PO["cover_screw_r"] * math.cos(a), PO["cover_screw_r"] * math.sin(a)), (345, 36), "3 x M3 on R" + f(PO["cover_screw_r"]))
        c = View(320, 208, .72)
        c.path([(r * math.cos(i / 40 * math.pi), r * math.sin(i / 40 * math.pi)) for i in range(81)], .35)
        for x, y in F.HOLES: c.path([(x + 1.6 * math.cos(i / 10 * math.pi), -y + 1.6 * math.sin(i / 10 * math.pi)) for i in range(21)], .3)
        text(320, 168, "Board outline, component side", 4, anchor="middle", bold=True); c.dim((-r, 0), (r, 0), 248, None, pre="Ø")
        c.leader((F.HOLES[1][0], -F.HOLES[1][1]), (362, 186), "3 x Ø3.2 on R40")
        frame("Hub, controller pod and board", 2, "1:1, 0.95:1, 0.72:1", ["The pod does not turn. The controller comes out from below without touching the blades: undo 3 cover screws, 3 board screws and 2 plugs.", "Plastic pod keeps metal at least 25 mm from the Wi-Fi antenna."])
    else:
        v = View(40, 80, .56)
        vis, hid = project(["Blade 1", "Blade arm 1"], (0, 0, 1), (0, 1, 0)); v.edges(vis, .35); v.edges(hid, .18, HID, "2 1.2")
        text(205, 18, "Blade and arm from above", 4, anchor="middle", bold=True)
        r0 = B["root_radius_mm"]; cr, ct = F.chord(r0), F.chord(R)
        line(v(0, 0), v(R + 10, 0), .18, HID); line(v(0, 62), v(0, -62), .25, HID); text(v(0, 0)[0], v(0, 66)[1], "Fan axis", 3, HID, "middle")
        v.dim((0, -60), (R, -60), 146, "600 radius"); v.dim((0, -60), (r0, -60), 138, None); v.dim((r0, cr / 2), (R, cr / 2), 24, None)
        cv = View(60, 205, .9); text(40, 162, "Blade sections at their set angle (leading edge to the right)", 4, bold=True)
        for i, rr in enumerate((186, 300, 450, 569)):
            q = View(68 + 92 * i, 205, .42); text(68 + 92 * i, 224, f"at radius {rr}", 3, anchor="middle")
            pl = Plane(origin=(rr, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
            for name in ("Blade 1", "Blade arm 1"):
                sh = next(p["shape"] for p in parts if p["name"] == name)
                if sh.bounding_box().max.X < rr: continue
                for face in section(sh, pl).faces():
                    for wire in [face.outer_wire()] + list(face.inner_wires()): q.edges([[(-e.position_at(j / 8).Y, e.position_at(j / 8).Z - F.Z_ARM) for j in range(9)] for e in wire.edges()], .3 if name == "Blade 1" else .2, INK if name == "Blade 1" else DIM)
        x, y = 30, 236
        text(x, y, "Radius", 3.2, bold=True); text(x, y + 6, "Chord", 3.2, bold=True); text(x, y + 12, "Pitch angle", 3.2, bold=True); text(x, y + 18, "Thickness", 3.2, bold=True)
        for i, rr in enumerate((150, 225, 300, 375, 450, 525, 600)):
            X = x + 34 + 27 * i; text(X, y, rr, anchor="middle"); text(X, y + 6, f(round(F.chord(rr), 1)), anchor="middle"); text(X, y + 12, f(round(F.pitch(rr), 1)) + "°", anchor="middle"); text(X, y + 18, f(round(F.chord(rr) * F.BL["thickness"], 1)), anchor="middle")
        frame("Blade and arm", 3, "1:1.79, sections 1:2.4", ["Straight edges, clipped corners. Curved section, 4% camber, 6% thick, 2 mm minimum edge.", f"Arm: {f(F.AR['t'])} mm aluminium, 3 x M5 to the blade, 4 x M5 to the housing."])

    defs = '<defs><marker id="ar" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="11" markerHeight="11" orient="auto-start-reverse"><path d="M0 3L10 5L0 7z" fill="#a23c22"/></marker>'
    for k_, (pid, ang) in MAT.items(): defs += f'<pattern id="h{pid}" width="1.6" height="1.6" patternUnits="userSpaceOnUse" patternTransform="rotate({ang})"><rect width="1.6" height="1.6" fill="#f6f5f1"/><line x1="0" y1="0" x2="0" y2="1.6" stroke="#66736f" stroke-width=".22"/></pattern>'
    open(f"{out}/{sheet}.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 297" width="420mm" height="297mm" font-family="Segoe UI, DejaVu Sans, sans-serif">{defs}</defs>{"".join(svg)}</svg>')
    print(sheet, "done in", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
