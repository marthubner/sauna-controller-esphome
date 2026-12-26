# Hole-level perfboard plans for the 7" build (boards M / A / B), heating-monitor style.
#
#   python hardware/gen_perfboards.py  -> src/out/perfboard-M/A/B.svg/.png/.txt (routing check; the bench sheets are gen_buildsheet.py)
#
# Parts and pins come from boards.py, the NETS from gen_schematic.py (one netlist). Every connection is routed as an
# insulated wire on the solder side, on half-grid lanes between the holes; neighbouring pads of one net = solder bridge.
# Checks (script stops on an error): every schematic pin of a board part sits on a hole, every net of a board is
# connected, no wire touches a foreign pad, mains / 5 V copper stay in their zones on board M.
import heapq
import pathlib
import subprocess
from collections import defaultdict

import sys
import boards as bd

ROOT = pathlib.Path(__file__).resolve().parents[1]


def spacer_spots():
    """Spacer screws under each board (from the 7" model): board key -> [(x, y)] in box mm."""
    for p in ("model/common", "model/7inch"):
        sys.path.insert(0, str(ROOT / p))
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        import brackets_7 as br
        br.place_spacers()
    return {k: br.TRAYS[f"tray-{k}"]["spacers"] for k in bd.BOARDS
            if br.TRAYS[f"tray-{k}"].get("fix") == "csk"}         # nylon studs end inside the tray: nothing sticks up

HERE = pathlib.Path(__file__).parent
DEV = HERE.parent / "out"; DEV.mkdir(exist_ok=True)
SRC = (HERE / "gen_schematic.py").read_text(encoding="utf-8")
_ns = {"__file__": str(HERE / "gen_schematic.py")}
exec(SRC.split("# ------------------------------------------------------------------ checks")[0], _ns)
SCH = {p["ref"]: p for p in _ns["P"]}
for _n, _i in bd.ESP_IDX.items():                      # board pin name must match the schematic pin at that index
    assert SCH["A-U1"]["pins"][_i][0].split()[0] == _n, f"ESP_IDX: {_n} -> schematic {SCH['A-U1']['pins'][_i][0]}"
JUMPER_NETS = set()                     # (coil jumpers of the old reworked board B - not used any more)
MAINS_NETS = {"L1", "L1_F", "N"}


def resolve(c, key):
    """(net or None, label) of one pin."""
    if isinstance(key, str) and key.startswith("net:"):
        return key[4:], c["label"]
    if isinstance(key, str) and key.startswith("lab:"):
        return None, key[4:]
    pins = SCH[c["sch"]]["pins"]
    if isinstance(key, int):
        lab, net = pins[key]
        return (None if net == "nc" else net), (lab or ("a" if key == 0 else "b"))
    for lab, net in pins:
        first = lab.split()[0] if lab else ""
        if lab == key or first == key or key in first.split(","):
            return (None if net == "nc" else net), lab
    raise SystemExit(f"{c['sch']}: no schematic pin '{key}'")


PALETTE = ["#1e88e5", "#43a047", "#f4511e", "#8e24aa", "#00acc1", "#c0ca33", "#6d4c41", "#d81b60", "#3949ab", "#7cb342",
           "#fb8c00", "#00897b", "#5d4037", "#e53935", "#039be5", "#9e9d24", "#ad1457", "#26a69a", "#ff7043", "#546e7a",
           "#afb42b", "#4527a0", "#2e7d32", "#ef9a9a"]
FIXED = {"GND": "#111111", "3V3": "#ef6c00", "5V": "#d50000", "12V_F": "#7b1fa2", "12V_RAW": "#ce93d8",
         "L1": "#795548", "L1_F": "#a1887f", "N": "#1565c0", "VBIAS": "#00897b"}
COLORS = {}


