"""Writes the fan controller schematic. This script plus parts.json is the single source for the circuit."""
import json, os, sys
from kisch import Wired, uid
HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = json.load(open(f"{HERE}/../components/parts.json"))
OUT = f"{HERE}/../pcb"          # schematic and board share one KiCad project folder
PROJECT, ROOT = "fan-controller", uid("root")
R, C, CP, L, ZEN = "Device:R", "Device:C", "Device:C_Polarized", "Device:L", "Device:D_Zener"
u = 2.54


def sheet(name, title):
    return Wired(PROJECT, ROOT, name, title, "A4")


def two(S, lib, ref, code, x, y, n1, n2, rot=0, bare=(), text_at=None):
    S.part(lib, ref, PARTS[code], code, x, y, {"1": n1, "2": n2}, rot, bare=bare, text_at=text_at)


# ---------------------------------------------------------------- power
P = sheet("power", "24 V input, protection and 3.3 V supply")
P.box(14, 14, 283, 92, "24 V input: fuse, reverse-polarity switch, surge clamp, bulk capacitors")
y = 17 * u
P.part("Connector_Generic:Conn_01x02", "J1", PARTS["J_PWR"], "J_PWR", 8 * u, y, {"1": "VIN", "2": "GND"}, 180, bare=("1",),
       text_at=(6.5 * u, y - 7, 6.5 * u, y - 4.6, None))
two(P, "Device:Fuse", "F1", "F_3A", 19 * u, y, "VIN", "VIN_F", 90, bare=("1", "2"), text_at=(19 * u, y - 4.6, 19 * u, y - 2.4, None))
P.rail((10 * u, y), (15 * u, y), (17.5 * u, y))
q = {"1": "VM", "3": "VM", "2": "RPP_G", "4": "RPP_G", "5": "VIN_F", "6": "VIN_F", "7": "VIN_F", "8": "VIN_F"}
QT = lambda x, y: (x, y - 9.4, x, y - 7.2, None)
P.part("Transistor_FET:DMP6050SSD", "Q1", PARTS["Q_PDUAL"], "Q_PDUAL", 30 * u, y + u, q, 90, 1, QT(30 * u, y + u), bare=("7", "8", "1"))
P.rail((20.5 * u, y), (23 * u, y), (28 * u, y))
P.part("Transistor_FET:DMP6050SSD", "Q1", PARTS["Q_PDUAL"], "Q_PDUAL", 30 * u, y + 11 * u, q, 90, 2, QT(30 * u, y + 11 * u))
two(P, ZEN, "D2", "D_ZEN", 40 * u, y + 1.5 * u, "VM", "RPP_G", 270, bare=("1",), text_at=(41.4 * u, y + 2.6, 41.4 * u, y + 5, "left"))
two(P, R, "R1", "R_100K", 14 * u, y + 11 * u, "RPP_G", "GND")
two(P, ZEN, "D1", "D_TVS", 48 * u, y + 1.5 * u, "VM", "GND", 270, bare=("1",), text_at=(49.4 * u, y + 2.6, 49.4 * u, y + 5, "left"))
two(P, CP, "C1", "C_BULK", 58 * u, y + 1.5 * u, "VM", "GND", bare=("1",))
two(P, CP, "C2", "C_BULK", 66 * u, y + 1.5 * u, "VM", "GND", bare=("1",))
two(P, C, "C3", "C_10U", 74 * u, y + 1.5 * u, "VM", "GND", bare=("1",))
P.rail((32 * u, y), (40 * u, y), (48 * u, y), (58 * u, y), (66 * u, y), (74 * u, y), (80 * u, y))
P.net_at("VM", 80 * u, y, 1, 0, "vm")
P.ends[15 * u, y] += 1; P.ends[23 * u, y] += 1
P.net_at("VIN", 15 * u, y, 0, -1, "vin")
P.net_at("VIN_F", 23 * u, y, 0, -1, "vinf")
P.flag("VIN", 90 * u, 17 * u); P.flag("VIN_F", 95 * u, 17 * u); P.flag("VM", 100 * u, 17 * u); P.flag("GND", 105 * u, 17 * u)
P.text("Q1 blocks a reversed supply. D2 keeps its gate within the 20 V limit.\nD1 clamps the supply below the driver's 40 V limit.\n"
       "F1 is slow-blow so charging C1 and C2 does not open it.", 52 * u, y + 9 * u, 1.6)

