"""Copies four KiCad footprints into the project library, with the changes listed, and links project 3D models."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__)); LIB = "/usr/share/kicad/footprints"
JOBS = [("Package_SO", "HTSSOP-24-1EP_4.4x7.8mm_P0.65mm_EP3.2x5mm", "HTSSOP-24-1EP_4.4x7.8mm_P0.65mm_EP3.2x5.26mm", "HTSSOP-24"),
        ("Connector_JST", "JST_VH_B2P-VH_1x02_P3.96mm_Vertical", None, "JST_VH_2"),
        ("Connector_JST", "JST_VH_B3P-VH_1x03_P3.96mm_Vertical", None, "JST_VH_3"),
        ("Fuse", "Fuse_Littelfuse-NANO2-451_453", "Fuse_Littelfuse_NANO2", "NANO2"),
        ("OptoDevice", "Vishay_MINICAST-3Pin", "Vishay_MINICAST-3Pin_LensOut", "TSOP382_LensOut")]
for lib, name, new, model in JOBS:
    s = open(f"{LIB}/{lib}.pretty/{name}.kicad_mod").read(); new = new or name
    s = s.replace(f'(footprint "{name}"', f'(footprint "{new}"', 1).replace(f'"{name}"', f'"{new}"')
    s = re.sub(r'\(model "[^"]*"', f'(model "${{KIPRJMOD}}/models/{model}.step"', s)
    if model == "HTSSOP-24":     # exposed pad opening from TI land pattern PWP0024J: 3.2 x 5.26 mm
        assert "(size 3.2 5)" in s
        s = s.replace("(size 3.2 5)", "(size 3.2 5.26)")
    open(f"{HERE}/fan.pretty/{new}.kicad_mod", "w").write(s)
    print(new, re.findall(r'\(model[^\n]*', s))
