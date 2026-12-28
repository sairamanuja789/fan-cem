"""Blade and arm as a cantilever: static stress and first flapping frequency, compared with rotation harmonics.
Evidence: analytical estimate. It ignores joints, fatigue, damping and flutter, and is not a safety verification."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(f"{HERE}/../architecture/parameters.json")); M = json.load(open(f"{HERE}/parameters.json"))
B, AR, BL, RO = A["blade"], M["arm"], M["blade"], M["rotor"]
E = {"steel": 200e9, "aluminium": 70e9, "abs": 2.3e9, "abs_gf20": 5.5e9}
RHO = {k: v * 1000 for k, v in M["density_g_cm3"].items()}
R0, R1 = B["root_radius_mm"], B["sweep_mm"] / 2


def sections(r):
    """EI (N.m2) and mass per length (kg/m) at radius r in mm."""
    ei = m = 0.0
    if r < AR["outer_r"]:
        w = AR["inner_w"] if r < 100 else AR["outer_w"]
        ei += E[AR["material"]] * (w * AR["t"] ** 3 / 12) * 1e-12; m += RHO[AR["material"]] * w * AR["t"] * 1e-6
    if r >= R0:
        s = (r - R0) / (R1 - R0); c = B["chord_root_mm"] + s * (B["chord_tip_mm"] - B["chord_root_mm"])
        t = BL["thickness"] * c
        # airfoil: area 0.685 c t; bending inertia about its own middle 0.0378 c t^3, plus the curved mean line
        ei += E[BL["stiffness"]] * (0.0378 * c * t ** 3 + 0.0095 * c * t * (2 * BL["camber"] * c) ** 2) * 1e-12
        m += RHO[BL["material"]] * 0.685 * c * t * 1e-6
    return ei, m


def solve(rpm, n=60):
    x = np.linspace(RO["ring_r"], R1, n + 1) * 1e-3; L = np.diff(x)
    K = np.zeros((2 * n + 2,) * 2); Ma = np.zeros_like(K)
    mid = [(x[i] + x[i + 1]) / 2 for i in range(n)]
    sec = [sections(r * 1e3) for r in mid]
    om = rpm * 2 * math.pi / 60
    tension = [sum(sec[j][1] * L[j] * om ** 2 * mid[j] for j in range(i, n)) for i in range(n)]
    for i, l in enumerate(L):
        ei, m = sec[i]; d = slice(2 * i, 2 * i + 4)
        K[d, d] += ei / l ** 3 * np.array([[12, 6 * l, -12, 6 * l], [6 * l, 4 * l * l, -6 * l, 2 * l * l], [-12, -6 * l, 12, -6 * l], [6 * l, 2 * l * l, -6 * l, 4 * l * l]])
        K[d, d] += tension[i] / (30 * l) * np.array([[36, 3 * l, -36, 3 * l], [3 * l, 4 * l * l, -3 * l, -l * l], [-36, -3 * l, 36, -3 * l], [3 * l, -l * l, -3 * l, 4 * l * l]])
        Ma[d, d] += m * l / 420 * np.array([[156, 22 * l, 54, -13 * l], [22 * l, 4 * l * l, 13 * l, -3 * l * l], [54, 13 * l, 156, -22 * l], [-13 * l, -3 * l * l, -22 * l, 4 * l * l]])
    k, ma = K[2:, 2:], Ma[2:, 2:]
    f = np.sqrt(np.sort(np.linalg.eigvals(np.linalg.solve(ma, k)).real)[:2]) / 2 / math.pi
    w = np.zeros(2 * n + 2)
    for i, l in enumerate(L):
        q = sec[i][1] * 9.81; w[2 * i:2 * i + 4] += q * l / 2 * np.array([1, l / 6, 1, -l / 6])
    droop = np.linalg.solve(k, w[2:])[-2] * 1e3
    mass = sum(s[1] * l for s, l in zip(sec, L)); mom = sum(s[1] * l * 9.81 * (r - x[0]) for s, l, r in zip(sec, L, mid))
    return f, droop, mass, mom, tension[0]


def report():
    rows = []
    for s in A["speeds"]:
        f, droop, mass, mom, cf = solve(s["rpm"]); per = s["rpm"] / 60
        k = min(range(1, 7), key=lambda h: abs(f[0] / per - h)); rows.append((s["speed"], s["rpm"], per, f[0], k, abs(f[0] - k * per) / (k * per)))
    thrust_m = 0.0
    z = AR["inner_w"] * AR["t"] ** 2 / 6 * 1e-9
    stress = mom / z / 1e6 + cf / (AR["inner_w"] * AR["t"]) 
    return rows, dict(droop_mm=droop, blade_and_arm_kg=mass, root_moment_nm=mom, centrifugal_n=cf, stress_mpa=stress, f1=f[0], f2=f[1])


if __name__ == "__main__":
    rows, d = report()
    print({k: round(float(v), 2) for k, v in d.items()})
    for r in rows: print(f"speed {r[0]:>5} {r[1]:5.0f} rpm  1/rev {r[2]:.2f} Hz  flap {r[3]:.1f} Hz = {r[3] / r[2]:.2f} per rev  nearest {r[4]}/rev, {r[5] * 100:.0f}% away")
