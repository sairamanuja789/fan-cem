"""CAD parts of the "wing" fan. fan_model.py calls build() when parameters.json says "shape": "wing". The outer shape itself is in wing.py.

Blade: one hollow moulding (two halves joined along the edges) with two spars. It slides over the metal arm; three screws go in from above.
Hub cover: an upper and a lower half that close round the blade roots. Air enters round the rod, passes the motor and leaves round the light ring."""
import math, warnings
import numpy as np
from build123d import *
from nanocct.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
from nanocct.BRepLib import BRepLib
import wing as G
warnings.filterwarnings("ignore", category=DeprecationWarning)

WB, WH, WP, AR = G.WB, G.WH, G.WP, G.AR
APEX, APEX_IN = (55.0, 0.0, 3.0), (62.0, 0.0, 3.0)        # points inside the hub that the blade roots aim at
pt = lambda p: tuple(float(c) for c in p)


# ------------------------------------------------------------------ helpers
def revolve_profile(points):
    """Body of revolution from (r, z) points; runs of three or more points become one smooth curve."""
    es, last = [], None
    for run in points:
        q = [(r, 0, z) for r, z in run]
        if last is not None and math.dist(last, q[0]) > 1e-6: es.append(Line(last, q[0]))
        if len(q) > 1: es.append(Line(*q) if len(q) == 2 else Spline(*q))
        last = q[-1]
    first = (points[0][0][0], 0, points[0][0][1])
    if math.dist(last, first) > 1e-6: es.append(Line(last, first))
    return revolve(Face(Wire(es)), Axis.Z, 360)


def closed(faces, what):
    sew = BRepBuilderAPI_Sewing(.02)
    for f in faces: sew.Add(f.wrapped)
    sew.Perform()
    if sew.NbFreeEdges(): raise ValueError(f"{what}: {sew.NbFreeEdges()} open edges")
    so = BRepBuilderAPI_MakeSolid(Shell(sew.SewedShape()).wrapped).Solid(); BRepLib.OrientClosedSolid_s(so); return Solid(so)


def loft_closed(loops, apex, what):
    """Solid through loops of edges, closed by a flat face at the far end and a point at the near end."""
    wires = [Wire([Line(*p) if len(p) == 2 else Spline(*p) for p in lp]) for lp in loops]
    faces = list(Shell.make_loft(wires).faces()) + list(Shell.make_loft([Vertex(*apex), wires[0]], True).faces()) + [Face(wires[-1])]
    return closed(faces, what)


def offset_curve(p, d):
    out = []
    for i in range(len(p)):
        a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]; L = math.dist(a, b); out.append((p[i][0] - (b[1] - a[1]) / L * d, p[i][1] + (b[0] - a[0]) / L * d))
    return out


# ------------------------------------------------------------------ hub cover
def hub_curves(d=0.0, r_top=0.0, z_low=None):
    """Lower and upper hub skin as (r, z) points, moved inwards by d. Without z_low the lower skin runs to the axis."""
    z0, R = WH["z0"], WH["r"]
    lows = [z0 - (z0 - (z_low if z_low is not None else -WH["depth"] + z0)) * (1 - i / 26) ** 1.4 for i in range(27)]
    low = [(G.low_r(z), z) for z in lows]; up = [(R * math.cos(a), G.top_z(R * math.cos(a))) for a in (i / 26 * math.acos(r_top / R) for i in range(27))]
    if not d: return low, up
    lo, uo = offset_curve(low, d), offset_curve(up, d)
    lo, uo = [p for p in lo[:-1] if p[1] < z0 - .4] + [(R - d, z0)], [(R - d, z0)] + [p for p in uo[1:] if p[1] > z0 + .4]; return lo, uo


def hub_inside(d):
    """Everything more than d below the hub skin."""
    lo, up = hub_curves(d); lo[0], up[-1] = (0.0, G.WH["z0"] - WH["depth"] + d), (0.0, up[-1][1]); return revolve_profile([lo, up])


