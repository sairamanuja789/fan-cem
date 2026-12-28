"""ngspice checks of the supply input and the motor bridge. Results: reports/gate-3/simulation.{json,md}."""
import json, os, re, subprocess, tempfile, math
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = f"{HERE}/../.."
P = json.load(open(f"{ROOT}/architecture/parameters.json"))
boost = P["speeds"][-1]

PFET = ".model PF VDMOS(pchan Vto=-2 Kp=20 Rd=0.03 Rs=0.012 Cgs=1.3n Cgdmax=0.15n Cgdmin=0.05n Is=1e-12 Rb=0.02)\n"
ZEN = ".model Z12 D(Is=1e-12 Bv=12 Ibv=5m Rs=5 Cjo=100p)\n"
# SMBJ26A: 30.4 V typical breakdown, slope fitted to 42.1 V at 14.3 A
TVS = ".model TV D(Is=1e-9 Bv=30.4 Ibv=1m Rs=0.78 Cjo=600p)\n"
# The P-FET conducts from input (drain) to load (source); both halves in parallel
FRONT = """Lin in a 1u
Rin a b 0.05
Rfuse b vinf 0.034
M1 vinf g vm PF
M2 vinf g vm PF
R1 g 0 100k
D2 g vm Z12
D1 0 vm TV
C1 vm c1 176u IC=0
Re1 c1 0 0.18
C2 vm c2 176u IC=0
Re2 c2 0 0.18
C3 vm 0 15u IC=0
"""


def run(name, deck, measures):
    with tempfile.TemporaryDirectory() as d:
        open(f"{d}/x.cir", "w").write(f"* {name}\n{PFET}{ZEN}{TVS}{deck}\n.end\n")
        r = subprocess.run(["ngspice", "-b", "x.cir"], cwd=d, capture_output=True, text=True, timeout=120)
    out = {}
    for m in measures:
        g = re.search(rf"^{m}\s*=\s*([-+\d.eE]+)", r.stdout, re.M | re.I)
        if not g:
            raise SystemExit(f"{name}: no value for {m}\n{r.stdout[-1500:]}{r.stderr[-800:]}")
        out[m] = float(g.group(1))
    return out


def reverse():
    return run("reverse supply", "Vs in 0 PWL(0 0 1m -26.4)\n" + FRONT + "Rl vm 0 100\n.tran 10u 20m uic\n.meas tran vmin MIN v(vm)\n.meas tran irev MIN i(Lin) from=5m to=20m", ["vmin", "irev"])

def normal():
    return run("normal supply", "Vs in 0 PWL(0 0 1m 24)\n" + FRONT + "Il vm 0 PWL(0 0 40m 0 41m 1.21)\n.tran 10u 80m uic\n.meas tran vload FIND v(vm) AT=75m\n.meas tran vgs MAX v(vgsx)\nBvg vgsx 0 V=v(vm)-v(g)\n.meas tran vin2 FIND v(vinf) AT=75m", ["vload", "vgs", "vin2"])

def inrush():
    return run("inrush, worst case plug-in", "Vs in 0 PWL(0 0 1u 26.4)\n" + FRONT + "Rl vm 0 1k\n.tran 0.5u 5m uic\nB1 0 q I=i(Lin)*i(Lin)\nCq q 0 1\nRq q 0 1e9\n.meas tran ipk MAX i(Lin)\n.meas tran i2t MAX v(q)\n.meas tran vpk MAX v(vm)", ["ipk", "i2t", "vpk"])

def surge(ohm, farad):
    """500 V 1.2/50 us pulse coupled through a resistor and capacitor onto the live 26.4 V input."""
    front = FRONT.replace("IC=0", "IC=26.2").replace("Lin in a 1u", "Vm in inm 0\nLin inm a 1u")
    return run(f"surge {ohm} ohm", "Vs s 0 26.4\nLs s in 20u\nDs in s DBK\n.model DBK D(Bv=1000 Rs=1000)\n"
               f"Vp p 0 EXP(0 540 2m 0.4u 2.0015m 68u)\nRg p pc {ohm}\nCg pc in {farad} IC=-26.4\n" + front +
               "Rl vm 0 22\n.tran 0.2u 4m uic\n.meas tran vpk MAX v(vm) from=1.9m\n.meas tran vdc FIND v(vm) AT=1.95m\n.meas tran ipk MAX i(Vm) from=1.9m", ["vpk", "vdc", "ipk"])

