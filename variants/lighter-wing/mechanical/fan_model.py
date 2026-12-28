"""Parametric model of the whole fan. Every size is in parameters.json or architecture/parameters.json.
"shape" in parameters.json picks the outside: "wing" (swept hollow blades, smooth hub; see wing.py and wing_parts.py) or "classic", the first design.
Mechanical safety is not verified: nothing here is fit to hang from a ceiling or to spin."""
import json, math, os, sys
from build123d import *

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(f"{HERE}/../architecture/parameters.json"))
M = json.load(open(f"{HERE}/parameters.json"))
SH, RR, BR, ST, RO, AR, BL, PO, CO, DR, CA = (M[k] for k in ("shaft", "retaining_ring", "bearing", "stator", "rotor", "arm", "blade", "pod", "coupler", "downrod", "canopy"))
B, PCB = A["blade"], A["pcb"]
C = {"steel": (.62, .63, .65), "dark": (.13, .13, .14), "alu": (.80, .81, .82), "copper": (.72, .40, .18), "magnet": (.35, .36, .38),
     "body": (.93, .92, .89), "blade": (.95, .94, .91), "accent": (.20, .32, .33), "window": (.10, .02, .04), "light": (.85, .95, .90), "glass": (.05, .055, .065), "glow": (.62, .86, 1.0)}
WING = M["shape"] == "wing"
if WING: import wing, wing_parts


def ring(ro, ri, z0, z1):
    s = Pos(0, 0, (z0 + z1) / 2) * Cylinder(ro, z1 - z0)
    return s - Pos(0, 0, (z0 + z1) / 2) * Cylinder(ri, z1 - z0 + 2) if ri else s


def cyl(x, y, z0, z1, r):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def one(shape):
    s = shape.solids()
    return s[0] if len(s) == 1 else Compound(children=list(s))


PARTS = []


def add(name, shape, material, colour, group, qty_ref=None):
    s = one(shape); s.label = name; s.color = Color(*C[colour])
    PARTS.append(dict(name=name, shape=s, material=material, group=group, colour=colour)); return s


# ------------------------------------------------------------------ stationary core
def core():
    s = ring(SH["od"] / 2, SH["bore"] / 2, SH["bottom"], SH["top"])
    # motor wires enter the bore between stator hub and lower bearing, one hole for each phase
    s -= [Rot(0, 0, 120 * k) * Pos(SH["od"] / 2, 0, -11.25) * Rot(0, 90, 0) * Cylinder(SH["wire_hole"] / 2, SH["od"]) for k in range(3)]
    # Three retaining rings hold everything along the shaft. Weight path: upper housing, upper bearing, spacer, stator hub, spacer, lower bearing, ring 2.
    be = BR["z_inner"] + BR["width"]; pr = PO["top"] - PO["top_t"] - PO["carrier_t"] + .1
    for k, z in enumerate((be, -be - RR["t"], pr)):
        s -= ring(SH["od"] / 2 + 1, RR["groove_r"], z, z + RR["groove_w"]) if z > 0 else ring(SH["od"] / 2 + 1, RR["groove_r"], z + RR["t"] - RR["groove_w"], z + RR["t"])
        add(f"Retaining ring {k + 1}", ring(RR["outer_r"], RR["groove_r"] + .05, z, z + RR["t"]) - Pos(RR["outer_r"], 0, z) * Box(8, 4, 4), "steel", "dark", "stationary")
    s -= Pos(-SH["od"] / 2 + SH["flat"] - 5, 0, SH["bottom"] + 3) * Box(10, 20, 6)      # flat that stops the pod turning
    sp = lambda z: ring(M["spacer_r"], SH["od"] / 2, z, z + BR["z_inner"] - 10)
    add("Bearing spacer upper", sp(10), "steel", "steel", "stationary")
    add("Bearing spacer lower", sp(-BR["z_inner"]) - [Rot(0, 0, 120 * k) * Pos(10, 0, -11.25) * Box(6, SH["wire_hole"] + .6, 4) for k in range(3)], "steel", "steel", "stationary")
    add("Shaft (fixed, hollow)", s, "steel", "steel", "stationary")
    r_o = ST["od"] / 2
    add("Stator hub", ring(ST["hub_r"], SH["od"] / 2, -10, 10), "aluminium", "alu", "stationary")
    h = A["motor"]["stack_mm"]
    lam = ring(ST["yoke_r"], ST["hub_r"], -h / 2, h / 2)
    n = ST["slots"]
    tooth = Pos((ST["yoke_r"] - 1 + ST["shoe_r"] + 0.5) / 2, 0, 0) * Box(ST["shoe_r"] + 1.5 - ST["yoke_r"], ST["tooth_w"], h)
    shoes = ring(r_o, ST["shoe_r"], -h / 2, h / 2)
    lam += [Rot(0, 0, 360 / n * i) * tooth for i in range(n)]
    lam += shoes
    lam -= [Rot(0, 0, 360 / n * (i + .5)) * Pos(r_o - 2, 0, 0) * Box(8, 3, h + 2) for i in range(n)]
    add("Stator core (reference)", lam, "steel", "dark", "stationary")
    r0, r1, t, e = ST["yoke_r"] + 1.6, ST["shoe_r"] - 1.3, ST["coil_t"], ST["coil_end"]
    coil = Box(r1 - r0, ST["tooth_w"] + 2 * t, h + 2 * e) - Box(r1 - r0 + 2, ST["tooth_w"] + .02, h + .02)
    add("Windings (reference)", Compound(children=[Rot(0, 0, 360 / n * i) * Pos((r0 + r1) / 2, 0, 0) * coil for i in range(n)]), "winding", "copper", "stationary")


