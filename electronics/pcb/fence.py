"""add: temporary no-track areas over the top-side power pours. remove: take them away again. nets: list the signal nets to route."""
import json, os, sys
import pcbnew
POWER = {"GND", "VM", "VIN", "VIN_F", "+3V3", "PH_A", "PH_B", "PH_C", "BUCK_SW", "RPP_G", "DRV_CP"}
b = pcbnew.LoadBoard(sys.argv[2])
if sys.argv[1] == "nets":
    print(" ".join(sorted(n for n in map(str, b.GetNetsByName().keys()) if n and n not in POWER)))
elif sys.argv[1] == "add":
    for name, z in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pours.json"))).items():
        if z["layer"] != "F": continue
        k = pcbnew.ZONE(b); k.SetIsRuleArea(True); k.SetZoneName("FENCE"); k.SetLayer(pcbnew.F_Cu)
        k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowZoneFills(False); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
        c = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in z["pts"]: c.Append(pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 + y)))
        c.SetClosed(True); k.Outline().AddOutline(c); b.Add(k)
    pcbnew.SaveBoard(sys.argv[3], b)
else:
    for z in [z for z in b.Zones() if z.GetZoneName() == "FENCE"]: b.Delete(z)
    pcbnew.SaveBoard(sys.argv[3], b)
