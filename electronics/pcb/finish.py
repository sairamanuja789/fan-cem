"""Last step on the routed board: title block and layer stack, so the manufacturing files state them. usage: finish.py BOARD"""
import re, sys
import pcbnew
path = sys.argv[1]
b = pcbnew.LoadBoard(path); t = b.GetTitleBlock()
t.SetTitle("BLDC fan controller"); t.SetRevision("A"); t.SetDate("2026-12-28"); t.SetComment(0, "Computer-only test design. Not released for manufacture.")
pcbnew.SaveBoard(path, b)
# Thin outer dielectric keeps each signal layer close to its plane; 35 um copper on all four layers; 1.6 mm in total.
di = lambda n, kind, mm: f'\t\t\t(layer "dielectric {n}"\n\t\t\t\t(type "{kind}")\n\t\t\t\t(thickness {mm})\n\t\t\t\t(material "FR4")\n\t\t\t\t(epsilon_r 4.4)\n\t\t\t\t(loss_tangent 0.02)\n\t\t\t)\n'
la = lambda n, kind, mm=None: f'\t\t\t(layer "{n}"\n\t\t\t\t(type "{kind}")\n' + (f"\t\t\t\t(thickness {mm})\n" if mm else "") + "\t\t\t)\n"
stack = ("\t\t(stackup\n" + la("F.SilkS", "Top Silk Screen") + la("F.Paste", "Top Solder Paste") + la("F.Mask", "Top Solder Mask", 0.01) + la("F.Cu", "copper", 0.035) + di(1, "prepreg", 0.21)
         + la("In1.Cu", "copper", 0.035) + di(2, "core", 1.02) + la("In2.Cu", "copper", 0.035) + di(3, "prepreg", 0.21) + la("B.Cu", "copper", 0.035)
         + la("B.Mask", "Bottom Solder Mask", 0.01) + la("B.Paste", "Bottom Solder Paste") + la("B.SilkS", "Bottom Silk Screen") + '\t\t\t(copper_finish "ENIG")\n\t\t\t(dielectric_constraints no)\n\t\t)\n')
s = open(path).read()
s = re.sub(r"\t\t\(stackup\n.*?\n\t\t\)\n", "", s, flags=re.S)
assert s.count("\t(setup\n") == 1
open(path, "w").write(s.replace("\t(setup\n", "\t(setup\n" + stack, 1))