def foot_loop(gap=0.0, n=30):
    xs = [(1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    q = [G.foot(x, 1) for x in xs[::-1]] + [G.foot(x, -1) for x in xs[1:]]; P, N = np.array([a for a, b in q]), np.array([b for a, b in q])
    if gap:
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; C = np.cross(N, T); mid = P.mean(0)
        C *= np.sign((C * (P - mid)).sum(1))[:, None]; P = P + gap * C
    return P


def root_cutter():
    """Cone from inside the hub through the blade root outline, one seam wider all round."""
    P = foot_loop(WB["seam"]); a = np.array(APEX); x = WH["r"] + 8; Q = [pt(a + (p - a) * (x - a[0]) / (p[0] - a[0])) for p in P]
    w = Wire([Spline(*Q), Line(Q[-1], Q[0])]); return closed(list(Shell.make_loft([Vertex(*APEX), w], True).faces()) + [Face(w)], "root cutter")


def hub_cover(cyl):
    w, R, pr = WH["wall"], WH["r"], WH["post_r"]
    low, up = hub_curves(0, WH["top_open_r"], WH["lip_z"]); lo, uo = hub_curves(w, WH["top_open_r"], WH["lip_z"])
    lo[0] = (low[0][0] - w * 1.05, WH["lip_z"]); uo[-1] = (WH["top_open_r"], up[-1][1] - w)
    z0 = WH["z0"]; cut = root_cutter(); cuts = [Rot(0, 0, 120 * k) * cut for k in range(3)]; half = {}
    zone = hub_inside(w / 2)
    for name, a, b in (("lower", low, lo), ("upper", up, uo)):
        body = revolve_profile([a, b[::-1]])
        for k in range(3):
            q = Rot(0, 0, 60 + 120 * k)
            if name == "lower":
                post = Pos(pr, 0, -20) * Cylinder(4.5, 34) + Pos(pr + 18, 0, -18.5) * Box(30, 2, 31)
                post = (post & zone) - cyl(pr, 0, -40, 0, 1.7) - cyl(pr, 0, -40, -9, 3.0)
            else:
                post = Pos(pr, 0, 19) * Cylinder(4.5, 32) + Pos(pr + 14, 0, 17) * Box(24, 2, 26)
                post = (post & zone) - cyl(pr, 0, 0, 12, 2.0)
            body += q * post
        for c in cuts: body -= c
        half[name] = body
    return half


# ------------------------------------------------------------------ blade
def cad_rows(V, span):
    """The rows the CAD surface passes through: close together where the shape turns, wide apart where it is calm."""
    rj = 52; return [0, 3, 7, 12, 18, 24, 30, 36, 42, 48, rj, rj + 7, rj + 15, rj + 23, rj + 31, rj + 38, rj + 44] + \
        [int(np.searchsorted(span, r)) for r in (450, 480, 510, 535, 556, 572, 583, 590.5, 595.5, 598.3)] + [len(V) - 1]


def cavity_loops(V, span, xs, rows, points=17):
    """Inner surface, one wall below the skin, as loops of four edges. The hollow ends where it would be too thin to mould."""
    n = V.shape[1] // 2; wall = WB["wall"]; du, dv = np.gradient(V, axis=0), np.gradient(V, axis=1)
    N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[:, :, None]; x = xs[n:]; loops = []
    for i in rows:
        up, lo = V[i, :n + 1][::-1], V[i, n:]; d = up - lo; g = np.linalg.norm(d, axis=1); g[0] = max(g[0], 1e-6); d = d / g[:, None]; d[0] = d[1]
        wu, wl = (wall / np.clip(np.abs((d * q).sum(1)), .62, 1) for q in (N[i, :n + 1][::-1], N[i, n:]))
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff((up + lo) / 2, axis=0), axis=1))]; ok = (g - wu - wl > 1.0) & (run > wall * 1.1) & (run[-1] - run > wall * 1.1)
        k = np.where(ok)[0]; k = np.arange(k[0], k[-1] + 1); a, b = x[k[0]], x[k[-1]]
        q = [a + (b - a) * (1 - math.cos(math.pi * j / (points - 1))) / 2 for j in range(points)]
        at = lambda S: np.array([[np.interp(v, x[k], S[k, c]) for c in range(3)] for v in q])
        U, L = at(up - d * wu[:, None]), at(lo + d * wl[:, None]); U, L = [pt(p) for p in U], [pt(p) for p in L]
        loops.append([U[::-1], [U[0], L[0]], L, [L[-1], U[-1]]])
    return loops