def regen():
    # A braking rotor feeds 1.5 A back while the supply blocks it: only the TVS holds the voltage
    return run("regeneration into a blocked supply", FRONT.replace("Lin in a 1u\nRin a b 0.05\nRfuse b vinf 0.034\n", "Rx vinf 0 1e6\n").replace("IC=0", "IC=26.4") + "Ir 0 vm 1.5\n.ic v(vm)=26.4\n.tran 10u 60m uic\n.meas tran vpk MAX v(vm)", ["vpk"])

def bridge():
    m, f, pp = P["motor"], 25e3, P["motor"]["pole_pairs"]
    fe = boost["rpm"] / 60 * pp; e = m["bemf_phase_peak_v"]; r = m["phase_resistance_ohm"]; l = m["phase_inductance_mh"] * 1e-3
    iq = boost["phase_a_peak"]
    ron = P["driver"]["rds_hs_ls_ohm"] / 2 * P["driver"]["rds_hot_factor"]
    vbus = 24 - 0.12 * boost["dc_w"] / 24                 # after cable, fuse and switch
    # a real current controller raises its voltage until the wanted current flows, so include the bridge resistance
    vq = e + iq * (r + ron); vd = -2 * math.pi * fe * l * iq
    vm, phi = math.hypot(vq, vd), math.atan2(vq, vd) - math.pi / 2     # phase of voltage ahead of back-EMF
    w = 2 * math.pi * fe
    deck = [f".model SWI SW(Ron={ron:.4f} Roff=1e6 Vt=0 Vh=0.02)", ".model DB D(Is=1e-10 Rs=0.05)", "Vs in 0 24", "Lin in a 1u", "Rin a vm 0.12",
            "C1 vm c1 176u IC=24", "Re1 c1 0 0.18", "C2 vm c2 176u IC=24", "Re2 c2 0 0.18", "C3 vm 0 15u IC=24",
            f"Vtri tri 0 PULSE(-1 1 0 {0.5 / f} {0.5 / f} 1n {1 / f})"]
    ph = [0, -2 * math.pi / 3, 2 * math.pi / 3]
    for k, a in zip("abc", ph):
        deck += [f"Bm{k} m{k} 0 V={2 * vm / vbus:.5f}*(sin({w:.4f}*time+{phi + a:.5f})+0.1667*sin(3*({w:.4f}*time+{phi:.5f})))",
                 f"Sh{k} vm p{k} m{k} tri SWI", f"Sl{k} p{k} 0 tri m{k} SWI", f"Dh{k} p{k} vm DB", f"Dl{k} 0 p{k} DB",
                 f"L{k} p{k} q{k} {l} IC={iq * math.sin(a):.4f}", f"R{k} q{k} e{k} {r}", f"Be{k} e{k} n V={e}*sin({w:.4f}*time+{a:.5f})"]
    T = 1 / fe
    deck += ["Rn n 0 1e6", f".tran 0.4u {2 * T:.6f} {T:.6f} 0.4u uic", f".meas tran irms RMS i(La) from={T} to={2 * T}", f".meas tran ipk MAX i(La) from={T} to={2 * T}",
             f".meas tran idc AVG i(Lin) from={T} to={2 * T}", f".meas tran icap RMS i(Re1) from={T} to={2 * T}",
             f".meas tran vmax MAX v(vm) from={T} to={2 * T}", f".meas tran vmin MIN v(vm) from={T} to={2 * T}"]
    d = "\n".join(deck).replace("Re1 c1 0 0.18", "Vc c1 c1x 0\nRe1 c1x 0 0.18").replace("i(Re1)", "i(Vc)")
    return run("three-phase bridge at boost", d, ["irms", "ipk", "idc", "icap", "vmax", "vmin"])