# ------------------------------------------------------------------ rotating parts
def shell(top):
    H, w, ri = RO["half_height"], RO["wall"], RO["magnet_ri"] + RO["magnet_t"] + RO["iron_t"]
    zi, bo = BR["z_inner"], BR["od"] / 2
    flange = ring(RO["ring_r"], ri, 0, RO["ring_t"])
    if WING:                       # only the parts that carry a blade arm or a cover screw stay: lighter, and air can pass
        wh = M["wing"]["hub"]; flange = (flange & sum((Rot(0, 0, 60 * k) * Pos(80, 0, 1.5) * Box(60, wh["tab_w"] if k % 2 else wh["lug_w"], 10) for k in range(1, 6)), Pos(80, 0, 1.5) * Box(60, wh["lug_w"], 10))) + ring(ri + w, ri, 0, RO["ring_t"])
        for k in range(3): flange -= Rot(0, 0, 60 + 120 * k) * cyl(wh["post_r"], 0, -1, 10, 1.7)
    s = ring(ri + w, ri, 0, H - RO["plate"]) + ring(ri + w, 0, H - 2 * RO["plate"], H - RO["plate"]) + flange
    s += ring(RO["boss_r"], 0, zi, H)
    s -= cyl(0, 0, zi - 1, zi + BR["width"], bo)
    s -= cyl(0, 0, 0, H + 1, RR["outer_r"] + 1.0)      # clears the retaining ring, still covers the bearing's outer race
    for k in range(3):
        for r, y in AR["bolts_inner"]:
            s -= Rot(0, 0, 120 * k) * cyl(r, y, -1, 10, 2.65)
        for a in () if WING else (-38, 38):        # weight-saving and cooling openings between the arms
            s -= Rot(0, 0, 120 * k + 60 + a * .55) * Pos(84, 0, 1.5) * Box(12, 24, 8)
    for i in range(12):            # air openings in the end plate
        s -= Rot(0, 0, 30 * i) * Pos(42, 0, H - 4.5) * Box(20, 5, 12)
    return s if top else mirror(s, Plane.XY)


