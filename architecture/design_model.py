#!/usr/bin/env python3
"""Operating points, provisional motor, driver heat and power budget.

Writes architecture/parameters.json (used by the electronics and CAD scripts) and
reports/gate-2/design-basis.md. Evidence: analytical. The motor is PROVISIONAL: no real motor
has been measured, so every motor value below is a design assumption.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mechanical/blades"))
sys.path.insert(0, str(ROOT / "requirements"))
import airflow_model  # noqa: E402
import screening  # noqa: E402

VBUS, VBUS_MIN, VBUS_MAX = 24.0, 21.6, 26.4
ELECTRONICS_W = 0.7                # Wi-Fi MCU average, IR receiver, sensors, regulator loss (assumed)
# Share of top speed. Steps of about 1.2 times, placed so the blades' bending frequency stays clear of whole multiples of the
# turning speed (mechanical/verify_fan.py checks this).
SPEEDS = {"1": 0.36, "2": 0.445, "3": 0.528, "4": 0.634, "5": 0.785, "6": 0.9585, "boost": 1.0}

MOTOR = dict(type="outer-rotor PMSM, 12 slots, 14 poles", pole_pairs=7, phase_resistance_ohm=0.80,
             phase_inductance_mh=2.0, bemf_phase_peak_v=9.8, no_load_loss_w=1.3, airgap_diameter_mm=110,
             stack_mm=20, status="provisional, not measured")
DRIVER = dict(part="MCF8315D", rds_hot_factor=1.47, rtheta_ja=30.5, slew_v_per_us=125, pwm_khz=25,
              quiescent_ma=12, iout_peak_a=3.5)

RDS = 0.265                        # high side plus low side, ohm, datasheet typical at 25 C


def driver_loss(i_peak, rds_hs_ls, vbus=VBUS):
    i_rms = i_peak / math.sqrt(2)
    conduction = 3 * i_rms ** 2 * rds_hs_ls / 2 * DRIVER["rds_hot_factor"]
    edge_us = vbus / DRIVER["slew_v_per_us"]
    # average |i| = 2/pi*I_peak; each edge averages half voltage times current; two edges, three phases
    switching = 3 * (2 / math.pi * i_peak) * vbus / 2 * edge_us * 1e-6 * 2 * DRIVER["pwm_khz"] * 1e3
    return conduction + switching + vbus * DRIVER["quiescent_ma"] / 1000


def motor_point(shaft_w, rpm, rpm_max):
    """Phase current for maximum torque per amp (Id = 0), voltage needed and electrical input."""
    x = rpm / rpm_max
    e = MOTOR["bemf_phase_peak_v"] * x
    iq = (shaft_w + MOTOR["no_load_loss_w"] * x ** 1.5) / (1.5 * e)
    we = rpm * 2 * math.pi / 60 * MOTOR["pole_pairs"]
    r_bridge = RDS / 2 * DRIVER["rds_hot_factor"]
    v = math.hypot(e + iq * (MOTOR["phase_resistance_ohm"] + r_bridge), we * MOTOR["phase_inductance_mh"] / 1000 * iq)
    copper = 1.5 * iq ** 2 * MOTOR["phase_resistance_ohm"]
    return iq, v, copper, shaft_w + MOTOR["no_load_loss_w"] * x ** 1.5 + copper


def solve(rds):
    """Find the shaft power that uses exactly the DC budget at boost, then every other speed."""
    dc_budget = math.floor(airflow_model.dc_from_ac(35) + 0.5)
    blade = screening.CONCEPTS["C: wide slow airfoil"]
    lo, hi = 10.0, 28.0
    for _ in range(40):
        shaft = (lo + hi) / 2
        iq, _, _, elec = motor_point(shaft, 1, 1)
        lo, hi = (shaft, hi) if elec + driver_loss(iq, rds) + ELECTRONICS_W < dc_budget else (lo, shaft)
    rpm_max = screening.rpm_for_power(blade, shaft)
    rows = []
    for name, x in SPEEDS.items():
        p = shaft * x ** 3
        iq, v, cu, elec = motor_point(p, rpm_max * x, rpm_max)
        drv = driver_loss(iq, rds)
        rows.append(dict(speed=name, rpm=rpm_max * x, shaft_w=p, torque_nm=p / (rpm_max * x * 2 * math.pi / 60),
                         phase_a_peak=iq, phase_v_peak=v, copper_w=cu, driver_w=drv, dc_w=elec + drv + ELECTRONICS_W))
    return dict(shaft=shaft, rpm_max=rpm_max, dc_budget=dc_budget, rows=rows, screen=screening.screen(shaft))


def winding(m):
    """Can a motor of this size really have the assumed resistance, inductance and back-EMF? Turns, wire and fill follow from them."""
    st = json.loads((ROOT / "mechanical/parameters.json").read_text())
    s, r = st["stator"], st["rotor"]
    stack, poles, slots, b1, kw = m["stack_mm"] / 1000, 2 * m["pole_pairs"], s["slots"], 0.8, 0.933   # b1: assumed peak air-gap field, tesla
    d = m["airgap_diameter_mm"] / 1000
    flux = 2 / math.pi * b1 * math.pi * d / poles * stack
    turns = m["flux_linkage_wb"] / (kw * flux); coils = slots / 3; per = turns / coils
    turn = 2 * (stack + s["tooth_w"] / 1000) + math.pi * s["coil_t"] / 1000
    area = 1.72e-8 * turns * turn / m["phase_resistance_ohm"]
    slot = s["coil_t"] * (s["shoe_r"] - 1.3 - s["yoke_r"] - 1.6) * 1e-6
    gap = (r["magnet_ri"] - s["od"] / 2 + r["magnet_t"] / 1.05) / 1000
    shoe = (math.pi * s["od"] / slots - 3) / 1000 * stack
    ind = coils * 4e-7 * math.pi * per ** 2 * shoe / gap * 1.3            # 30% slot leakage, assumed
    return dict(turns_per_phase=turns, turns_per_coil=per, wire_mm=math.sqrt(4 * area / math.pi) * 1000, copper_g=3 * turns * turn * area * 8.9e6,
                fill=per * area / slot, tooth_t=2 / math.pi * b1 * (math.pi * d / slots) / (s["tooth_w"] / 1000), l_ratio=ind * 1000 / m["phase_inductance_mh"])


def build(rds=None):
    rds = rds or RDS
    s = solve(rds)
    top = s["rows"][-1]
    choice = next(r for r in s["screen"] if r["name"].startswith("C"))
    v_limit = VBUS_MIN / math.sqrt(3)
    tj = 60 + top["driver_w"] * DRIVER["rtheta_ja"]
    volume = math.pi / 4 * (MOTOR["airgap_diameter_mm"] / 1000) ** 2 * MOTOR["stack_mm"] / 1000
    shear = top["torque_nm"] / (2 * volume)
    c = screening.CONCEPTS["C: wide slow airfoil"]
    params = dict(
        evidence="analytical", supply=dict(nominal_v=VBUS, min_v=VBUS_MIN, max_v=VBUS_MAX),
        motor=dict(MOTOR, flux_linkage_wb=MOTOR["bemf_phase_peak_v"] / (s["rpm_max"] * 2 * math.pi / 60 * MOTOR["pole_pairs"])),
        driver=dict(DRIVER, rds_hs_ls_ohm=rds),
        speeds=[{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in s["rows"]],
        blade=dict(count=3, sweep_mm=1200, root_radius_mm=c["r0"] * 1000, chord_root_mm=c["chord"][0] * 1000,
                   chord_tip_mm=c["chord"][1] * 1000, pitch_root_deg=c["pitch"][0], pitch_tip_deg=c["pitch"][1]),
        prediction=dict(air_cmm=round(choice["air_mid"]), air_low=round(choice["air_lo"]), air_high=round(choice["air_hi"]), noise_db=round(choice["noise"]), driver_junction_c=round(tj, 1)),
        pcb=dict(shape="round", diameter_mm=92, thickness_mm=1.6, space_room_side_mm=14.5, space_ceiling_side_mm=26, layers=4))
    w = winding(params["motor"])
    params["motor"]["winding"] = {k: round(v, 3) for k, v in w.items()}
    checks = {
        "phase voltage fits at the lowest supply voltage": (top["phase_v_peak"], v_limit, top["phase_v_peak"] < v_limit),
        "phase current is within the driver's 3.5 A rating": (top["phase_a_peak"], 3.5, top["phase_a_peak"] < 3.5),
        "driver junction at 60 °C ambient is below 115 °C": (tj, 115, tj < 115),
        "air-gap shear stress is modest (below 10 kPa)": (shear / 1000, 10, shear < 10e3),
        "winding fits the slot (copper fill)": (w["fill"], 0.5, w["fill"] < 0.5),
        "tooth flux density, tesla": (w["tooth_t"], 1.7, w["tooth_t"] < 1.7),
        "inductance from this geometry agrees with the assumed value (ratio)": (w["l_ratio"], 1.5, 0.67 < w["l_ratio"] < 1.5),
        "DC input stays within budget": (top["dc_w"], s["dc_budget"], top["dc_w"] <= s["dc_budget"] + 0.01),
    }
    return params, checks, s, choice


def render(params, checks, s, choice):
    m = params["motor"]
    o = ["# Design basis: blades, motor, driver", "",
         "Generated by `architecture/design_model.py`. **Evidence: analytical. The motor is provisional and has not been measured.**", "",
         "## Blade concepts", "",
         f"Each concept gets the same shaft power, {s['shaft']:.1f} W.", "",
         "| Concept | RPM | Torque (N·m) | Airflow, middle (10-90% range), CMM | Noise estimate (dB) |", "|---|---|---|---|---|"]
    for r in s["screen"]:
        o.append(f"| {r['name']} | {r['rpm']:.0f} | {r['torque']:.2f} | {r['air_mid']:.0f} ({r['air_lo']:.0f}-{r['air_hi']:.0f}) | {r['noise']:.0f} |")
    b = params["blade"]
    o += ["", f"**Chosen: C.** It turns slowest, so it should be quietest, with airflow level with B. Chord {b['chord_root_mm']:.0f} to {b['chord_tip_mm']:.0f} mm, "
          f"pitch {b['pitch_root_deg']:.0f}° to {b['pitch_tip_deg']:.1f}°.", "",
          "The airflow figures compare concepts. They rest on assumed efficiencies and are not a performance claim. "
          "The noise figure is a line fitted through makers' claims against RPM only.", "",
          "## Operating points", "", "| Speed | RPM | Torque (N·m) | Shaft (W) | Phase current, peak (A) | Driver loss (W) | DC input (W) |", "|---|---|---|---|---|---|---|"]
    for r in s["rows"]:
        o.append(f"| {r['speed']} | {r['rpm']:.0f} | {r['torque_nm']:.2f} | {r['shaft_w']:.1f} | {r['phase_a_peak']:.2f} | {r['driver_w']:.2f} | {r['dc_w']:.1f} |")
    top = s["rows"][-1]
    o += ["", "## Provisional motor", "", "| Parameter | Value |", "|---|---|", f"| Type | {m['type']} |",
          f"| Phase resistance | {m['phase_resistance_ohm']} Ω |", f"| Phase inductance | {m['phase_inductance_mh']} mH |",
          f"| Back-EMF, phase peak at {s['rpm_max']:.0f} RPM | {m['bemf_phase_peak_v']} V |", f"| Flux linkage | {m['flux_linkage_wb'] * 1000:.1f} mWb |",
          f"| Air gap diameter x stack | {m['airgap_diameter_mm']} x {m['stack_mm']} mm |",
          f"| Efficiency at boost | {top['shaft_w'] / (top['dc_w'] - top['driver_w'] - ELECTRONICS_W) * 100:.0f}% |",
          f"| Winding that would give these values | {m['winding']['turns_per_coil']:.0f} turns per coil of {m['winding']['wire_mm']:.2f} mm wire, {m['winding']['copper_g']:.0f} g copper |", "",
          "Measure before trusting any of this: phase resistance and inductance, back-EMF, pole count, no-load loss, cogging, inertia, winding temperature rise.", "",
          "## Power budget at boost", "", "| Item | W |", "|---|---|", f"| Mains supply loss (future version) | {35 - s['dc_budget']:.1f} |",
          f"| Control electronics | {ELECTRONICS_W:.1f} |", f"| Motor driver | {top['driver_w']:.1f} |", f"| Motor copper | {top['copper_w']:.1f} |",
          f"| Motor iron, bearings and windage | {MOTOR['no_load_loss_w']:.1f} |", f"| Shaft power to the blades | {top['shaft_w']:.1f} |", "| **Total at the wall** | **35.0** |", "",
          "## Checks", "", "| Check | Value | Limit | Result |", "|---|---|---|---|"]
    o += [f"| {k} | {v:.2f} | {lim:.2f} | {'pass' if ok else 'FAIL'} |" for k, (v, lim, ok) in checks.items()]
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    params, checks, s, choice = build()
    (ROOT / "architecture/parameters.json").write_text(json.dumps(params, indent=1, ensure_ascii=False) + "\n")
    (ROOT / "reports/gate-2").mkdir(parents=True, exist_ok=True)
    text = render(params, checks, s, choice)
    (ROOT / "reports/gate-2/design-basis.md").write_text(text)
    print(text)
    sys.exit(0 if all(c[2] for c in checks.values()) else 1)