jobs = dict(reverse=reverse, normal=normal, inrush=inrush, surge=lambda: surge(42, '0.5u'), surge2=lambda: surge(2, '18u'), regen=regen, bridge=bridge)
with ThreadPoolExecutor(7) as ex:
    res = {k: f.result() for k, f in {k: ex.submit(v) for k, v in jobs.items()}.items()}
b = res["bridge"]
expect_i = boost["phase_a_peak"]
dc_expected = (boost["dc_w"] - 0.7) / 24
rows = [
    ("Reversed 26.4 V supply: lowest voltage on the 24 V rail (V)", res["reverse"]["vmin"], ">", -0.5),
    ("Normal load 1.21 A: loss in fuse and switch (V)", 24 - res["normal"]["vload"], "<", 0.3),
    ("Switch gate-source voltage, limit 20 V (V)", res["normal"]["vgs"], "<", 16),
    ("Plug-in inrush energy, fuse melts at 20.2 A2s", res["inrush"]["i2t"], "<", 0.4 * 20.16),
    ("Plug-in overshoot on the 24 V rail (V)", res["inrush"]["vpk"], "<", 40),
    ("Surge 500 V / 42 ohm: peak on the 24 V rail (V)", res["surge"]["vpk"], "<", 40),
    ("Motor feeds 1.5 A back into a blocked supply: peak (V)", res["regen"]["vpk"], "<", 40),
    ("Phase current against the design value (ratio)", b["irms"] * math.sqrt(2) / expect_i, "~", 1),
    ("DC input current against the design value (ratio)", b["idc"] / dc_expected, "~", 1),
    ("Ripple current in each bulk capacitor, rating 0.67 A (A rms)", b["icap"], "<", 0.8 * 0.67),
    ("Supply ripple at the driver (V peak to peak)", b["vmax"] - b["vmin"], "<", 1.0),
]
ok = lambda v, op, lim: v > lim if op == ">" else v < lim if op == "<" else abs(v - lim) < 0.1
out = [dict(check=c, value=round(v, 3), op=op, limit=lim, ok=bool(ok(v, op, lim))) for c, v, op, lim in rows]
dst = f"{ROOT}/reports/gate-3"; os.makedirs(dst, exist_ok=True)
json.dump(dict(raw=res, checks=out), open(f"{dst}/simulation.json", "w"), indent=1)
md = ["# Circuit simulation", "", "ngspice results with simplified part models. They are predictions, not measurements.", "",
      "| Check | Result | Limit | |", "|---|---|---|---|"]
sym = {"<": "below", ">": "above", "~": "within 10% of"}
md += [f"| {o['check']} | {o['value']:g} | {sym[o['op']]} {o['limit']:.4g} | {'pass' if o['ok'] else '**FAIL**'} |" for o in out]
md += ["", "## Known limit", "",
       f"A 500 V surge through only 2 ohm, the kind a long outdoor supply cable can pick up, would push the 24 V rail to {res['surge2']['vpk']:.0f} V. "
       "That is above the driver's 40 V rating. The prototype is meant for a short indoor cable from an isolated supply, so this is not a requirement, "
       "but the board must not be used on a long or outdoor cable without a bigger surge clamp."]
md += ["", "## What was not simulated", "",
       "- **The MCF8315D itself.** Its control algorithm, protection and current sensing have no ngspice model here. The bridge is ideal switches with the datasheet resistance, driven by ideal sine-wave commutation.",
       "- **Start-up, stall and spinning restart.** These depend on the driver's algorithm and on a real motor.",
       "- **The 3.3 V converter.** Parts follow the datasheet's table 9-1; loop stability was not simulated.",
       "- **Radio noise and heating.** Neither can be judged from this model.",
       "- Bulk capacitors are modelled at 80% of rated value, and the ceramic at 50% for DC bias (three in parallel)."]
open(f"{dst}/simulation.md", "w").write("\n".join(md) + "\n")
print(f"info: 2 ohm surge would reach {res['surge2']['vpk']:.1f} V (known limit)")
for o in out: print("pass" if o["ok"] else "FAIL", f"{o['value']:>9g}", o["op"], f"{o['limit']:.4g}", o["check"])
raise SystemExit(not all(o["ok"] for o in out))