def rotor():
    ri = RO["magnet_ri"]; t = RO["magnet_t"]
    mag = ring(ri + t, ri, -RO["magnet_h"] / 2, RO["magnet_h"] / 2)
    mag -= [Rot(0, 0, 360 / RO["poles"] * i) * Pos(ri + t / 2, 0, 0) * Box(t + 3, 1.6, RO["magnet_h"] + 2) for i in range(RO["poles"])]
    add("Magnets (reference)", mag, "magnet", "magnet", "rotating")
    add("Rotor ring", ring(ri + t + RO["iron_t"], ri + t, -RO["iron_h"] / 2, RO["iron_h"] / 2), "steel", "steel", "rotating")
    add("Upper housing", shell(True), "aluminium", "body", "rotating")
    add("Lower housing", shell(False), "aluminium", "body", "rotating")
    b = lambda z: ring(BR["od"] / 2, SH["od"] / 2, z, z + BR["width"])
    add("Bearing 6203 upper", b(BR["z_inner"]), "steel", "steel", "bearing")
    add("Bearing 6203 lower", b(-BR["z_inner"] - BR["width"]), "steel", "steel", "bearing")


def lerp(r, a, b):
    s = (r - B["root_radius_mm"]) / (B["sweep_mm"] / 2 - B["root_radius_mm"])
    return a + s * (b - a)


chord = lambda r: lerp(r, B["chord_root_mm"], B["chord_tip_mm"])
pitch = wing.pitch if WING else lambda r: lerp(r, B["pitch_root_deg"], B["pitch_tip_deg"])
Z_ARM = RO["ring_t"] + AR["t"] / 2


def camber(x):
    m, p = BL["camber"], BL["camber_pos"]
    return m / p ** 2 * (2 * p * x - x * x) if x < p else m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x * x)


def section_plane(r, deg):
    """Local x runs from trailing to leading edge; the leading edge (+Y) sits higher, so air is pushed down.
    blades() mirrors the finished parts, so in the fan the leading edge is -Y: anticlockwise seen from below."""
    a = math.radians(deg)
    return Plane(origin=(r, 0, Z_ARM), x_dir=(0, math.cos(a), math.sin(a)), z_dir=(1, 0, 0))


def airfoil(r):
    c, up, lo = chord(r), [], []
    for i in range(17):
        x = (1 - math.cos(math.pi * i / 16)) / 2
        yt = BL["thickness"] / .2 * (.2969 * math.sqrt(x) - .126 * x - .3516 * x * x + .2843 * x ** 3 - .1036 * x ** 4)
        yt = max(yt, 1.0 / c)       # 2 mm minimum edge so the part can be moulded and handled
        y0 = camber(x) - camber(.5)
        up.append(((.5 - x) * c, (y0 + yt) * c)); lo.append(((.5 - x) * c, (y0 - yt) * c))
    pl = section_plane(r, pitch(r))
    pts = [pl.from_local_coords((x, y, 0)) for x, y in up], [pl.from_local_coords((x, y, 0)) for x, y in lo]
    return Face(Wire([Spline(*pts[0]), Line(pts[0][-1], pts[1][-1]), Spline(*pts[1][::-1]), Line(pts[1][0], pts[0][0])]))


def rect(r, deg, w, t, sink=0):
    return section_plane(r, deg) * Pos(0, -sink) * Rectangle(w, t)


def blade_skin():
    """Thinnest blade wall over the metal arm, in mm. The arm is flat and the blade is curved, so it is not constant."""
    if WING: return wing.skin_over_arm()
    worst = 99
    for i in range(14):
        r = B["root_radius_mm"] + (AR["outer_r"] - B["root_radius_mm"]) * i / 13; c = chord(r)
        for j in range(25):
            s = AR["outer_w"] * (j / 24 - .5); x = .5 - s / c
            yt = BL["thickness"] / .2 * (.2969 * math.sqrt(x) - .126 * x - .3516 * x * x + .2843 * x ** 3 - .1036 * x ** 4) * c
            mid = (camber(x) - camber(.5)) * c
            worst = min(worst, mid + yt - (AR["t"] / 2 - AR["sink"]), (-AR["t"] / 2 - AR["sink"]) - (mid - yt))
    return worst