def netcol(n):
    """Fixed colours for supplies / mains, the others get distinct colours per board (reset in draw())."""
    if n in FIXED:
        return FIXED[n]
    if n not in COLORS:
        free = [c for c in PALETTE if c not in COLORS.values() and c not in FIXED.values()]
        COLORS[n] = free[0] if free else PALETTE[len(COLORS) % len(PALETTE)]
    return COLORS[n]


# ------------------------------------------------------------------ router
SPOTS = {}
SCREW_R = 3.6                                    # countersunk / stud head radius + margin: no solder joint above it


def route_board(k, b):
    pins = []                                             # (c, r, net, ref, label)
    for c in b["comps"]:
        for (cc, rr, key) in c["pins"]:
            net, lab = resolve(c, key)
            pins.append((cc, rr, net, c["ref"], lab))
    pin_at = {(p[0], p[1]): p for p in pins}
    blocked = set()                                       # half-grid nodes no wire may enter
    for (mc, mr) in b.get("mounts", []):
        for X in range(2 * mc - 2, 2 * mc + 3):
            for Y in range(2 * mr - 2, 2 * mr + 3):
                blocked.add((X, Y))
    for (rc, rr) in bd.rests(b):                          # tray support post under this hole (Ø3)
        for X in range(2 * rc - 1, 2 * rc + 2):
            for Y in range(2 * rr - 1, 2 * rr + 2):
                blocked.add((X, Y))
    if b.get("tie"):
        c0, c1, r = b["tie"]
        for X in range(2 * c0, 2 * c1 + 1):
            blocked.add((X, 2 * r))
    zones = b.get("zones", {})
    problems = []
    for (sx, sy) in SPOTS.get(k, []):                     # spacer screw right under the board: no joints above it
        for c in range(1, b["cols"] + 1):
            for r in range(1, b["rows"] + 1):
                if (b["x0"] + bd.U(c) - sx) ** 2 + (b["y0"] + bd.U(r) - sy) ** 2 < SCREW_R ** 2:
                    blocked.update({(2 * c + dx, 2 * r + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)})
                    if (c, r) in pin_at:
                        problems.append(f"{k}: pad ({c},{r}) {pin_at[(c, r)][3]} sits above the spacer screw at ({sx:.1f}, {sy:.1f})")

    def ok(X, Y, net):
        if not (2 <= X <= 2 * b["cols"] and 2 <= Y <= 2 * b["rows"]):
            return False
        u, v = (X / 2 - 0.5) * bd.PITCH, (Y / 2 - 0.5) * bd.PITCH
        if not all(bd.on_board(b, u + du, v + dv) for du in (-0.6, 0.6) for dv in (-0.6, 0.6)):   # keep off the board edge
            return False
        if (X, Y) in blocked:
            return False
        if "mains" in zones:
            if net in MAINS_NETS and X > 2 * zones["mains"][1]:
                return False
            if net not in MAINS_NETS and X < 2 * zones["selv"][0]:
                return False
        return True

    used = defaultdict(set)                               # node -> nets of wires passing it
    axes = defaultdict(lambda: defaultdict(set))         # node -> net -> {"h", "v"}: lane directions taken there

    def mark(path, net, add=True):
        for p0, p1 in zip(path, path[1:]):
            ax = "h" if p0[1] == p1[1] else "v"
            for n in (p0, p1):
                (axes[n][net].add if add else axes[n][net].discard)(ax)
    wires, bridges = [], []
    nets = defaultdict(list)
    for p in pins:
        if p[2] and p[2] not in JUMPER_NETS:
            nets[p[2]].append(p)
    # MST per net (Manhattan), shortest nets first
    plan = []
    for net, ps in nets.items():
        if len(ps) < 2:
            problems.append(f"{k}: net {net} has only one pad on this board ({ps[0][3]})")
            continue
        inside, rest, edges = [ps[0]], ps[1:], []
        while rest:
            d, a, z = min(((0 if k == "A" and a[3] == z[3] == "U1" else abs(a[0] - z[0]) + abs(a[1] - z[1]), a, z)   # module pins: joined inside
                           for a in inside for z in rest), key=lambda t: t[0])
            edges.append((d, a, z)); inside.append(z); rest.remove(z)
        plan += [(net, a, z, d) for d, a, z in edges]
    plan.sort(key=lambda t: (t[0] in ("GND", "3V3", "5V"), -t[3]))   # power + long runs first, short hops fit in after
    def search(net, a, z, strict=True):
        s, g = (2 * a[0], 2 * a[1]), (2 * z[0], 2 * z[1])
        best = {}
        heap = [(0.0, s, None, [s])]
        while heap:
            cost, node, dr, path = heapq.heappop(heap)
            if node == g:
                return path
            if best.get((node, dr), 1e9) <= cost:
                continue
            best[(node, dr)] = cost
            for dX, dY in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n2 = (node[0] + dX, node[1] + dY)
                if n2 != g:
                    if not ok(*n2, net):
                        continue
                    if n2[0] % 2 == 0 and n2[1] % 2 == 0 and tuple(v // 2 for v in n2) in pin_at:
                        continue                          # never over a pad (own net neither: wires end on pads)
                ax = "h" if dY == 0 else "v"
                along = (n2 != g and any(ax in a_ for nn, a_ in axes[n2].items() if nn != net)) or \
                        (node != s and any(ax in a_ for nn, a_ in axes[node].items() if nn != net))
                if along and strict:
                    continue                              # never run along another net's wire (only cross it)
                step = 1.0 + (2.0 if dr is not None and dr != (dX, dY) else 0.0) + (60.0 if along else 0.0)
                others = used[n2] - {net}
                step += 14.0 * len(others) + (0.6 if net in used[n2] else 0.0)
                if n2[0] % 2 == 0 and n2[1] % 2 == 0:
                    step += 2.5                           # stay on the lanes between the holes where possible
                heapq.heappush(heap, (cost + step, n2, (dX, dY), path + [n2]))
        return None

    internal = []
    if b.get("asbuilt"):                                  # soldered board: keep its wires, route only the rework
        import json
        dat = json.loads((HERE / b["asbuilt"]).read_text())
        rw = b.get("rework", {})
        ren = rw.get("rename", {})
        rm = {tuple(sorted((tuple(x), tuple(y)))) for x, y in rw.get("remove_wires", [])}
        removed = []
        for n, x, y, path in dat["wires"]:
            w = [ren.get(n, n), pin_at[tuple(x)], pin_at[tuple(y)], [tuple(q) for q in path]]
            if tuple(sorted((tuple(x), tuple(y)))) in rm:
                removed.append(w); continue
            for nn in w[3][1:-1]:
                used[nn].add(w[0])
            mark(w[3], w[0])
            wires.append(w)
        for n, x, y in dat["bridges"]:                     # a bridge joins two pads: it takes their (new) common net
            px_, py_ = pin_at[tuple(x)], pin_at[tuple(y)]
            bridges.append((px_[2] if px_[2] == py_[2] else ren.get(n, n), px_, py_))
        kept_w, kept_b = len(wires), len(bridges)
        par = {}

        def fr(x):
            par.setdefault(x, x)
            while par[x] != x:
                x = par[x]
            return x
        for w in wires + bridges:
            par[fr(w[1][:2])] = fr(w[2][:2])
        for net, ps in sorted(nets.items()):
            while True:
                groups = defaultdict(list)
                for q in ps:
                    groups[fr(q[:2])].append(q)
                if len(groups) < 2:
                    break
                gl = list(groups.values())
                d_, x, y = min(((abs(x[0] - y[0]) + abs(x[1] - y[1]), x, y) for x in gl[0] for g2 in gl[1:] for y in g2),
                               key=lambda t: t[0])
                par[fr(x[:2])] = fr(y[:2])
                if d_ == 0:
                    internal.append((net, x, y))
                elif d_ == 1:
                    bridges.append((net, x, y))
                else:
                    found = search(net, x, y) or search(net, x, y, strict=False)
                    if not found:
                        problems.append(f"{k}: no route for {net} ({x[0]},{x[1]}) -> ({y[0]},{y[1]})"); continue
                    for nn in found[1:-1]:
                        used[nn].add(net)
                    mark(found, net)
                    wires.append([net, x, y, found])
        b["_diff"] = dict(removed=[tuple(w) for w in removed], new_wires=[tuple(w) for w in wires[kept_w:]],
                          new_bridges=bridges[kept_b:])
    else:
        internal = []
        for net, a, z, d in plan:
            if d == 0:
                internal.append((net, a, z)); continue
            if d == 1:
                bridges.append((net, a, z)); continue
            found = search(net, a, z) or search(net, a, z, strict=False)
            if not found:
                problems.append(f"{k}: no route for {net} {a[3]}({a[0]},{a[1]}) -> {z[3]}({z[0]},{z[1]})")
                continue
            for n in found[1:-1]:
                used[n].add(net)
            mark(found, net)
            wires.append([net, a, z, found])
        for _ in range(4):                                    # rip up and re-route each wire against all the others
            for w in wires:
                net, a, z, path = w
                for n in path[1:-1]:
                    used[n].discard(net)
                mark(path, net, False)
                for w2 in wires:                              # keep the other wires of this net marked
                    if w2 is not w and w2[0] == net:
                        for n in w2[3][1:-1]:
                            used[n].add(net)
                        mark(w2[3], net)
                new = search(net, a, z) or search(net, a, z, strict=False) or path
                for n in new[1:-1]:
                    used[n].add(net)
                mark(new, net)
                w[3] = new
    wires = [tuple(w) for w in wires]
    # connectivity check (union-find over the pads)
    parent = {}

    def f(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for net, a, z, *_ in wires + [(n, a, z) for n, a, z in bridges + internal]:
        if a[2] != net or z[2] != net:
            problems.append(f"{k}: wire {net} ends on a foreign pad")
        parent[f((a[0], a[1]))] = f((z[0], z[1]))
    for net, ps in nets.items():
        if len({f((p[0], p[1])) for p in ps}) > 1:
            problems.append(f"{k}: net {net} not fully connected")
    crossings = sum(1 for n, s_ in used.items() if len(s_) > 1)
    return pins, wires, bridges, problems, crossings


def check_netlist(all_pins):
    """Every schematic part of M/A/B is placed, and each of its (part, net) pairs sits on at least one hole."""
    probs = []
    have = defaultdict(set)                                # schematic ref -> nets present on its holes
    for k, b in bd.BOARDS.items():
        for c in b["comps"]:
            for (cc, rr, key) in c["pins"]:
                net, _ = resolve(c, key)
                if net:
                    have[c["sch"]].add(net)
    for p in SCH.values():
        if p["board"] not in ("M", "A", "B") or p["ref"] in ("B-W1", "B-L"):
            continue
        if p["ref"] not in have:
            probs.append(f"{p['ref']} ({p['value']}) is not placed on board {p['board']}")
            continue
        for lab, net in p["pins"]:
            if net != "nc" and net not in JUMPER_NETS and net not in have[p["ref"]]:
                probs.append(f"{p['ref']}: pin {lab or '?'} ({net}) has no hole")
    for ref in ("B-L",):                                   # link pads on both boards carry the same nets
        need = {n for _, n in SCH[ref]["pins"]}
        for k in ("A", "B"):
            got = {n for (c, r, n, rf, lab) in all_pins[k] if rf.startswith("L") and rf[1:].isdigit()}
            if need - got:
                probs.append(f"{k}: link pads miss {sorted(need - got)}")
    return probs


# ------------------------------------------------------------------ drawing
PX = 34                                    # px per hole pitch


def draw(k, b, pins, wires, bridges, crossings, diff=None):
    COLORS.clear()
    for n in sorted({p[2] for p in pins if p[2]}):
        netcol(n)
    W, H = b["cols"], b["rows"]
    X0, Y0 = 90, 140
    WIDTH = max(X0 + (W + 1) * PX + 90, 1300)
    out = []
    add = out.append

    def px(c, r):
        return X0 + (c - 0.5) * PX, Y0 + (H + 0.5 - r) * PX

    def upx(u, v):
        return X0 + u / bd.PITCH * PX, Y0 + (H - v / bd.PITCH) * PX

    def text(x, y, s, size=12, col="#222", anchor="start", bold=False, rot=None):
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        tr = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot is not None else ""
        add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{col}" text-anchor="{anchor}"'
            f'{" font-weight=\"bold\"" if bold else ""}{tr}>{s}</text>')
    board_bottom = Y0 + H * PX
    GREY = "#c4c4c4"
    if diff:
        new_w = {(w[1][:2], w[2][:2]) for w in diff["new_wires"]}
        new_b = {(x[1][:2], x[2][:2]) for x in diff["new_bridges"]}
        new_p = set(b["rework"]["new_parts"])
        hot = {q for w in diff["new_wires"] + diff["removed"] for q in (w[1][:2], w[2][:2])} | \
              {q for x in diff["new_bridges"] for q in (x[1][:2], x[2][:2])}
    if diff:
        text(20, 34, f"Board B – REWORK 2026-12-23 (component side): grey = already soldered, stays; "
                     "RED dashed = desolder + remove; colour = new", 20, bold=True)
    else:
        text(20, 34, f"Board {b['title']} – perfboard seen from the COMPONENT side", 20, bold=True)
    text(20, 58, "Coloured lines = insulated wires on the SOLDER side (lanes between the holes); a wire touches only its two end pads. "
                 "Thick short bars = solder bridges between neighbouring pads. Grey boxes = part bodies.", 12, "#444")
    text(20, 76, f"Box position: lower-left corner at x {b['x0']:.1f}, y {b['y0']:.1f} mm (front view). "
                 f"{len(wires)} wires, {len(bridges)} bridges, {crossings} wire crossings (insulated wires over each other are fine).",
         12, "#444")
    fill = "#f8ddd6" if b.get("mains") else "#f5ead2"
    for (u0, u1, v0, v1) in bd.rects(b):
        x0, y1 = upx(u0, v0); x1, y0 = upx(u1, v1)
        add(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" fill="{fill}" stroke="#7a5c2e" stroke-width="2"/>')
    for c in range(1, W + 1):
        x, _ = px(c, 1)
        text(x, Y0 - 8, str(c), 10, "#777", "middle")
        text(x, board_bottom + 18, str(c), 10, "#777", "middle")
    for r in range(1, H + 1):
        _, y = px(1, r)
        text(X0 - 14, y + 4, str(r), 10, "#777", "end")
        text(X0 + W * PX + 14, y + 4, str(r), 10, "#777", "start")
    if b.get("zones"):
        for name, (c0, c1) in (("isolation band – no copper", (b["zones"]["mains"][1] + 1, b["zones"]["selv"][0] - 1)),):
            xa, _ = px(c0, 1); xb, _ = px(c1, 1)
            r0 = b["tie"][2] if b.get("tie") else 1
            add(f'<rect x="{xa - PX / 2:.1f}" y="{Y0:.1f}" width="{xb - xa + PX:.1f}" height="{(H - r0 + 1) * PX:.1f}" '
                f'fill="#ffffff" fill-opacity="0.55" stroke="#c62828" stroke-dasharray="6,4"/>')
            text((xa + xb) / 2, Y0 + 16, name, 11, "#c62828", "middle", True)
    for c in range(1, W + 1):
        for r in range(1, H + 1):
            if bd.hole_ok(b, c, r):
                x, y = px(c, r)
                add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.5" fill="#f3e7c9" stroke="#c9b48a" stroke-width="1.2"/>'
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.3" fill="#fff"/>')
    for cp in b["comps"]:
        if cp["kind"] == "pad":
            continue
        u0, v0, u1, v1 = cp["body"]
        xa, yb = upx(u0, v0); xb, ya = upx(u1, v1)
        isnew = diff and cp["ref"] in new_p
        add(f'<rect x="{xa:.1f}" y="{ya:.1f}" width="{xb - xa:.1f}" height="{yb - ya:.1f}" rx="4" '
            f'fill="{"#2e7d32" if isnew else "#9e9e9e"}" fill-opacity="{0.22 if isnew else 0.16}" '
            f'stroke="{"#2e7d32" if isnew else ("#bdbdbd" if diff else "#616161")}" stroke-width="{2.2 if isnew else 1.3}"/>')
        lab = f"{cp['ref']} {cp['label']}"
        if diff and cp["ref"] in ("RS1", "RS2", "RS3", "R13", "R14"):
            lab = cp["ref"] if cp["ref"] in ("R13", "R14") else ""
        if diff and cp["ref"] == "RS4":
            lab = ""
        if diff and cp["ref"] == "Q2":
            lab = "Q2"
        if diff and cp["ref"] == "U1":
            lab = "U1 socket: ULN2003 OUT"
        wpx, hpx = xb - xa, yb - ya
        if hpx > wpx * 1.6 and hpx > 60:
            text((xa + xb) / 2 + 4, (ya + yb) / 2, lab, 11, "#333", "middle", True, rot=-90)
        else:
            text((xa + xb) / 2, ya + 13 if hpx > 30 else ya - 4, lab, 11, "#333", "middle", True)
    for (mc, mr) in b.get("mounts", []):
        x, y = px(mc, mr)
        add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{PX * 1.1:.1f}" fill="none" stroke="#000" stroke-width="1.5" stroke-dasharray="4,3"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#000"/>')
        text(x, y + PX * 1.1 + 13, "drill Ø3.2 (screw), keep 3x3 free", 10, "#000", "middle")
    for (rc, rr) in bd.rests(b):
        x, y = px(rc, rr)
        add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{PX * 0.6:.1f}" fill="#9e9e9e" fill-opacity="0.6" stroke="#000" stroke-width="1"/>')
        text(x, y + PX * 0.6 + 12, "tray post", 9, "#000", "middle")
    for (sx, sy) in SPOTS.get(k, []):
        u, v = sx - b["x0"], sy - b["y0"]
        if bd.on_board(b, u, v, tol=3):
            x, y = upx(u, v)
            add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{SCREW_R / bd.PITCH * PX:.1f}" fill="#90a4ae" fill-opacity="0.35" stroke="#455a64" stroke-width="1.2"/>')
            text(x, y + 4, "spacer", 9, "#263238", "middle")
    if b.get("tie"):
        c0, c1, r = b["tie"]
        xa, y = px(c0, r); xb, _ = px(c1, r)
        add(f'<rect x="{xa - 5:.1f}" y="{y - 5:.1f}" width="{xb - xa + 10:.1f}" height="10" fill="#fff" stroke="#000" stroke-width="1.5"/>')
        text((xa + xb) / 2, y + 22, "slot 3x9 for the nylon cable tie", 10, "#000", "middle")
    for net, a, z in bridges:
        (xa, ya), (xb, yb) = px(a[0], a[1]), px(z[0], z[1])
        nb = diff and (a[:2], z[:2]) in new_b
        c1, c2 = ("#666", netcol(net)) if (not diff or nb) else ("#d6d6d6", GREY)
        add(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" stroke="{c1}" stroke-width="{14 if nb else 11}" stroke-linecap="round"/>'
            f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" stroke="{c2}" stroke-width="{7 if nb else 5}" stroke-linecap="round"/>')
    def pline(path):
        pts = [path[0]] + [p for i, p in enumerate(path[1:-1], 1)
                           if (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]) != (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])] + [path[-1]]
        return " ".join(f"{px(X / 2, Y / 2)[0]:.1f},{px(X / 2, Y / 2)[1]:.1f}" for X, Y in pts)
    if diff:
        for net, a, z, path in wires:
            if (a[:2], z[:2]) not in new_w:
                add(f'<polyline points="{pline(path)}" fill="none" stroke="{GREY}" stroke-width="3" stroke-linejoin="round"/>')
        wires_c = [w for w in wires if (w[1][:2], w[2][:2]) in new_w]
    else:
        wires_c = wires
    for net, a, z, path in wires_c:
        pts = [path[0]] + [p for i, p in enumerate(path[1:-1], 1)
                           if (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]) != (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])] + [path[-1]]
        s = " ".join(f"{px(X / 2, Y / 2)[0]:.1f},{px(X / 2, Y / 2)[1]:.1f}" for X, Y in pts)
        wd = 5 if diff else 3.2
        add(f'<polyline points="{s}" fill="none" stroke="#fff" stroke-width="{wd + 3.3}" stroke-linejoin="round"/>'
            f'<polyline points="{s}" fill="none" stroke="{netcol(net)}" stroke-width="{wd}" stroke-linejoin="round"/>')
    if diff:
        for net, a, z, path in diff["removed"]:
            add(f'<polyline points="{pline(path)}" fill="none" stroke="#fff" stroke-width="5" stroke-opacity="0.8" stroke-linejoin="round"/>'
                f'<polyline points="{pline(path)}" fill="none" stroke="#d50000" stroke-width="3.5" stroke-dasharray="8,5" stroke-linejoin="round"/>')
            (xa, ya) = px(*a[:2]); (xb, yb) = px(*z[:2])
            for (xx, yy) in ((xa, ya), (xb, yb)):
                add(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="11" fill="none" stroke="#d50000" stroke-width="2.5"/>')
    kind = {cp["ref"]: cp["kind"] for cp in b["comps"]}
    for (c, r, net, ref, lab) in pins:
        x, y = px(c, r)
        col = netcol(net) if net else "#bdbdbd"
        if diff and not (ref in new_p or (c, r) in hot):
            col = "#e0e0e0"
        add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.5" fill="{col}" stroke="{"#9e9e9e" if col == "#e0e0e0" else "#000"}" stroke-width="1"/>')
        first = lab.split("\n")[0]
        if kind[ref] == "pad":
            s = first
        elif ref in ("U1", "U2") and k == "B":
            s = first.split()[0] if first else ""
        elif ref == "U1" and k == "A":
            s = first if net else ""
        elif ref == "J1" and k == "B":
            s = first
        else:
            s = f"{ref}" + (f".{first}" if first and len(first) <= 3 and first not in ("a", "b") else "")
        if diff and ref in new_p:
            s = f"{ref}.{first}" if ref.startswith("Q") else ""
        if s:
            text(x + 8, y - 8, s, 9, "#000" if (not diff or col != "#e0e0e0") else "#aaa")
    # legend + lists
    y = board_bottom + 50
    netsused = sorted({p[2] for p in pins if p[2] and p[2] not in JUMPER_NETS})
    x = 20
    for i, n in enumerate(netsused):
        if x > WIDTH - 180:
            x = 20; y += 20
        add(f'<line x1="{x}" y1="{y - 4}" x2="{x + 28}" y2="{y - 4}" stroke="{netcol(n)}" stroke-width="5"/>')
        text(x + 34, y, n, 11)
        x += 170
    if any(p[2] in JUMPER_NETS for p in pins):
        y += 22
        text(20, y, "Coloured pads without wires (socket contacts 13-16, header T4-T8 / B4-B8) = coil lines: jumpered after the click test.", 12, "#c62828", bold=True)
    y += 30
    for note in (b["rework_steps"] if diff else b.get("notes", [])):
        text(20, y, "• " + note, 12, "#222"); y += 18
    y += 8
    text(20, y, "Parts (holes as column,row):", 13, bold=True); y += 18
    by_ref = defaultdict(list)
    for (c, r, net, ref, lab) in pins:
        by_ref[ref].append(f"({c},{r}) {lab.splitlines()[0]}={net or '-'}")
    col_x, line = [20, 20 + (WIDTH - 40) // 2], 0
    for cp in b["comps"]:
        if cp["kind"] == "pad" or (diff and cp["ref"] not in new_p):
            continue
        s = f"{cp['ref']} {cp['label'].splitlines()[0]}: " + ", ".join(by_ref[cp["ref"]])
        chunks = [s[i:i + 95] for i in range(0, len(s), 95)] if cp["ref"] != "U1" else [s[i:i + 190] for i in range(0, len(s), 190)]
        for ch in chunks:
            text(20, y, ch, 10.5, "#333"); y += 15
    H_svg = y + 30
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{H_svg}" viewBox="0 0 {WIDTH} {H_svg}" '
           f'font-family="Segoe UI, Arial, sans-serif"><rect width="{WIDTH}" height="{H_svg}" fill="#fff"/>' + "".join(out) + "</svg>")
    f = DEV / f"perfboard-{k}{'-rework' if diff else ''}.svg"
    f.write_text(svg, encoding="utf-8")
    edge = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if edge.exists():
        png = f.with_suffix(".png")
        subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={2 if diff else 1}",
                        f"--window-size={WIDTH},{H_svg}", f"--screenshot={png}", f.resolve().as_uri()], capture_output=True, timeout=90)


