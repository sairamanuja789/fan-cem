"""Outer shape of the "wing" fan: swept hollow blades that grow out of a lens-shaped hub. Numbers only, no CAD kernel.
Sizes come from parameters.json ("wing") and architecture/parameters.json. Millimetres, z up, z = 0 at the motor mid-plane.
Blade 1 lies along +X with its leading edge towards -Y: the fan turns anticlockwise seen from below."""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(f"{HERE}/../architecture/parameters.json")); M = json.load(open(f"{HERE}/parameters.json"))
B, AR, RO, W = A["blade"], M["arm"], M["rotor"], M["wing"]
WB, WH, WP = W["blade"], W["hub"], W["pod"]
R0, R1 = B["root_radius_mm"], B["sweep_mm"] / 2
Z_ARM = RO["ring_t"] + AR["t"] / 2


def step(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ hub skin (a body of revolution)
def low_z(r): return WH["z0"] - WH["depth"] * max(0.0, 1 - (r / WH["r"]) ** 2) ** (1 / WH["low_exp"])
def top_z(r): return WH["z0"] + WH["height"] * max(0.0, 1 - (r / WH["r"]) ** 2) ** (1 / WH["top_exp"])
def low_r(z): return WH["r"] * math.sqrt(1 - ((WH["z0"] - z) / WH["depth"]) ** WH["low_exp"])


def _meridian():
    """Hub skin measured along its surface from the widest point: + is up, - is down."""
    def arc(f, r1):
        a = np.linspace(0, math.acos(r1 / WH["r"]), 1600); r = WH["r"] * np.cos(a); z = np.array([f(q) for q in r])
        return r, z, np.concatenate([[0], np.cumsum(np.hypot(np.diff(r), np.diff(z)))])
    rt, zt, st = arc(top_z, 40); rl, zl, sl = arc(low_z, 86)
    return np.concatenate([-sl[::-1], st[1:]]), np.concatenate([rl[::-1], rt[1:]]), np.concatenate([zl[::-1], zt[1:]])


_MER = _meridian()
def meridian(m): return float(np.interp(m, _MER[0], _MER[1])), float(np.interp(m, _MER[0], _MER[2]))


# ------------------------------------------------------------------ blade
def base_chord(r): return B["chord_root_mm"] + (r - R0) / (R1 - R0) * (B["chord_tip_mm"] - B["chord_root_mm"])
def pitch(r): return B["pitch_root_deg"] + (r - R0) / (R1 - R0) * (B["pitch_tip_deg"] - B["pitch_root_deg"]) + WB["pitch_add_deg"]


def trim(r):
    """Share of the base chord cut from the leading and trailing edge to shape the tip."""
    s = min(max(0.0, (r - WB["tip_start"]) / (R1 - WB["tip_start"])), 1.0)
    cut = lambda depth, n: depth * (1 - math.sqrt(max(0.0, 1 - s ** n * .9985)))
    return cut(WB["tip_le"], 2.6), cut(WB["tip_te"], 7), s


def chord(r):
    a, b, _ = trim(r); return base_chord(r) * (1 - a - b)


def thickness(r):
    """Greatest thickness in mm: a share of the chord, plus extra near the arm, thinner towards the tip."""
    return (WB["thickness"] * base_chord(r) + WB["root_extra"] * (1 - step((r - AR["outer_r"] + 3) / 170))) * (1 - .6 * trim(r)[2] ** 4)


def sweep_deg(r):
    t = max(0.0, (r - R0) / (R1 - R0)); return WB["sweep_deg"] * t ** 2.2 - WB["sweep_fwd_deg"] * 4 * t * t * (1 - t)


def camber(x):
    m, p = WB["camber"], WB["camber_pos"]
    return m / p ** 2 * (2 * p * x - x * x) if x < p else m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x * x)


def half(x, t):
    """Half thickness of the section at chord fraction x, never under half the minimum edge except right at the nose."""
    y = 5 * t * (.2969 * math.sqrt(x) - .126 * x - .3516 * x * x + .2843 * x ** 3 - .1036 * x ** 4)
    return (max(y, 0) ** 3 + (WB["min_edge"] / 2 * min(1, math.sqrt(40 * x))) ** 3) ** (1 / 3)


def midline(r, x):
    """Middle of the section at chord fraction x: distance t forward of the blade axis and n above it."""
    a, b, s = trim(r); c0 = base_chord(r); f = 1 - a - b
    return (.5 - a - f * x) * c0, (1 - s ** 3) * (camber(x) - camber(.5)) * f * c0


