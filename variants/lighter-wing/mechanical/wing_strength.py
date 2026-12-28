"""Airflow, vibration and strength of the wing blade, next to the first design. Writes reports/gate-6/wing-analysis.{json,md}.
Evidence: analytical. The blade and arm are a bent 3D beam clamped at the housing, so sweep, twist and their coupling count.
Not covered: joints, creep, fatigue, flutter, moulding flaws and impact. This is not a safety verification."""
import json, math, os, sys
import numpy as np
from scipy.linalg import eigh
import wing as G
sys.path.insert(0, f"{G.HERE}/blades")
import screening as S
import blade_arm as BA

A, AR, B = G.A, G.AR, G.B
E, RHO = BA.E, BA.RHO
NU = {"aluminium": .33, "abs": .37}
YIELD = {"abs": 40.0, "aluminium": 145.0}       # MPa, typical data-sheet strength: ABS moulding grade, 5052-O to 6063-T5 sheet


def wing_concept(): return dict(chord=lambda r: G.chord(r * 1000) / 1000, pitch=lambda r: G.pitch(r * 1000), cd0=0.016, r0=G.R0 / 1000)
CLASSIC = S.CONCEPTS["C: wide slow airfoil"]


def airflow():
    """Both blades on the same shaft power, so the motor and its speeds stay as designed."""
    top = A["speeds"][-1]; out = {}
    for name, c in (("classic", CLASSIC), ("wing", wing_concept())):
        rpm = S.rpm_for_power(c, top["shaft_w"]); t, q, cl = S.rotor(c, rpm)
        out[name] = dict(rpm=rpm, thrust=t, torque=q, cl=cl, power_at_design_rpm=S.rotor(c, top["rpm"])[1] * top["rpm"] * 2 * math.pi / 60)
    k = math.sqrt(out["wing"]["thrust"] / out["classic"]["thrust"]); p = A["prediction"]
    out["ratio"] = k; out["air_cmm"] = [round(p[n] * k) for n in ("air_low", "air_cmm", "air_high")]
    return out


# ------------------------------------------------------------------ beam model
def arm_twist(r, wing):
    end = G.R0 - 4; p = G.pitch(r) if wing else BA_pitch(r); p0 = G.pitch(end) if wing else BA_pitch(end)
    return 0 if r < 100 else p0 * (r - 100) / (end - 100) if r < end else p


def BA_pitch(r): return B["pitch_root_deg"] + (r - G.R0) / (G.R1 - G.R0) * (B["pitch_tip_deg"] - B["pitch_root_deg"])


def station(r, wing):
    """Layers at radius r: (material, area, flap, edge, torsion, top, bottom, nose, tail), axis point and chord angle."""
    layers = []; pos = np.array([r, 0.0, G.Z_ARM]); ang = arm_twist(r, wing)
    if r < AR["outer_r"]:
        w = AR["inner_w"] if r < 100 else AR["outer_w"]; t = AR["t"]
        layers.append((AR["material"], w * t, w * t ** 3 / 12, t * w ** 3 / 12, w * t ** 3 / 3, t / 2, t / 2, w / 2, w / 2))
    if r >= G.R0 and wing:
        s = G.section(min(r, G.TIP)); layers.append(("abs", s["area"], s["flap"], s["edge"], s["torsion"], s["top"], s["bottom"], s["nose"], s["tail"]))
        p = np.array(G.place(min(r, G.TIP), s["t"], s["n"])); k = G.step((r - G.R0) / (AR["outer_r"] + 10 - G.R0)); pos = pos * (1 - k) + p * k
    elif r >= G.R0:
        s = (r - G.R0) / (G.R1 - G.R0); c = B["chord_root_mm"] + s * (B["chord_tip_mm"] - B["chord_root_mm"]); t = BA.BL["thickness"] * c
        layers.append(("abs", .685 * c * t, .0378 * c * t ** 3 + .0095 * c * t * (2 * BA.BL["camber"] * c) ** 2, .0365 * c ** 3 * t, .16 * c * t ** 3, t / 2 + .02 * c, t / 2 + .02 * c, c / 2, c / 2))
    return layers, pos, ang