P.box(14, 97, 283, 163, "3.3 V supply: 24 V to 3.3 V buck converter")
y = 50 * u
P.part("Regulator_Switching:LMR51430", "U1", PARTS["U_BUCK"], "U_BUCK", 38 * u, y + u,
       {"1": "GND", "2": "BUCK_SW", "3": "VM", "4": "BUCK_FB", "5": "VM", "6": "BUCK_BOOT"}, bare=("3", "5", "2", "6"),
       text_at=(35 * u, y - 5.6, 35 * u, y - 3.4, "left"))
two(P, C, "C4", "C_4U7", 10 * u, y + 1.5 * u, "VM", "GND", bare=("1",))
two(P, C, "C5", "C_4U7", 17 * u, y + 1.5 * u, "VM", "GND", bare=("1",))
two(P, C, "C6", "C_100N", 24 * u, y + 1.5 * u, "VM", "GND", bare=("1",))
P.rail((7 * u, y), (10 * u, y), (17 * u, y), (24 * u, y), (31 * u, y), (34 * u, y)); P.net_at("VM", 7 * u, y, -1, 0, "vm2")
P.rail((31 * u, y), (31 * u, y + 2 * u), (34 * u, y + 2 * u))
two(P, C, "C7", "C_100N", 49 * u, y - 0.5 * u, "BUCK_BOOT", "BUCK_SW", bare=("1", "2"), text_at=(50 * u, y - 2.6, 50 * u, y - 0.2, "left"))
P.rail((42 * u, y), (45 * u, y), (45 * u, y - 2 * u), (49 * u, y - 2 * u)); P.net_at("BUCK_BOOT", 45 * u, y - 2 * u, 0, -1, "boot")
P.rail((42 * u, y + u), (49 * u, y + u), (53 * u, y + u), (55.5 * u, y + u)); P.ends[53 * u, y + u] += 1; P.net_at("BUCK_SW", 53 * u, y + u, 0, 1, "sw")
two(P, L, "L1", "L_6U8", 57 * u, y + u, "BUCK_SW", "+3V3", 90, bare=("1", "2"), text_at=(57 * u, y - 2.4, 57 * u, y - 0.2, None))
two(P, C, "C8", "C_22U", 66 * u, y + 2.5 * u, "+3V3", "GND", bare=("1",))
two(P, C, "C9", "C_22U", 74 * u, y + 2.5 * u, "+3V3", "GND", bare=("1",))
two(P, R, "R2", "R_100K", 82 * u, y + 2.5 * u, "+3V3", "BUCK_FB", bare=("1",))
two(P, R, "R3", "R_22K1", 90 * u, y + 2.5 * u, "BUCK_FB", "GND")
P.rail((58.5 * u, y + u), (66 * u, y + u), (74 * u, y + u), (82 * u, y + u)); P.ends[74 * u, y + u] += 1; P.net_at("+3V3", 74 * u, y + u, 0, -1, "3v3")
P.flag("+3V3", 98 * u, y + u)
P.text("Vout = 0.6 V x (1 + 100k / 22.1k) = 3.31 V. L1 and the output capacitors follow datasheet table 9-1 (500 kHz).\n"
       "A separate converter is used because the motor driver's own 3.3 V output is limited to 170 mA and Wi-Fi peaks need about 350 mA.",
       10 * u, y + 11 * u, 1.6)

# ---------------------------------------------------------------- motor drive
M = sheet("motor", "Three-phase motor drive")
M.box(14, 14, 283, 163, "Sensorless field-oriented motor driver with built-in bridge and current sensing")
X, Y = 46 * u, 32 * u
nets = {"18": "SPEED", "15": "DRVOFF", "24": "GND", "19": "FG", "1": "nFAULT", "20": "SDA", "21": "SCL", "23": "GND", "22": "GND",
        "10": "VM", "9": "DRV_CP", "8": "DRV_CPH", "7": "DRV_CPL", "12": "PH_A", "13": "PH_B", "14": "PH_C", "6": "BK_SW", "4": "BK_OUT",
        "17": "DRV_AVDD", "2": "DRV_DVDD", "11": "GND", "5": "GND", "16": "GND", "3": "GND", "25": "GND"}