def place(r, t, n):
    """Section coordinates to fan coordinates. Sections are flat, square to the swept radius."""
    a = math.radians(pitch(r)); th = math.radians(sweep_deg(r)); s = min(max(0.0, (r - WB["tip_start"]) / (R1 - WB["tip_start"])), 1.0)
    y = -t * math.cos(a) + n * math.sin(a)
    return (r * math.cos(th) - y * math.sin(th), r * math.sin(th) + y * math.cos(th), Z_ARM + t * math.sin(a) + n * math.cos(a) + WB["tip_rise"] * s ** 2.6)


def tip_radius():
    """Section radius whose farthest corner lands exactly on the sweep circle."""
    lo, hi = R1 - 5, R1
    for _ in range(50):
        r = (lo + hi) / 2; far = max(math.hypot(*place(r, *midline(r, x))[:2]) for x in (0, 1)); lo, hi = (r, hi) if far < R1 else (lo, r)
    return lo


# ------------------------------------------------------------------ cross-section properties of the hollow blade
def section(r, wall=None, n=600):
    """Area, centroid, bending inertias (flap about the chord line, edgewise) and torsion constant. mm units.
    Skins of the given wall, two spars, solid nose and tail where the hollow would be under 1 mm high."""
    wall = WB["wall"] if wall is None else wall; t = thickness(r); a, b, _ = trim(r); c = chord(r); hollow = WB["hollow_from"] <= r <= WB["hollow_to"]
    x = (np.arange(n) + .5) / n; dx = c / n
    h = np.array([half(q, t) for q in x]); mid = np.array([midline(r, q) for q in x]); tt, nn = mid[:, 0], mid[:, 1]
    hi = np.where(h - wall > .5, h - wall, 0) if hollow else np.zeros(n)
    hi[(x * c < wall) | ((1 - x) * c < wall)] = 0
    for s in spars(r): hi[abs(tt - s) < WB["spar_t"] / 2] = 0
    area = (2 * (h - hi) * dx).sum(); ct, cn = (2 * (h - hi) * dx * tt).sum() / area, (2 * (h - hi) * dx * nn).sum() / area
    flap = (2 * (h ** 3 - hi ** 3) / 3 * dx + 2 * (h - hi) * dx * (nn - cn) ** 2).sum(); edge = (2 * (h - hi) * dx * (tt - ct) ** 2).sum()
    if hollow:
        cell = hi > 0; encl = (2 * (h - wall / 2)[cell] * dx).sum(); per = 2 * cell.sum() * dx + 4 * h.max(); torsion = 4 * encl ** 2 * wall / per
    else: torsion = (4 / 3 * (2 * h) ** 3 / 4 * dx).sum()
    return dict(area=area, t=ct, n=cn, flap=flap, edge=edge, torsion=torsion, top=(nn + h).max() - cn, bottom=cn - (nn - h).min(), nose=tt.max() - ct, tail=ct - tt.min())


def spars(r):
    """Positions of the two spars, forward of the blade axis. They pass either side of the arm, then close in with the chord."""
    if not WB["hollow_from"] <= r <= WB["spar_to"]: return []
    s = AR["outer_w"] / 2 + WB["spar_t"] / 2; k = 1 if r <= AR["outer_r"] + 8 else base_chord(r) / base_chord(AR["outer_r"] + 8) - .25 * (r - AR["outer_r"] - 8) / (R1 - AR["outer_r"])
    a, b, _ = trim(r); shift = -(a - b) / 2 * base_chord(r) * .8
    return [s * k + shift, -s * k + shift]


# ------------------------------------------------------------------ blade surface as rows of points, from the hub outwards
def foot(x, s):
    """Where the blade skin meets the hub: an oval lying in the hub skin. Returns the point and the outward normal there."""
    th = (x - .5) * 2 * math.radians(WB["foot_deg"]); e = math.sqrt(max(0.0, 1 - (2 * x - 1) ** 2))
    m = s * ((WB["foot_up"] if s > 0 else WB["foot_down"]) * e + WB["min_edge"] / 2 * x) + WB["foot_tilt"] * (1 - 2 * x)
    (r, z), (ra, za), (rb, zb) = meridian(m), meridian(m - .4), meridian(m + .4); nr, nz = zb - za, ra - rb; q = math.hypot(nr, nz)
    return (r * math.cos(th), r * math.sin(th), z), (nr / q * math.cos(th), nr / q * math.sin(th), nz / q)