def model(wing, n=70):
    r = np.concatenate([np.linspace(G.RO["ring_r"], AR["outer_r"], 24), np.linspace(AR["outer_r"], G.R1, n - 22)[1:]])
    pos = np.array([station(q - (1e-6 if i else 0), wing)[1] for i, q in enumerate(r)]) * 1e-3
    els = []
    for i in range(len(r) - 1):
        m = (r[i] + r[i + 1]) / 2; layers, _, ang = station(m, wing); d = pos[i + 1] - pos[i]; L = np.linalg.norm(d); ex = d / L
        a = math.radians(ang); c = np.array([0, -math.cos(a), math.sin(a)]); th = math.radians(G.sweep_deg(m)) if wing else 0      # chord direction, towards the leading edge
        c = np.array([-c[1] * math.sin(th), c[1] * math.cos(th), c[2]]); ey = c - ex * (c @ ex); ey /= np.linalg.norm(ey); ez = np.cross(ex, ey)
        ea = sum(E[k[0]] * k[1] for k in layers) * 1e-6; ef = sum(E[k[0]] * k[2] for k in layers) * 1e-12; ee = sum(E[k[0]] * k[3] for k in layers) * 1e-12
        gj = sum(E[k[0]] / 2 / (1 + NU[k[0]]) * k[4] for k in layers) * 1e-12; ml = sum(RHO[k[0]] * k[1] for k in layers) * 1e-6
        if wing and G.WB["hollow_from"] <= m < G.R0: ml += RHO["abs"] * root_area(m) * 1e-6     # root cover: weight only, it does not carry load
        els.append(dict(i=i, L=L, T=np.array([ex, ey, ez]), ea=ea, ef=ef, ee=ee, gj=gj, ml=ml, ip=sum(RHO[k[0]] * (k[2] + k[3]) for k in layers) * 1e-12, layers=layers, r=m))
    return r, pos, els


def root_area(r):
    """Plastic area of the hollow root cover at radius r: an oval that grows towards the hub."""
    k = (G.R0 - r) / (G.R0 - 110); h = G.thickness(G.R0) / 2 + 1 + (32 - G.thickness(G.R0) / 2) * k ** 2; w = G.base_chord(G.R0) / 2
    return math.pi * (3 * (h + w) - math.sqrt((3 * h + w) * (h + 3 * w))) * G.WB["wall"]


def assemble(pos, els, omega=0, tension=None):
    n = len(pos) * 6; K = np.zeros((n, n)); Ma = np.zeros((n, n))
    for e, N in zip(els, tension if tension is not None else [0] * len(els)):
        L, ea, ef, ee, gj, m = e["L"], e["ea"], e["ef"], e["ee"], e["gj"], e["ml"]; k = np.zeros((12, 12)); q = np.zeros((12, 12))
        k[np.ix_([0, 6], [0, 6])] += ea / L * np.array([[1, -1], [-1, 1]]); k[np.ix_([3, 9], [3, 9])] += gj / L * np.array([[1, -1], [-1, 1]])
        q[np.ix_([0, 6], [0, 6])] += m * L / 6 * np.array([[2, 1], [1, 2]]); q[np.ix_([3, 9], [3, 9])] += e["ip"] * L / 6 * np.array([[2, 1], [1, 2]])
        bend = lambda ei: ei / L ** 3 * np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L], [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]])
        geo = N / (30 * L) * np.array([[36, 3 * L, -36, 3 * L], [3 * L, 4 * L * L, -3 * L, -L * L], [-36, -3 * L, 36, -3 * L], [3 * L, -L * L, -3 * L, 4 * L * L]])
        mas = m * L / 420 * np.array([[156, 22 * L, 54, -13 * L], [22 * L, 4 * L * L, 13 * L, -3 * L * L], [54, 13 * L, 156, -22 * L], [-13 * L, -3 * L * L, -22 * L, 4 * L * L]])
        for idx, ei, sg in (([1, 5, 7, 11], ee, 1), ([2, 4, 8, 10], ef, -1)):          # y: edgewise, z: flap (rotation sign flips)
            f = np.outer(s := np.array([1, sg, 1, sg]), s); k[np.ix_(idx, idx)] += (bend(ei) + geo) * f; q[np.ix_(idx, idx)] += mas * f
        R = np.kron(np.eye(4), e["T"]); d = np.r_[6 * e["i"]:6 * e["i"] + 12]; K[np.ix_(d, d)] += R.T @ k @ R; Ma[np.ix_(d, d)] += R.T @ q @ R
    if omega:
        flat = np.tile([1, 1, 0, 0, 0, 0], len(pos)).astype(float); K -= omega ** 2 * Ma * np.outer(flat, flat)
    return K, Ma


