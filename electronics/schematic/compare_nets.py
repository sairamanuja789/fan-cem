"""Independent check: KiCad's exported netlist must match the nets the design script intended."""
import json, os, re, sys
s = open(sys.argv[1]).read()
got = {}
for b in re.split(r"\(net\s", s[s.index("(nets"):])[1:]:
    name = re.search(r'\(name "([^"]*)"', b).group(1)
    pins = set(re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"', b))
    if pins: got[name.lstrip("/")] = pins
want = {n: {tuple(p) for p in v} for n, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "intended_nets.json"))).items()}
bad = [(n, sorted(want.get(n, set()) ^ got.get(n, set()))) for n in sorted(want.keys() | got.keys()) if want.get(n) != got.get(n)]
print(f"Netlist: {len(got)} nets, {sum(map(len, got.values()))} pins, {len(bad)} differences from intent")
for b in bad: print("  ", b)
sys.exit(bool(bad))