def metal_arm():
    R0, t = B["root_radius_mm"], AR["t"]
    arm = Pos((AR["inner_r"] + 100) / 2, 0, Z_ARM) * Box(100 - AR["inner_r"], AR["inner_w"], t)
    arm += loft([rect(100, 0, AR["inner_w"], t), rect(R0 - 4, pitch(R0), AR["outer_w"], t, AR["sink"])], ruled=True)
    return arm + loft([rect(R0 - 4, pitch(R0), AR["outer_w"], t, AR["sink"]), rect(AR["outer_r"], pitch(AR["outer_r"]), AR["outer_w"], t, AR["sink"])], ruled=True)


def housing_bolts(arm):
    """Four M5 bolts per arm, through the arm and both housings."""
    screws = []
    for r, y in AR["bolts_inner"]:
        arm -= cyl(r, y, 0, 12, 2.65)
        screws.append(cyl(r, y, -RO["ring_t"] - 4, Z_ARM + AR["t"] / 2, 2.5) + cyl(r, y, Z_ARM + AR["t"] / 2, Z_ARM + AR["t"] / 2 + 2.8, 4.6) + (cyl(r, y, -RO["ring_t"] - 4, -RO["ring_t"], 4.4)))
    return arm, screws


def wing_blades():
    arm, screws = housing_bolts(metal_arm())
    arm = mirror(one(arm), Plane.XZ); screws = [mirror(one(s), Plane.XZ) for s in screws]
    blade, top_screws, holes = wing_parts.blade_solid(arm)
    for h in holes: arm -= h
    for k in range(B["count"]):
        q = Rot(0, 0, 360 / B["count"] * k)
        add(f"Blade {k + 1}", q * one(blade), BL["material"], "blade", "rotating")
        add(f"Blade arm {k + 1}", q * one(arm), AR["material"], "accent", "rotating")
        add(f"Blade screws {k + 1}", q * Compound(children=[one(s) for s in screws + top_screws]), "steel", "steel", "rotating")
    cover = wing_parts.hub_cover(cyl); pr = M["wing"]["hub"]["post_r"]
    for n in ("lower", "upper"): add(f"Hub cover {n}", cover[n], "abs", "blade", "rotating")
    for k in range(3): add(f"Hub screw {k + 1}", Rot(0, 0, 60 + 120 * k) * (cyl(pr, 0, -9, 11, 1.5) + cyl(pr, 0, -11.4, -9, 2.75)), "steel", "steel", "rotating")


def blades():
    if WING: return wing_blades()
    R0, R1, t = B["root_radius_mm"], B["sweep_mm"] / 2, AR["t"]
    blade = loft([airfoil(R0 + (R1 - R0) * i / (BL["sections"] - 1)) for i in range(BL["sections"])])
    cl = BL["tip_clip"]; ct = chord(R1)
    blade -= Pos(R1, -ct / 2 * math.cos(math.radians(pitch(R1))), Z_ARM) * Rot(0, 0, 45) * Box(cl * math.sqrt(2), cl * math.sqrt(2), 60)
    rc, c0 = BL["root_clip"], chord(R0)
    for sgn in (-1, 1):            # clipped root corners, same angle as the tip
        blade -= Pos(R0, sgn * c0 / 2 * math.cos(math.radians(pitch(R0))), Z_ARM) * Rot(0, 0, 45) * Box(rc * math.sqrt(2), rc * math.sqrt(2), 120)
    blade = one(blade & Pos(0, 0, Z_ARM) * Cylinder(R1, 300))      # tip follows the 1200 mm circle, so the corners do not pass it
    arm = metal_arm(); blade -= arm
    arm, screws = housing_bolts(arm)
    for r in AR["bolts_blade"]:
        pl = section_plane(r, pitch(r)); axis = pl.y_dir
        lo = Location(Plane(origin=(r, 0, Z_ARM), z_dir=axis))
        hole = lo * Cylinder(2.6, 40)
        blade -= hole; arm -= hole
        half = BL["thickness"] / 2 * chord(r) * .88 + .3
        blade -= lo * Pos(0, 0, half + 3) * Cylinder(4.9, 6) + lo * Pos(0, 0, -half - 3) * Cylinder(4.9, 6)
        screws.append(lo * Cylinder(2.5, 2 * half) + lo * Pos(0, 0, half + .9) * Cylinder(4.6, 1.8) + lo * Pos(0, 0, -half - .9) * Cylinder(4.6, 1.8))
    blade, arm = (mirror(one(s), Plane.XZ) for s in (blade, arm)); screws = [mirror(one(s), Plane.XZ) for s in screws]
    for k in range(B["count"]):
        q = Rot(0, 0, 360 / B["count"] * k)
        add(f"Blade {k + 1}", q * one(blade), BL["material"], "blade", "rotating")
        add(f"Blade arm {k + 1}", q * one(arm), AR["material"], "accent", "rotating")
        add(f"Blade screws {k + 1}", q * Compound(children=[one(s) for s in screws]), "steel", "steel", "rotating")