def loads(pos, els, omega, lift, gravity):
    f = np.zeros(len(pos) * 6)
    for e in els:
        i = e["i"]; mid = (pos[i] + pos[i + 1]) / 2; w = e["ml"] * e["L"]
        F = np.array([omega ** 2 * mid[0] * w, omega ** 2 * mid[1] * w, -9.81 * w * gravity])
        if lift and e["r"] >= G.R0: F[2] += np.interp(e["r"] / 1000, *lift) / G.B["count"] * (min(1, e["L"] / 1) * e["L"])
        f[6 * i:6 * i + 3] += F / 2; f[6 * i + 6:6 * i + 9] += F / 2
    return f


def forces(pos, els, u, K0=None):
    """Axial force, bending and twist at the inner end of every element, from equilibrium of what lies outside it."""
    out = []
    for e in els:
        d = u[6 * e["i"]:6 * e["i"] + 12]; R = np.kron(np.eye(4), e["T"]); v = R @ d; L = e["L"]
        N = e["ea"] / L * (v[6] - v[0]); T = e["gj"] / L * (v[9] - v[3])
        Mf = e["ef"] / L ** 2 * np.array([6 * (v[2] - v[8]) - L * (4 * v[4] + 2 * v[10]), 6 * (v[2] - v[8]) - L * (2 * v[4] + 4 * v[10])])
        Me = e["ee"] / L ** 2 * np.array([6 * (v[1] - v[7]) + L * (4 * v[5] + 2 * v[11]), 6 * (v[1] - v[7]) + L * (2 * v[5] + 4 * v[11])])
        out.append((N, abs(Mf).max(), abs(Me).max(), abs(T)))
    return out


def solve(wing, rpm, lift=None, gravity=1):
    r, pos, els = model(wing); om = rpm * 2 * math.pi / 60; f = loads(pos, els, om, lift, gravity); ten = None
    for _ in range(4):                       # tension stiffens the beam, so iterate
        K, Ma = assemble(pos, els, om, ten); u = np.zeros(len(f)); u[6:] = np.linalg.solve(K[6:, 6:], f[6:]); fo = forces(pos, els, u); ten = [q[0] for q in fo]
    stress = {}
    for e, (N, mf, me, t) in zip(els, fo):
        for k in e["layers"]:
            s = E[k[0]] * (abs(N) / e["ea"] + mf / e["ef"] * max(k[5], k[6]) * 1e-3 + me / e["ee"] * max(k[7], k[8]) * 1e-3) / 1e6
            if s > stress.get(k[0], (0, 0))[0]: stress[k[0]] = (s, e["r"])
    w2, V = eigh(K[6:, 6:], Ma[6:, 6:], subset_by_index=[0, 4]); hz = np.sqrt(np.maximum(w2, 0)) / 2 / math.pi; kind = []
    for j in range(5):
        v = V[:, j].reshape(-1, 6); en = [sum(v[:, 2] ** 2), sum(v[:, 0] ** 2 + v[:, 1] ** 2)]; kind.append("flap" if en[0] > en[1] else "edge")
    tip = u[-6:]
    return dict(hz=hz, kind=kind, stress=stress, tip_mm=tip[2] * 1e3, twist_deg=math.degrees(tip[3]), mass=sum(e["ml"] * e["L"] for e in els), root_n=fo[0][0], root_nm=fo[0][1], shapes=V)


def flap_table(wing):
    rows = []
    for s in A["speeds"]:
        d = solve(wing, s["rpm"]); f = next(h for h, k in zip(d["hz"], d["kind"]) if k == "flap"); per = s["rpm"] / 60
        k = min(range(1, 7), key=lambda h: abs(f / per - h) / h); rows.append((s["speed"], s["rpm"], per, f, k, abs(f / per - k) / k))
    return rows


G.TIP = G.tip_radius()

if __name__ == "__main__":
    for r, q in zip(BA.report()[0], flap_table(False)): print(f"check on the first design, speed {r[0]:>5}: old model {r[3] / r[2]:.3f}/rev, this model {q[3] / q[2]:.3f}/rev")