def slab(stations, t0, t1, n0, n1):
    """Block that follows the blade: t0..t1 along the chord (functions of radius), n0..n1 across it."""
    fs = [Wire.make_polygon([G.place(r, t0(r), n0), G.place(r, t1(r), n0), G.place(r, t1(r), n1), G.place(r, t0(r), n1)]) for r in stations]
    return Solid.make_loft(fs, True)


def blade_solid(arm):
    V, span, xs = G.skin(); rows = cad_rows(V, span); n = V.shape[1] // 2
    outer = [[[pt(V[i, j]) for j in range(0, 2 * n + 1, 3)], [pt(V[i, -1]), pt(V[i, 0])]] for i in rows]
    skin = loft_closed(outer, APEX, "blade skin") - hub_inside(WH["wall"])
    ins = [i for i in rows if span[i] <= WB["hollow_to"]]; hollow = loft_closed(cavity_loops(V, span, xs, ins), APEX_IN, "blade hollow")
    # what stays inside the hollow: two spars, a sleeve round the metal arm, a pillar under each screw head
    w, sk, r_in, r_out = AR["outer_w"] / 2, AR["sink"], G.R0 - 4, AR["outer_r"]; ts = WB["spar_t"]; keep = []
    st = [r_in, 180, r_out, r_out + 8, 260, 300, 350, 400, 450, 490, WB["spar_to"]]
    for s in (0, 1): keep.append(slab(st, lambda r: G.spars(r)[s] - ts / 2, lambda r: G.spars(r)[s] + ts / 2, -30, 30))
    keep.append(slab([r_in, 180, r_out + 2], lambda r: -w - ts, lambda r: w + ts, -AR["t"] / 2 - sk - 1.8, AR["t"] / 2 - sk + 1.8))
    screws, holes = [], []
    for r in AR["bolts_blade"]:
        o = np.array(G.place(r, 0, 0)); z = np.array(G.place(r, 0, 1)) - o; at = Location(Plane(origin=pt(o), z_dir=pt(z)))
        i = int(np.argmin([abs(math.hypot(*V[i, n // 2, :2]) - r) for i in range(len(V))])); top = float((V[i, n // 2] - o) @ z)      # height of the skin above the arm
        c = lambda a, b, q: at * Pos(0, 0, (a + b) / 2) * Cylinder(q, b - a)
        keep.append(c(0, 25, 7)); seat = top - .8 - 2.8; low = -AR["t"] / 2 - sk
        holes += [c(low, 25, 2.6), c(seat, 25, 4.9)]; screws.append(c(low, seat, 2.5) + c(seat, seat + 2.8, 4.6))
    for k in keep: hollow = hollow - k
    body = skin - hollow - arm
    for h in holes: body = body - h
    return body, screws, [c for c in holes[::2]]


# ------------------------------------------------------------------ everything else
def lens(cyl, cs, F):
    """Dark cover under the controller. It passes infrared, so the receiver needs no window."""
    zr, w = WP["rim_z"], WP["wall"]; rr = G.low_r(zr); f = lambda r: G.low_z(r)
    out = [(rr * math.cos(i / 24 * math.pi / 2), 0) for i in range(25)]; out = [(r, f(r)) for r, _ in out]; out[-1] = (0.0, f(0)); inn = offset_curve(out, -w); inn[0] = (rr - w * 1.02, zr); inn[-1] = (0.0, f(0) + w)
    solid = revolve_profile([out, [(0.0, zr)]]); body = revolve_profile([out, inn[::-1]]); caps, screws = [], []
    for x, y in cs:
        z = f(math.hypot(x, y)); body += cyl(x, y, z - 4, F.PO["parting"], 3.9) & solid
        body -= cyl(x, y, z - 5, F.PO["parting"] + 1, 1.7) + cyl(x, y, z - 5, z + 5.8, 2.9)
        caps.append(cyl(x, y, z - 5, z + 2.6, 2.85) & solid); screws.append(cyl(x, y, z + 5.8, F.PO["parting"] + 7, 1.5) + cyl(x, y, z + 3.4, z + 5.8, 2.75))
    lx, ly = F.PO["led_xy"]; bx, by = F.PO["button_xy"]; body -= cyl(lx, ly, -95, -70, 1.5) + cyl(bx, by, -95, -70, 1.3)
    return body, caps, screws, cyl(lx, ly, -95, F.FLOOR_IN + 6, 1.4) & solid


def light_ring():
    zr, w = WP["rim_z"], WP["ring_wall"]; r = G.low_r(zr); a, top = r - 2.6, zr + WP["ring_h"]
    return revolve_profile([[(a - w, zr)], [(r - .5, zr)], [(r - .5, zr + 1.2)], [(a, zr + 1.2)], [(a, top)], [(a - w - 1.5, top)], [(a - w - 1.5, top - w)], [(a - w, top - w)]])


def sleeve():
    s = G.W["sleeve"]; f = lambda z: 14.9 + 9.4 * (1 - G.step((z - 92) / 95)) + 4.5 * math.exp(-(z - s["z0"]) / 11)
    z = [s["z0"] + (s["z1"] - s["z0"]) * i / 24 for i in range(25)]; return revolve_profile([[(f(q), q) for q in z], [(max(f(q) - s["wall"], 13.5), q) for q in z[::-1]]])


def canopy(ztop, hole):
    c = G.W["canopy"]; f = lambda r: ztop - c["depth"] * max(0, 1 - (r / c["r"]) ** 2) ** (1 / 2.6)
    p = [c["r"] * math.cos(i / 26 * math.acos(hole / c["r"])) for i in range(27)]; out = [(r, f(r)) for r in p]; inn = offset_curve(out, -c["wall"]); inn[0] = (c["r"] - c["wall"], ztop); inn[-1] = (hole, out[-1][1] + c["wall"])
    return revolve_profile([out, inn[::-1]])


if __name__ == "__main__":
    import time
    cyl = lambda x, y, z0, z1, r: Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0); t = time.time()
    def show(n, s): global t; print(f"{n:12s} {s.volume / 1000:7.1f} cm3  solids {len(s.solids())}  valid {s.is_valid}  z {s.bounding_box().min.Z:.1f}..{s.bounding_box().max.Z:.1f}  {time.time() - t:.1f} s", flush=True); t = time.time()
    show("light ring", light_ring()); show("sleeve", sleeve()); show("canopy", canopy(352.5, 14)); show("inside", hub_inside(1.8)); show("cutter", root_cutter())
    h = hub_cover(cyl); show("hub lower", h["lower"]); show("hub upper", h["upper"])
    V, span, xs = G.skin(); rows = cad_rows(V, span); n = 60
    o = loft_closed([[[pt(V[i, j]) for j in range(0, 121, 3)], [pt(V[i, -1]), pt(V[i, 0])]] for i in rows], APEX, "skin"); show("skin", o)
    c = loft_closed(cavity_loops(V, span, xs, [i for i in rows if span[i] <= WB["hollow_to"]]), APEX_IN, "hollow"); show("hollow", c)