# ------------------------------------------------------------------ controller pod (stationary, below the rotor)
BOARD_TOP = PO["top"] - PO["top_t"] - PCB["space_ceiling_side_mm"]          # ceiling-side face of the board
BOARD_BOT = BOARD_TOP - PCB["thickness_mm"]
FLOOR_IN = BOARD_BOT - PCB["space_room_side_mm"]
FLOOR_OUT = FLOOR_IN - PO["floor_t"]
HOLES = [(0, 40), (34.64, -20), (-34.64, -20)]                     # board coordinates, y down; same in the fan with the board turned over


def pod():
    ro, w, top, tt = PO["od"] / 2, PO["wall"], PO["top"], PO["top_t"]
    r_post = PO["post_od"] / 2
    s = ring(ro, 0, top - tt, top) + ring(ro, ro - w, PO["parting"], top)
    for x, y in HOLES:
        s += cyl(x, y, BOARD_TOP, top - tt, r_post) + cyl(x, y, top - tt - 8, top - tt, r_post + 1.5)
    cs = [(PO["cover_screw_r"] * math.cos(math.radians(a)), PO["cover_screw_r"] * math.sin(math.radians(a))) for a in PO["cover_screw_angles"]]
    inner = cyl(0, 0, FLOOR_OUT - 5, top + 5, ro - .01)
    for x, y in cs:
        s += cyl(x, y, PO["parting"], top - tt, 3.4) & inner
    s -= cyl(0, 0, top - tt - 1, top + 1, SH["od"] / 2 + .3)
    for x, y in HOLES: s -= cyl(x, y, BOARD_TOP - 1, BOARD_TOP + 12, 1.5)
    for x, y in cs: s -= cyl(x, y, PO["parting"] - 1, PO["parting"] + 8, 1.5)
    for a in (0, 120, 240): s -= Rot(0, 0, a + 30) * cyl(23, 0, top - tt - 1, top + 1, 1.7)
    # cable tie bar beside the wire exit
    s += Pos(0, -34, top - tt - 5.5) * (Box(14, 4, 11) - Pos(0, 0, -.5) * Box(8, 6, 4))
    s -= [Rot(0, 0, 360 / 24 * i) * Pos(41, 0, top - tt / 2) * Box(9, 2, 6) for i in range(24) if min(math.hypot(41 * math.cos(math.radians(15 * i)) - x, 41 * math.sin(math.radians(15 * i)) - y) for x, y in HOLES + cs) > 11]
    add("Pod upper housing", s, "pa_gf", "body", "stationary")

    ct = PO["carrier_t"]; z = top - tt
    car = ring(PO["carrier_r"], SH["od"] / 2, z - ct, z)
    for a in (0, 120, 240): car -= Rot(0, 0, a + 30) * cyl(23, 0, z - ct - 1, z + 1, 1.5)
    car -= cyl(0, 0, z - ct - 1, z - ct + RR["t"] + .2, RR["outer_r"] + 1.3)                          # recess for its retaining ring
    car += (cyl(0, 0, z - ct + RR["t"] + .2, z, SH["od"] / 2) & Pos(-SH["od"] / 2 + SH["flat"] - 5 - .05, 0, z - 2) * Box(10, 20, 6))      # matches the shaft flat
    add("Pod carrier plate", car, "aluminium", "alu", "stationary")
    for k, a in enumerate((0, 120, 240)):
        add(f"Pod screw {k + 1}", Rot(0, 0, a + 30) * (cyl(23, 0, z - ct, top, 1.5) + cyl(23, 0, top, top + 1.8, 2.8)), "steel", "steel", "stationary")

    for k, (x, y) in enumerate(HOLES):
        add(f"Board screw {k + 1}", cyl(x, y, BOARD_BOT, BOARD_TOP + 9, 1.5) + cyl(x, y, BOARD_BOT - 2, BOARD_BOT, 2.8), "steel", "steel", "stationary")
    if WING:
        body, caps, cs_, guide = wing_parts.lens(cyl, cs, sys.modules[__name__])
        add("Pod lens", body, "pc", "glass", "stationary"); add("Light guide", guide, "pc", "light", "stationary"); add("Light ring", wing_parts.light_ring(), "pc", "glow", "stationary")
        for k in range(3): add(f"Cover screw {k + 1}", cs_[k], "steel", "steel", "stationary"); add(f"Screw cap {k + 1}", caps[k], "pc", "glass", "stationary")
        return
    c = ring(ro, ro - w, FLOOR_OUT, PO["parting"]) + ring(ro, 0, FLOOR_OUT, FLOOR_IN)
    c = chamfer(c.edges().filter_by(GeomType.CIRCLE).group_by(Axis.Z)[0], 2.0)
    for x, y in cs: c += cyl(x, y, FLOOR_OUT, PO["parting"], 3.4) & inner
    c -= [cyl(x, y, FLOOR_OUT - 1, PO["parting"] + 1, 1.7) + cyl(x, y, FLOOR_OUT - 1, FLOOR_OUT + 6, 2.9) for x, y in cs]
    ix, iy = PO["ir_xy"]; lx, ly = PO["led_xy"]; bx, by = PO["button_xy"]; r = PO["ir_window_d"] / 2
    c -= cyl(ix, iy, FLOOR_OUT - 1, FLOOR_IN + 1, r - 1) + cyl(ix, iy, FLOOR_OUT - 1, FLOOR_OUT + 1.2, r)
    c -= cyl(lx, ly, FLOOR_OUT - 1, FLOOR_IN + 1, 1.5) + cyl(bx, by, FLOOR_OUT - 1, FLOOR_IN + 1, 1.3)
    n = PO["vents"]
    for i in range(n):
        a = 360 / n * (i + .5)
        if min(abs((a - q + 180) % 360 - 180) for q in PO["cover_screw_angles"]) > 9:
            c -= Rot(0, 0, a) * Pos(ro - w / 2, 0, PO["parting"] - 6 - PO["vent_h"] / 2) * Box(w + 3, PO["vent_w"], PO["vent_h"])
    add("Pod cover", c, "pc", "accent", "stationary")
    add("Infrared window", cyl(ix, iy, FLOOR_OUT, FLOOR_OUT + 1.2, r - .1) + cyl(ix, iy, FLOOR_OUT + 1.2, FLOOR_IN, r - 1.1), "pc", "window", "stationary")
    add("Light guide", cyl(lx, ly, FLOOR_OUT, FLOOR_IN + 6, 1.4), "pc", "light", "stationary")
    for k, (x, y) in enumerate(cs):
        add(f"Cover screw {k + 1}", cyl(x, y, FLOOR_OUT + 6, PO["parting"] + 7, 1.5) + cyl(x, y, FLOOR_OUT + 3.6, FLOOR_OUT + 6, 2.75), "steel", "steel", "stationary")


