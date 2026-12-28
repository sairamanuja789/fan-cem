"""Writes fan.kicad_sym: the MCF8315D symbol, from the pin table in TI datasheet SLLSG06A."""
import os
L = [("18", "SPEED/WAKE", "input"), ("15", "DRVOFF", "input"), ("24", "BRAKE", "input"), None, ("19", "FG", "open_collector"),
     ("1", "~{FAULT}", "open_collector"), None, ("20", "SDA", "bidirectional"), ("21", "SCL", "input"), None,
     ("23", "EXT_CLK", "input"), ("22", "EXT_WD", "input")]
R = [("10", "VM", "power_in"), ("9", "CP", "passive"), ("8", "CPH", "passive"), ("7", "CPL", "passive"), ("12", "OUTA", "output"),
     ("13", "OUTB", "output"), ("14", "OUTC", "output"), ("6", "SW_BK", "power_out"), ("4", "FB_BK", "input"),
     ("17", "AVDD", "power_out"), ("2", "DVDD", "power_out")]
B = [("11", "PGND"), ("5", "GND_BK"), ("16", "AGND"), ("3", "DGND"), ("25", "EP")]
fx = "(effects (font (size 1.27 1.27)))"
W, T, BOT = 15.24, 17.78, -22.86
def pin(t, x, y, a, name, num):
    return f'(pin {t} line (at {x:g} {y:g} {a}) (length 2.54) (name "{name}" {fx}) (number "{num}" {fx}))'
pins = [pin(p[2], -W - 2.54, 15.24 - 2.54 * i, 0, p[1], p[0]) for i, p in enumerate(L) if p]
pins += [pin(p[2], W + 2.54, 15.24 - 2.54 * i, 180, p[1], p[0]) for i, p in enumerate(R)]
pins += [pin("power_in", -10.16 + 5.08 * i, BOT - 2.54, 90, n, num) for i, (num, n) in enumerate(B)]
prop = lambda k, v, y, h=False: f'(property "{k}" "{v}" (at 0 {y:g} 0) {"(hide yes) " if h else ""}{fx})'
out = f'''(kicad_symbol_lib (version 20251024) (generator "make_symbols.py") (generator_version "10.0")
(symbol "MCF8315D"
 (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
 {prop("Reference", "U", 20.32)} {prop("Value", "MCF8315D", -30.48)}
 {prop("Footprint", "fan:HTSSOP-24-1EP_4.4x7.8mm_P0.65mm_EP3.2x5.26mm", 0, True)}
 {prop("Datasheet", "https://www.ti.com/lit/ds/symlink/mcf8315d.pdf", 0, True)}
 {prop("Description", "Three-phase sensorless FOC motor driver, HTSSOP-24", 0, True)}
 (symbol "MCF8315D_0_1" (rectangle (start {-W} {T}) (end {W} {BOT}) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "MCF8315D_1_1" {chr(10).join(pins)})
 (embedded_fonts no)))
'''
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fan.kicad_sym"), "w").write(out)
print("MCF8315D symbol:", len(pins), "pins")
