"""Small writer for KiCad 10 schematics: places library symbols and joins pins by named labels."""
import json, math, os, re, uuid

LIBDIRS = ["/usr/share/kicad/symbols", os.path.dirname(os.path.abspath(__file__))]
NS = uuid.UUID("6f1c7a52-6b0e-4f0e-9d53-24f0b1dc0f24")
uid = lambda *a: str(uuid.uuid5(NS, "/".join(map(str, a))))
f = lambda v: f"{round(v, 4):g}"


def block(s, i):
    depth, quoted = 0, False
    for j in range(i, len(s)):
        c = s[j]
        if c == '"' and s[j - 1] != "\\":
            quoted = not quoted
        if not quoted:
            depth += (c == "(") - (c == ")")
            if depth == 0:
                return s[i:j + 1]
    raise ValueError("unbalanced")


class Symbol:
    cache = {}

    def __init__(self, lib_id):
        lib, name = lib_id.split(":")
        text = next(open(f"{d}/{lib}.kicad_sym").read() for d in LIBDIRS if os.path.exists(f"{d}/{lib}.kicad_sym"))
        find = lambda n: block(text, text.index(f'(symbol "{n}"\n'))
        body = find(name)
        parent = re.search(r'\(extends "([^"]+)"\)', body)
        if parent:
            base = find(parent.group(1)).replace(f'(symbol "{parent.group(1)}_', f'(symbol "{name}_')
            for m in re.finditer(r'\(property "([^"]+)"', body):
                new = block(body, m.start())
                old = base.find(f'(property "{m.group(1)}"')
                base = base.replace(block(base, old), new) if old >= 0 else base
            body = base.replace(f'(symbol "{parent.group(1)}"', f'(symbol "{name}"', 1)
        self.text = body.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
        self.pins = {}
        for m in re.finditer(rf'\(symbol "{re.escape(name)}_(\d+)_\d+"', body):
            for p in re.finditer(r"\(pin \w+ \w+", (b := block(body, m.start()))):
                pb = block(b, p.start())
                x, y, a = map(float, re.search(r"\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)", pb).groups())
                num = re.search(r'\(number "([^"]*)"', pb).group(1)
                self.pins[num] = (int(m.group(1)), x, y, a)

    @classmethod
    def get(cls, lib_id):
        return cls.cache.setdefault(lib_id, None) or cls.cache.__setitem__(lib_id, cls(lib_id)) or cls.cache[lib_id]


POWER = {"GND": ("power:GND", 0), "+3V3": ("power:+3V3", 180)}