# ------------------------------------------------------------------ suspension (reference shapes only)
def suspension():
    s = ring(CO["od"] / 2, 0, CO["z0"], CO["z1"])
    s -= cyl(0, 0, CO["z0"] - 1, CO["stop"], SH["od"] / 2) + cyl(0, 0, CO["stop"], CO["z1"] + 1, DR["od"] / 2)
    for z in (62, 78, 102): s -= Pos(0, 0, z) * Rot(90, 0, 0) * Cylinder(3.1, 60)
    add("Coupler", s, "steel", "alu", "stationary")
    z0 = CO["stop"] + .5; z1 = z0 + DR["length"]
    d = ring(DR["od"] / 2, DR["od"] / 2 - DR["wall"], z0, z1)
    d -= Pos(0, 0, 102) * Rot(90, 0, 0) * Cylinder(3.1, 60) + Pos(0, 0, z1 - 14) * Rot(90, 0, 0) * Cylinder(5.1, 60)
    add("Downrod", d, "steel", "body", "stationary")
    ceiling = z1 + 14
    if WING:
        add("Canopy", wing_parts.canopy(ceiling - CA["gap_to_ceiling"], DR["od"] / 2 + .6), "abs", "body", "stationary")
        add("Sleeve", wing_parts.sleeve(), "abs", "body", "stationary")
    c0 = ceiling - CA["gap_to_ceiling"] - CA["height"]
    r = CA["od"] / 2
    c = cyl(0, 0, c0, c0 + CA["height"], r)
    c = chamfer(c.edges().group_by(Axis.Z)[0], CA["chamfer"])
    core_ = cyl(0, 0, c0 + CA["wall"], c0 + CA["height"] + 1, r - CA["wall"])
    c -= chamfer(core_.edges().group_by(Axis.Z)[0], CA["chamfer"])
    c -= cyl(0, 0, c0 - 1, c0 + 5, DR["od"] / 2 + .6)
    if not WING: add("Canopy", c, "abs", "body", "stationary")
    h = Pos(0, 0, ceiling - 2) * Box(70, 40, 4)
    for y in (-1, 1): h += Pos(0, y * (DR["od"] / 2 + 3), ceiling - 17) * Box(30, 4, 30)
    h -= Pos(0, 0, z1 - 14) * Rot(90, 0, 0) * Cylinder(5.1, 60)
    add("Ceiling bracket (reference)", h, "steel", "steel", "stationary")
    add("Suspension bolt (reference)", Pos(0, 0, z1 - 14) * Rot(90, 0, 0) * Cylinder(5, 44), "steel", "steel", "stationary")
    for k, (z, l) in enumerate(((102, 40),)):
        add("Downrod bolt (reference)", Pos(0, 0, z) * Rot(90, 0, 0) * Cylinder(3, l), "steel", "steel", "stationary")
    return ceiling