def row(r, xs, sd):
    t = thickness(r); return np.array([place(r, a, b + s * half(x, t)) for x, s in zip(xs, sd) for a, b in [midline(r, x)]])


def skin(n=60, root=52, outer=(44, 90)):
    """Rows of points: upper trailing edge, over the top to the leading edge, back underneath. Returns rows and the radius of each."""
    xu = [(1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]; xs = xu[::-1] + xu[1:]; sd = [1] * (n + 1) + [-1] * n
    rj, tip, ts = WB["join_r"], tip_radius(), WB["tip_start"]
    F, N = (np.array(q) for q in zip(*(foot(x, s) for x, s in zip(xs, sd))))
    P = row(rj, xs, sd); dP = (row(rj + 1, xs, sd) - row(rj - 1, xs, sd)) / 2
    go = P - F; T = go - (go * N).sum(1)[:, None] * N; T /= np.linalg.norm(T, axis=1)[:, None]; D = np.linalg.norm(go, axis=1)[:, None]      # leaves the hub along its own skin
    rows, span = [], []
    for k in range(root):
        u = k / root; span.append(110 + (rj - 110) * u)
        rows.append((2 * u ** 3 - 3 * u * u + 1) * F + (u ** 3 - 2 * u * u + u) * T * D * .95 + (3 * u * u - 2 * u ** 3) * P + (u ** 3 - u * u) * dP * D)
    rs = [rj + (ts - rj) * i / outer[0] for i in range(outer[0])] + [ts + (tip - ts) * math.sin(i / outer[1] * math.pi / 2) for i in range(outer[1] + 1)]
    V = np.array(rows + [row(r, xs, sd) for r in rs]); m = V.shape[1]
    # the surface folds tightly where the thin edges reach the hub: relax it there, as in the concept model
    wt = np.zeros((len(V), 1, 1)); a, b = 1, root + 6
    for i in range(a, b): wt[i] = min(1, (i - a + 1) / 5, (b - i) / 8)
    e = np.abs(np.arange(m) - n) / n; we = np.clip(1 - np.minimum(e, 1 - e) / .28, 0, 1)[None, :, None]
    for _ in range(60):
        lf, rg = np.concatenate([V[:, :1], V[:, :-1]], 1), np.concatenate([V[:, 1:], V[:, -1:]], 1)
        V = V + .5 * wt * we * ((np.vstack([V[:1], V[:-1]]) + np.vstack([V[1:], V[-1:]]) + lf + rg) / 4 - V)
    # keep the trailing edge at its least thickness
    up, lo = V[:, 0].copy(), V[:, -1].copy(); d = up - lo; L = np.linalg.norm(d, axis=1); k = np.maximum(WB["min_edge"] * .9 / np.maximum(L, 1e-6), 1)
    V[:, 0] = (up + lo) / 2 + d / 2 * k[:, None]; V[:, -1] = (up + lo) / 2 - d / 2 * k[:, None]
    return V, np.array(span + rs), np.array(xs)


def skin_over_arm():
    """Thinnest plastic above or below the metal arm, in mm, measured on the finished surface."""
    V, span, xs = skin(); n = V.shape[1] // 2; worst = 99.0; w, h, s = AR["outer_w"] / 2, AR["t"] / 2, AR["sink"]
    for r in np.linspace(R0, AR["outer_r"], 9):
        o, ex, ez = (np.array(place(r, *q)) for q in ((0, 0), (1, 0), (0, 1))); ex, ez = ex - o, ez - o; ax = np.cross(ex, ez); ax /= np.linalg.norm(ax)
        d = (V - o) @ ax; i = np.arange(V.shape[1]); k = np.array([np.where(np.diff(np.sign(d[:, j])))[0][0] for j in i])      # where each lengthwise line crosses this section
        f = d[k, i] / (d[k, i] - d[k + 1, i]); P = V[k, i] + f[:, None] * (V[k + 1, i] - V[k, i]) - o; t, z = P @ ex, P @ ez
        for q in np.linspace(-w, w, 25):
            up, lo = np.interp(q, t[:n + 1], z[:n + 1]), np.interp(q, t[n:][::-1], z[n:][::-1]); worst = min(worst, up - (h - s), (-h - s) - lo)
    return float(worst)