class Sheet:
    def __init__(self, project, root, name, title, paper="A3"):
        self.project, self.root, self.name, self.title, self.paper = project, root, name, title, paper
        self.uuid = uid("sheet", name)
        self.items, self.libs, self.nets, self.npwr = [], {}, {}, 0

    def path(self):
        return f"/{self.root}" if self.name == "root" else f"/{self.root}/{uid('sheetsym', self.name)}"

    def raw_symbol(self, lib_id, ref, value, x, y, rot=0, unit=1, props=(), in_bom=True, dnp=False, hide_ref=False,
                   text_at=None):
        sym = Symbol.get(lib_id)
        self.libs[lib_id] = sym.text
        yn = "yes" if in_bom else "no"
        rx, ry, vx, vy, just = text_at or (x + 2.54, y - 1.27, x + 2.54, y + 1.27, "left")
        font = lambda hide=False, j=None: ("(effects (font (size 1.27 1.27))" + (f" (justify {j})" if j else "") + ")" + (" (hide yes)" if hide else ""))
        # KiCad 10 wants "hide" as a property attribute
        def prop(k, v, px, py, hide, j=None):
            return (f'(property "{k}" "{v}" (at {f(px)} {f(py)} {90 if rot in (90, 270) else 0}) '
                    f'{"(hide yes) " if hide else ""}(effects (font (size 1.27 1.27)){f" (justify {j})" if j else ""}))')
        p = [prop("Reference", ref, rx, ry, hide_ref, just), prop("Value", value, vx, vy, False, just)]
        p += [prop(k, v, x, y, True) for k, v in props]
        su = uid(self.name, ref, unit)
        pins = " ".join(f'(pin "{n}" (uuid "{uid(su, n)}"))' for n in sym.pins)
        self.items.append(
            f'(symbol (lib_id "{lib_id}") (at {f(x)} {f(y)} {rot}) (unit {unit}) (exclude_from_sim no) (in_bom {yn}) '
            f'(on_board yes) (dnp {"yes" if dnp else "no"}) (uuid "{su}") {" ".join(p)} {pins} '
            f'(instances (project "{self.project}" (path "{self.path()}" (reference "{ref}") (unit {unit})))))')

    @staticmethod
    def pin_xy(pin, x, y, rot):
        _, px, py, pa = pin
        r = math.radians(rot)
        ax, ay = px * math.cos(r) - py * math.sin(r), px * math.sin(r) + py * math.cos(r)
        out = math.radians(pa + 180 + rot)      # direction away from the body
        return round(x + ax, 4), round(y - ay, 4), round(math.cos(out)), round(-math.sin(out))

    def wire(self, x1, y1, x2, y2):
        self.items.append(f'(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) (stroke (width 0) (type default)) '
                          f'(uuid "{uid(self.name, "w", x1, y1, x2, y2)}"))')

    def net_at(self, net, x, y, dx, dy, key):
        """Join a point to a named net with a power symbol or a global label."""
        if net == "NC":
            self.items.append(f'(no_connect (at {f(x)} {f(y)}) (uuid "{uid(self.name, "nc", x, y)}"))')
            return
        ex, ey = x + 2.54 * dx, y + 2.54 * dy
        self.wire(x, y, ex, ey)
        if net in POWER:
            lib, _ = POWER[net]
            self.npwr += 1
            rot = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[(dx, dy)]
            if net == "+3V3":
                rot = (rot + 180) % 360
            tx, ty = ex + 3.4 * dx, ey + 3.4 * dy
            self.raw_symbol(lib, f"#PWR{uid(self.name, key)[:6]}", net, ex, ey, rot, in_bom=False, hide_ref=True,
                            text_at=(ex, ey, tx + (1.6 * dx), ty, "center" if False else None))
            return
        ang = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(dx, dy)]
        just = "left" if ang in (0, 90) else "right"
        self.items.append(
            f'(global_label "{net}" (shape passive) (at {f(ex)} {f(ey)} {ang}) (effects (font (size 1.27 1.27)) (justify {just})) '
            f'(uuid "{uid(self.name, "gl", net, ex, ey)}") (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {f(ex)} {f(ey)} 0) '
            f'(hide yes) (effects (font (size 1.27 1.27)))))')

    def part(self, lib_id, ref, part, code, x, y, nets, rot=0, unit=1, text_at=None):
        sym = Symbol.get(lib_id)
        props = [("Footprint", part["fp"]), ("Datasheet", ""), ("Description", part["desc"]), ("MPN", part["mpn"]),
                 ("Manufacturer", part["mfr"]), ("PartCode", code)]
        if text_at is None and rot in (90, 270):
            text_at = (x, y - 3.6, x, y + 3.6, None)
        self.raw_symbol(lib_id, ref, part["value"], x, y, rot, unit, props, not part.get("nobom"), part.get("dnp", False),
                        text_at=text_at)
        seen = set()
        for num, pin in sym.pins.items():
            if pin[0] not in (0, unit):
                continue
            net = nets[num]
            if net != "NC":
                self.nets.setdefault(net, set()).add((ref, num))
            px, py, dx, dy = self.pin_xy(pin, x, y, rot)
            if (px, py) in seen:                # stacked pins share one connection point
                continue
            seen.add((px, py))
            self.net_at(net, px, py, dx, dy, f"{ref}.{num}")

    def flag(self, net, x, y):
        self.npwr += 1
        self.raw_symbol("power:PWR_FLAG", f"#FLG{uid(self.name, net)[:6]}", "PWR_FLAG", x, y, 0, in_bom=False, hide_ref=True,
                        text_at=(x, y, x, y - 4.2, None))
        self.net_at(net, x, y, 0, 1, f"flag{net}")

    def text(self, s, x, y, size=1.6, bold=False):
        s = s.replace("\n", "\\n").replace('"', "'")
        self.items.append(f'(text "{s}" (exclude_from_sim yes) (at {f(x)} {f(y)} 0) (effects (font (size {size} {size})'
                          f'{" (bold yes)" if bold else ""}) (justify left top)) (uuid "{uid(self.name, "t", x, y)}"))')

    def box(self, x1, y1, x2, y2, title):
        self.items.append(f'(rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.2) (type dash) (color 90 110 140 1)) '
                          f'(fill (type none)) (uuid "{uid(self.name, "b", x1, y1)}"))')
        self.text(title, x1 + 2, y1 + 2, 2.2, True)

    def subsheet(self, sub, x, y, w, h, page):
        self.items.append(
            f'(sheet (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
            f'(stroke (width 0.25) (type solid)) (fill (color 235 242 250 1)) (uuid "{uid("sheetsym", sub.name)}") '
            f'(property "Sheetname" "{sub.title}" (at {f(x)} {f(y - 1.2)} 0) (effects (font (size 2 2) (bold yes)) (justify left bottom))) '
            f'(property "Sheetfile" "{sub.name}.kicad_sch" (at {f(x)} {f(y + h + 1.2)} 0) (effects (font (size 1.27 1.27)) (justify left top))) '
            f'(instances (project "{self.project}" (path "/{self.root}" (page "{page}")))))')

    def write(self, path, date, company, comments=()):
        head = (f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") '
                f'(uuid "{self.root if self.name == "root" else self.uuid}") (paper "{self.paper}") '
                f'(title_block (title "{self.title}") (date "{date}") (rev "A") (company "{company}") '
                + " ".join(f'(comment {i + 1} "{c}")' for i, c in enumerate(comments)) + ")")
        libs = "(lib_symbols " + "\n".join(self.libs.values()) + ")"
        tail = '(sheet_instances (path "/" (page "1")))' if self.name == "root" else ""
        open(path, "w").write(head + "\n" + libs + "\n" + "\n".join(self.items) + "\n" + tail + "\n(embedded_fonts no))\n")