def build(board=True):
    PARTS.clear()
    core(); rotor(); blades(); pod(); ceiling = suspension()
    # drill the shaft for the coupler bolts and add them
    sh = next(p for p in PARTS if p["name"].startswith("Shaft ("))
    bolts = [Pos(0, 0, z) * Rot(90, 0, 0) * Cylinder(3, 40) for z in (62, 78)]
    s = sh["shape"] - [Pos(0, 0, z) * Rot(90, 0, 0) * Cylinder(3.1, 60) for z in (62, 78)]
    s = one(s); s.label = sh["name"]; s.color = Color(*C["steel"]); sh["shape"] = s
    for k, b in enumerate(bolts): add(f"Shaft bolt {k + 1}", b, "steel", "steel", "stationary")
    if board:
        f = f"{HERE}/pcb-model/fan-controller.step"
        pcb = import_step(f)
        pcb = Pos(0, 0, BOARD_TOP) * Rot(180, 0, 0) * pcb      # component side faces the room
        pcb.label = "Controller board"
        PARTS.append(dict(name="Controller board", shape=pcb, material="pcb", group="stationary", colour=None))
    return PARTS, ceiling


if __name__ == "__main__":
    import time
    t = time.time(); parts, ceil = build(board=os.path.exists(f"{HERE}/pcb-model/fan-controller.step"))
    for p in parts:
        s = p["shape"]; print(f"{p['name']:32s} {s.volume / 1000:8.1f} cm3  solids {len(s.solids()):3d}  valid {s.is_valid}")
    print("ceiling at", ceil, "time", round(time.time() - t, 1))
