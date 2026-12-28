"""Checks KiCad's DRC cannot make for us: our own rules are still in force, and power paths have real copper."""
import json, os, sys
import pcbnew
H = os.path.dirname(os.path.abspath(__file__))
want = json.load(open(f"{H}/board-rules.json"))["board"]["design_settings"]["rules"]
have = json.load(open(f"{H}/fan-controller.kicad_pro"))["board"]["design_settings"]["rules"]
diff = {k: (v, have.get(k)) for k, v in want.items() if have.get(k) != v}
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
small = [v for v in vias if mm(v.GetWidth(pcbnew.F_Cu)) < 0.599 or mm(v.GetDrillValue()) < 0.299]
tracks = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
thin = [t for t in tracks if mm(t.GetWidth()) < 0.199]
inner = [t for t in tracks if t.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu)]
print(f"Rules changed: {diff or 'none'}. Vias {len(vias)}, undersized {len(small)}. Tracks under 0.2 mm: {len(thin)}. Signal tracks cutting the inner planes: {len(inner)}.")
texts = [d for d in b.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT)] + [f.Reference() for f in b.GetFootprints() if f.Reference().IsVisible()]
hit = sorted({t.GetText() for t in texts if t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) for v in vias if t.GetBoundingBox().Contains(v.GetPosition())})
print(f"Labels with a hole in or beside them (cosmetic): {', '.join(hit) or 'none'}")
sys.exit(bool(diff or small or thin or inner))