def write_txt(k, b, pins, wires, bridges):
    L = [f"Board {b['title']} - soldering list (generated by gen_perfboards.py). Holes = (column,row), component side.", ""]
    L.append("HOLE      PART.PIN                 NET")
    for (c, r, net, ref, lab) in sorted(pins, key=lambda p: (p[1], p[0])):
        L.append(f"({c:2d},{r:2d})  {ref + '.' + lab.splitlines()[0]:24s} {net or '-'}")
    L += ["", "SOLDER BRIDGES (neighbouring pads)"]
    for net, a, z in bridges:
        L.append(f"  {net:12s} ({a[0]},{a[1]}) {a[3]} - ({z[0]},{z[1]}) {z[3]}")
    L += ["", "WIRES (solder side, insulated; corner points in half-hole steps)"]
    for net, a, z, path in sorted(wires, key=lambda w: w[0]):
        L.append(f"  {net:12s} ({a[0]},{a[1]}) {a[3]} -> ({z[0]},{z[1]}) {z[3]}   length ~{(len(path) - 1) * bd.PITCH / 2:.0f} mm")
    jump = sorted({p[2] for p in pins if p[2] in JUMPER_NETS})
    if jump:
        L += ["", "AFTER THE CLICK TEST: " + ", ".join(jump) + " - one insulated wire each, ULN output -> header pad that clicked"]
    (DEV / f"perfboard-{k}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    SPOTS.update(spacer_spots())
    probs = bd.check()
    all_pins = {}
    results = {}
    for k, b in bd.BOARDS.items():
        pins, wires, bridges, p, crossings = route_board(k, b)
        all_pins[k] = pins
        results[k] = (pins, wires, bridges, crossings)
        probs += p
    probs += check_netlist(all_pins)
    for k, (pins, wires, bridges, crossings) in results.items():
        draw(k, bd.BOARDS[k], pins, wires, bridges, crossings)
        if bd.BOARDS[k].get("_diff"):
            draw(k, bd.BOARDS[k], pins, wires, bridges, crossings, diff=bd.BOARDS[k]["_diff"])
        write_txt(k, bd.BOARDS[k], pins, wires, bridges)
        print(f"{k}: {len(pins)} pins, {len(wires)} wires, {len(bridges)} bridges, {crossings} crossings")
    if probs:
        raise SystemExit("PERFBOARD ERRORS:\n  " + "\n  ".join(probs))
    print("perfboards ok: every schematic pin placed, every net connected")
