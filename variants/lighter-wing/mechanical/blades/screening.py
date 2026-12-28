#!/usr/bin/env python3
"""Compare original blade concepts with blade element momentum theory (BEMT).

Evidence: analytical. The model covers a rotor in still air, away from the ceiling, with a
Prandtl tip loss and generic low-Reynolds airfoil curves (Re about 1e5). It ignores wake swirl,
hub blockage and ceiling effects. Use it to rank concepts, not to promise airflow.

Rated airflow counts air entrained below the fan, so it is tied to rotor thrust (jet momentum)
with a factor calibrated on makers' published fans:  Q = k * sqrt(thrust).

BEMT is optimistic, while the published fans are real. Each prediction for our blades is
therefore cut by REALISM, an assumed 5 to 25% loss of figure of merit.
"""
import json
import math
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RHO, R_TIP, BLADES = 1.2, 0.600, 3
AREA = math.pi * R_TIP ** 2
REALISM = (0.75, 0.95)
CL_SLOPE, ALPHA0, CL_MAX = 5.5, math.radians(-4.0), 1.15   # per rad, zero-lift angle, stall limit

# Chord in metres, pitch in degrees, each at root (r = 0.15 m) and tip; straight lines between.
CONCEPTS = {
    "A: straight sheet": dict(chord=(0.130, 0.130), pitch=(11.0, 11.0), cd0=0.028, r0=0.15),
    "B: tapered airfoil": dict(chord=(0.150, 0.105), pitch=(17.0, 8.5), cd0=0.016, r0=0.15),
    "C: wide slow airfoil": dict(chord=(0.190, 0.120), pitch=(20.0, 9.5), cd0=0.016, r0=0.15),
}


def rotor(c, rpm, n=60, spread=None):
    """Return thrust (N), shaft torque (N.m) and the largest lift coefficient. spread, a list, receives (r, N per metre of radius)."""
    omega, r0 = rpm * 2 * math.pi / 60, c["r0"]
    dr = (R_TIP - r0) / n
    thrust = torque = 0.0
    cl_peak = 0.0
    for i in range(n):
        r = r0 + (i + 0.5) * dr
        s = (r - r0) / (R_TIP - r0)
        # chord and pitch are straight lines between root and tip, or functions of r in metres
        chord = c["chord"](r) if callable(c["chord"]) else c["chord"][0] + s * (c["chord"][1] - c["chord"][0])
        beta = math.radians(c["pitch"](r) if callable(c["pitch"]) else c["pitch"][0] + s * (c["pitch"][1] - c["pitch"][0]))

        def forces(v):
            phi = math.atan2(v, omega * r)
            cl = max(-CL_MAX, min(CL_MAX, CL_SLOPE * (beta - phi - ALPHA0)))
            cd = c["cd0"] + 0.02 * (cl - 0.5) ** 2 + (0.0 if cl < CL_MAX else 0.05)
            q = 0.5 * RHO * ((omega * r) ** 2 + v ** 2) * chord * BLADES
            tip = 2 / math.pi * math.acos(min(1.0, math.exp(-BLADES / 2 * (R_TIP - r) / (r * max(math.sin(phi), 1e-4)))))
            return q * (cl * math.cos(phi) - cd * math.sin(phi)), q * (cl * math.sin(phi) + cd * math.cos(phi)) * r, tip, cl

        lo, hi = 1e-4, 12.0                      # find v where blade lift equals momentum change
        for _ in range(50):
            v = (lo + hi) / 2
            dt, _, tip, _ = forces(v)
            lo, hi = (v, hi) if dt > 4 * math.pi * r * RHO * v * v * tip else (lo, v)
        dt, dq, _, cl = forces(v)
        if spread is not None: spread.append((r, dt))
        thrust, torque, cl_peak = thrust + dt * dr, torque + dq * dr, max(cl_peak, cl)
    return thrust, torque, cl_peak


def figure_of_merit(thrust, power):
    return thrust ** 1.5 / math.sqrt(2 * RHO * AREA) / power


def rpm_for_power(c, shaft_w):
    lo, hi = 80.0, 600.0
    for _ in range(40):
        rpm = (lo + hi) / 2
        lo, hi = (rpm, hi) if rotor(c, rpm)[1] * rpm * 2 * math.pi / 60 < shaft_w else (lo, rpm)
    return rpm


def published():
    fans = json.loads((ROOT / "requirements/competitors.json").read_text())["fans"]
    return [f for f in fans if f["sweep_mm"] < 1300]


def airflow_factor(rng):
    """One random sample of k, from a random published fan with unknown efficiencies."""
    f = rng.choice(published())
    air, power = rng.uniform(*f["air_cmm"]), rng.uniform(*f["power_w"])
    shaft = power * rng.uniform(0.58, 0.72)      # assumed: supply, driver and motor together
    thrust = (shaft * rng.uniform(0.45, 0.65) * math.sqrt(2 * RHO * AREA)) ** (2 / 3)
    return air / math.sqrt(thrust)


def noise_fit():
    """Least-squares noise = a + b*log10(rpm) through the makers' own noise claims."""
    pts = [(math.log10(f["rpm"]), f["noise_db"]) for f in published() if f["noise_db"]]
    mx, my = statistics.mean(p[0] for p in pts), statistics.mean(p[1] for p in pts)
    b = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)
    resid = statistics.pstdev(y - (my + b * (x - mx)) for x, y in pts)
    return my - b * mx, b, resid


def screen(shaft_w, samples=4000, seed=1):
    a, b, resid = noise_fit()
    out = []
    for name, c in CONCEPTS.items():
        rpm = rpm_for_power(c, shaft_w)
        thrust, torque, cl = rotor(c, rpm)
        rng = random.Random(seed)
        air = sorted(airflow_factor(rng) * math.sqrt(thrust * rng.uniform(*REALISM) ** (2 / 3)) for _ in range(samples))
        out.append(dict(name=name, rpm=rpm, thrust=thrust, torque=torque, cl_peak=cl,
                        fm=figure_of_merit(thrust, shaft_w), air_mid=air[samples // 2],
                        air_lo=air[samples // 10], air_hi=air[samples * 9 // 10],
                        noise=a + b * math.log10(rpm), noise_sd=resid))
    return out


if __name__ == "__main__":
    for row in screen(22.8):
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()})