M.part("fan:MCF8315D", "U2", PARTS["U_DRV"], "U_DRV", X, Y, nets, text_at=(X, Y - 21.4, X, Y - 19.2, None))
row, y = [70, 77, 84, 91, 98, 105], 14 * u
two(M, C, "C10", "C_10U", 70 * u, y, "VM", "GND"); two(M, C, "C11", "C_100N", 78 * u, y, "VM", "GND")
two(M, C, "C12", "C_1U", 86 * u, y, "DRV_CP", "VM"); two(M, C, "C13", "C_47N", 94 * u, y, "DRV_CPH", "DRV_CPL")
y = 30 * u
two(M, C, "C14", "C_1U", 70 * u, y, "DRV_AVDD", "GND"); two(M, C, "C15", "C_1U", 78 * u, y, "DRV_DVDD", "GND")
two(M, L, "L2", "L_47U", 86 * u, y, "BK_SW", "BK_OUT"); two(M, C, "C16", "C_22U", 94 * u, y, "BK_OUT", "GND")
y = 14 * u
two(M, R, "R4", "R_5K1", 8 * u, y, "+3V3", "FG"); two(M, R, "R5", "R_5K1", 15 * u, y, "+3V3", "nFAULT")
two(M, R, "R6", "R_5K1", 8 * u, 30 * u, "+3V3", "SDA"); two(M, R, "R7", "R_5K1", 15 * u, 30 * u, "+3V3", "SCL")
two(M, R, "R8", "R_10K", 22 * u, 14 * u, "+3V3", "DRVOFF"); two(M, R, "R9", "R_100K", 22 * u, 30 * u, "SPEED", "GND")
M.part("Connector_Generic:Conn_01x03", "J2", PARTS["J_MOT"], "J_MOT", 84 * u, 47 * u, {"1": "PH_A", "2": "PH_B", "3": "PH_C"},
       text_at=(86 * u, 46.4 * u, 86 * u, 47.4 * u, "left"))
M.text("R8 holds the bridge off whenever the controller is in reset or not running, so a dead controller cannot leave the motor driven.\n"
       "TI suggests a pull-down on DRVOFF; the pull-up here is a deliberate change for safe shutdown.\n"
       "R9 keeps the driver asleep until the controller asks for speed.\n"
       "The driver's internal buck runs with L2 and C16 only to supply itself; nothing else loads it.\n"
       "BRAKE, EXT_CLK and EXT_WD are unused and tied to ground, as the datasheet allows.\n"
       "Capacitors on VM and the charge pump are rated at least twice the 24 V supply.", 8 * u, 53 * u, 1.6)

# ---------------------------------------------------------------- controller
U = sheet("mcu", "Wi-Fi controller and programming")
U.box(14, 14, 283, 163, "ESP32-C3 module, start-up straps, button, status light and programming pads")
X, Y = 46 * u, 32 * u
nets = {"1": "+3V3", "2": "EN", "3": "SDA", "4": "SCL", "5": "SPEED", "6": "DRVOFF", "7": "LED_N", "8": "BOOT", "9": "GND", "10": "nFAULT",
        "11": "RXD", "12": "TXD", "13": "USB_DN", "14": "USB_DP", "15": "FG", "16": "STRAP2", "17": "IR_RX", "18": "NTC", "19": "GND"}
U.part("RF_Module:ESP32-C3-WROOM-02", "U3", PARTS["U_MCU"], "U_MCU", X, Y, nets, text_at=(X + 6, Y - 25, X + 6, Y - 22.8, "left"))
two(U, C, "C17", "C_10U", 70 * u, 14 * u, "+3V3", "GND"); two(U, C, "C18", "C_100N", 78 * u, 14 * u, "+3V3", "GND")
two(U, R, "R10", "R_10K", 8 * u, 16 * u, "+3V3", "EN"); two(U, C, "C19", "C_1U", 15 * u, 16 * u, "EN", "GND")
two(U, R, "R11", "R_10K", 8 * u, 32 * u, "+3V3", "STRAP2"); two(U, R, "R12", "R_10K", 15 * u, 32 * u, "+3V3", "LED_N")
two(U, R, "R13", "R_10K", 22 * u, 32 * u, "+3V3", "BOOT")
two(U, "Device:LED", "D3", "D_LED", 90 * u, 32 * u, "LED_N", "LED_A", text_at=(90 * u, 32 * u - 5.4, 90 * u, 32 * u - 3.2, None))
two(U, R, "R14", "R_1K", 90 * u, 40 * u, "+3V3", "LED_A", 90, text_at=(90 * u, 40 * u - 4.6, 90 * u, 40 * u - 2.4, None))
two(U, "Switch:SW_Push", "SW1", "SW_BTN", 90 * u, 48 * u, "BOOT", "GND", text_at=(90 * u, 48 * u - 5.6, 90 * u, 48 * u - 3.4, None))
U.part("Connector_Generic:Conn_01x06", "J3", PARTS["J_PROG"], "J_PROG", 74 * u, 32 * u,
       {"1": "+3V3", "2": "TXD", "3": "RXD", "4": "EN", "5": "BOOT", "6": "GND"}, text_at=(75.5 * u, 31.4 * u, 75.5 * u, 32.4 * u, "left"))