class Wired(Sheet):
    """Adds drawn rails: pins listed in `bare` are left for rails to join."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.pinpos, self.ends = {}, {}

    def part(self, lib_id, ref, part, code, x, y, nets, rot=0, unit=1, text_at=None, bare=()):
        sym = Symbol.get(lib_id)
        for num, pin in sym.pins.items():
            if pin[0] in (0, unit):
                self.pinpos[ref, num] = self.pin_xy(pin, x, y, rot)[:2]
        keep = self.net_at
        def net_at(net, px, py, dx, dy, key):
            if key.rsplit(".", 1)[1] in bare:
                self.ends[px, py] = self.ends.get((px, py), 0) + 1
                return
            keep(net, px, py, dx, dy, key)
        self.net_at = net_at
        super().part(lib_id, ref, part, code, x, y, nets, rot, unit, text_at)
        del self.net_at

    def rail(self, *pts):
        """Polyline; every interior point given becomes a node that pins or other rails can join."""
        for a, b in zip(pts, pts[1:]):
            self.wire(*a, *b)
            for p in (a, b):
                self.ends[p] = self.ends.get(p, 0) + 1

    def junctions(self):
        for (x, y), n in self.ends.items():
            if n >= 3:
                self.items.append(f'(junction (at {f(x)} {f(y)}) (diameter 0) (color 0 0 0 0) (uuid "{uid(self.name, "j", x, y)}"))')