U.text("GPIO2, GPIO8 and GPIO9 must be high at power-up; R11 to R13 hold them there. Holding SW1 while powering up starts serial download.\n"
       "Analogue inputs and the motor signals use pins that are quiet at start-up. No firmware exists for this board yet.", 8 * u, 57 * u, 1.6)

# ---------------------------------------------------------------- inputs, sensing, test points
I = sheet("io", "Remote receiver, temperature sensor and test points")
I.box(14, 14, 140, 92, "Infrared remote receiver")
I.part("Interface_Optical:TSOP382xx", "U4", PARTS["U_IR"], "U_IR", 14 * u, 20 * u, {"1": "IR_RX", "2": "GND", "3": "IR_VS"},
       text_at=(9 * u, 20 * u - 11.4, 9 * u, 20 * u - 9.2, "left"))
two(I, R, "R15", "R_100R", 34 * u, 19 * u, "+3V3", "IR_VS"); two(I, C, "C20", "C_4U7", 42 * u, 19 * u, "IR_VS", "GND")
I.flag("IR_VS", 49 * u, 18 * u)
I.text("R15 and C20 are the supply filter the datasheet recommends.", 6 * u, 31 * u, 1.6)
I.box(145, 14, 283, 92, "Board temperature next to the motor driver")
two(I, R, "R16", "R_10K", 66 * u, 19 * u, "+3V3", "NTC"); two(I, "Device:Thermistor_NTC", "TH1", "TH_10K", 76 * u, 19 * u, "NTC", "GND")
two(I, C, "C21", "C_100N", 86 * u, 19 * u, "NTC", "GND")
I.text("1.65 V at 25 °C, about 0.43 V at 85 °C. A second reading comes from the driver over I2C.", 59 * u, 31 * u, 1.6)
I.box(14, 97, 283, 163, "Test points, mounting holes and alignment marks")
tps = ["VM", "+3V3", "GND", "GND", "FG", "nFAULT", "SDA", "SCL", "DRVOFF", "SPEED", "BK_OUT", "STRAP2", "USB_DN", "USB_DP"]
for i, n in enumerate(tps):
    x, y = (9 + 7.5 * i) * u, 46 * u
    I.part("Connector:TestPoint", f"TP{i + 1}", dict(PARTS["TP"], value=n), "TP", x, y, {"1": n}, text_at=(x, y - 7.6, x, y - 5.4, None))
for i in range(3):
    I.part("Mechanical:MountingHole", f"H{i + 1}", PARTS["HOLE"], "HOLE", (12 + 14 * i) * u, 60 * u, {})
    I.part("Mechanical:Fiducial", f"FID{i + 1}", PARTS["FID"], "FID", (60 + 14 * i) * u, 60 * u, {})

# ---------------------------------------------------------------- root
top = sheet("root", "BLDC ceiling fan controller, 24 V prototype")
subs = [(P, 25, 40), (M, 160, 40), (U, 25, 105), (I, 160, 105)]
for n, (s, x, y) in enumerate(subs):
    top.subsheet(s, x, y, 110, 42, n + 2)
about = ["24 V DC in, 3 A slow-blow fuse, reverse-polarity switch,\nsurge clamp, 440 uF bulk storage, 3.3 V buck converter",
         "MCF8315D sensorless motor driver, built-in 3-phase bridge\nand current sensing, off by default until the controller runs",
         "ESP32-C3-WROOM-02 module: motor commands over I2C,\nWi-Fi, button, status light, programming pads",
         "38 kHz infrared receiver, board thermistor,\n14 test points, 3 mounting holes"]
for (s, x, y), t in zip(subs, about):
    top.text(t, x + 4, y + 8, 2)
top.text("Test project, not for manufacture. Isolated 24 V DC only: never connect to the mains.\nNets are joined by name across sheets.",
         25, 165, 2)
info = dict(date="2026-12-28", company="Test project, not for manufacture", comments=("Generated by build_schematic.py",))
for s in (top, P, M, U, I):
    s.junctions()
    s.write(f"{OUT}/{'fan-controller' if s is top else s.name}.kicad_sch", **info)

nets = {}
for s in (P, M, U, I):
    for n, pins in s.nets.items():
        nets.setdefault(n, set()).update(pins)
json.dump({n: sorted(map(list, p)) for n, p in sorted(nets.items())}, open(f"{HERE}/intended_nets.json", "w"), indent=0)
print(f"wrote 5 sheets, {len(nets)} nets, {sum(map(len, nets.values()))} pins")
