"""Printable mounting parts for the 7" build (replaces the old one-piece "frame").

Principle (everything prints flat, no supports):
  * M3 hex spacers (nylon on the mains side) stand on the old backplate, fixed from behind with
    countersunk M3 screws (the backplate comes off the wall anyway). Spacer lengths are standard.
  * Flat printed TRAYS sit on the spacers (M3 screw from the front into the spacer). A tray is a flat
    plate plus purely vertical features (pins, walls, pockets) -> printable plate-side down.
  * The Wago holder and the 3 CT holders (staggered) lie directly on the backplate (2 countersunk M3 each from behind).

    python model/7inch/brackets_7.py  -> print/*.stl + checks (one body each, collisions)
"""
import sys
from pathlib import Path
import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hardware"))
import backplate as bp
from backplate import b, cyl
import cover_7 as m

PROJ = Path(__file__).resolve().parents[3]
DEV, BUILD, PRINT = PROJ / "src" / "out", PROJ / "hardware", PROJ / "case"
for _d in (DEV, BUILD, PRINT):
    _d.mkdir(parents=True, exist_ok=True)
OUT = PRINT
OUT.mkdir(parents=True, exist_ok=True)
T = bp.T                          # backplate front face (z)
TRAY = 3.0                        # tray thickness
SP_D = 6.4                        # M3 hex spacer across corners (5.5 AF)
HOLE_M3 = 3.4
PIN_D, PIN_HOLE = 6.5, 2.5        # board stand-off pins: THROUGH hole Ø2.5 = pilot for ST2.9 self-tapping screws
PIN_D_NUT = 9.0                   # board M: nylon M3 screw + nylon nut captive in a hex pocket from below
NUT_AF, NUT_H = 5.8, 2.5          # M3 nut 5.5 AF x 2.4 + clearance
HOLDER_T = 4.0                    # screw tab thickness of the holders (nut pocket from the top, 1.5 mm floor)


def hexprism(x, y, z0, z1, af=NUT_AF, flats_x=False):
    """Hex nut pocket from z0 to z1; flats face ±Y (default) or ±X (flats_x: narrow in X)."""
    import math
    h = trimesh.creation.cylinder(radius=af / 2 / math.cos(math.pi / 6), height=z1 - z0, sections=6)
    if flats_x:
        h.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 6, [0, 0, 1]))
    h.apply_translation([x, y, (z0 + z1) / 2])
    return h


def m3_from_behind(h, sx, sy, top, flats_x=False):
    """M3 countersunk screw from behind the backplate (plate countersunk at the back) through the part,
    nut in a hex pocket that opens to the top -> prints without supports. Screw M3 x 8 (plate 3.9 + floor 1.5 + nut)."""
    h = h.difference(cyl(sx, sy, -1, top + 1, HOLE_M3))
    return h.difference(hexprism(sx, sy, top - NUT_H, top + 1, flats_x=flats_x))

# spacer (x, y, length) per tray - positions checked against old parts, holes, other parts
import boards as hb
TRAYS = {"tray-zmpt": dict(rect=(149.0, 170.0, 43.0, 94.0), sp=20, spacers=[(154.0, 79.0), (154.0, 86.0)],
                           pins=[(152.0, 47.0, 0.0)], walls=[(149.0, 150.6, 43.0, 94.0, 18.0)], boss=2.5, nylon=True, fix="stud")}
EXTEND = {"B": 3.0}                           # tray reaches 3 mm past the board's right edge (B: its 2 spacers)
for _k, _b in hb.BOARDS.items():
    _w, _h = hb.size(_b)
    _x0, _y0 = _b["x0"], _b["y0"]
    _rects = [(_x0 + u0, _x0 + u1 + (EXTEND.get(_k, 0.0) if abs(u1 - _w) < 1e-6 else 0.0), _y0 + v0, _y0 + v1)
              for (u0, u1, v0, v1) in hb.rects(_b)]
    TRAYS[f"tray-{_k}"] = dict(rect=(min(r[0] for r in _rects), max(r[1] for r in _rects), _y0, _y0 + _h), rects=_rects,
                               sp=_b["sp"], t=_b["t"], walls=[],
                               pins=[(_x0 + hb.U(c), _y0 + hb.U(r), _b["pin"]) for c, r in _b.get("mounts", [])],
                               rests=[(_x0 + hb.U(c), _y0 + hb.U(r), _b["pin"]) for c, r in hb.rests(_b)],
                               board=[(_x0 + u0, _x0 + u1, _y0 + v0, _y0 + v1) for (u0, u1, v0, v1) in hb.rects(_b)],
                               frame=_k != "M",                  # A / B: open frame (room for solder-side wires, CT pins)
                               bars_x={"B": [35.0, 56.5, 77.0]}.get(_k, []),   # B: bars over the 3 relay tops (foam)
                               nylon=_b.get("nylon", False),
                               fix="stud" if _b.get("nylon") else "csk",    # nylon M-F: stud screws into the tray / brass F-F: csk screw flush
                               tie=(_x0 + hb.U(_b["tie"][0]) - 1.27, _x0 + hb.U(_b["tie"][1]) + 1.27, _y0 + hb.U(_b["tie"][2]))
                               if _b.get("tie") else None,
                               ribs=False,                       # B rests on the relay tops instead (0.9 mm foam pad)
                               spacers=list(hb.SPACER_AT[_k]))   # one source: hardware/boards.py


def spacer_free(x, y, z_top, own):
    """Spacer column from the plate up to z_top must clear old parts, holes, other modules/holders."""
    r = SP_D / 2 + 0.6
    for n, (a0, a1, b0, b1, z0, z1) in m.old_boxes().items():
        if a0 - r < x < a1 + r and b0 - r < y < b1 + r:
            return f"old part {n}"
    for hx, hy, hd in [(bp.CABLE["x"], bp.CABLE["y"], bp.CABLE["d"]), (bp.HOLE_BL["x"], bp.HOLE_BL["y"], bp.HOLE_BL["d"]),
                       (bp.SLOT["x"], bp.SLOT["y"], bp.SLOT["l"])]:
        if (x - hx) ** 2 + (y - hy) ** 2 < (hd / 2 + r) ** 2:
            return "plate hole"
    for n, (a0, a1, b0, b1, z0, z1) in m.MODULES.items():
        if z0 < z_top and a0 - r < x < a1 + r and b0 - r < y < b1 + r:
            return f"module {n}"
    for n, box in HOLDER_BOXES.items():
        if box[4] < z_top and box[0] - r < x < box[1] + r and box[2] - r < y < box[3] + r:
            return f"holder {n}"
    for n, t in TRAYS.items():                                 # other trays below this spacer's top
        if n != own:
            for tb in tray_boxes(t):
                if tb[4] < z_top and tb[0] - r < x < tb[1] + r and tb[2] - r < y < tb[3] + r:
                    return f"tray {n}"
    if not (r < x < bp.W - r and r < y < bp.H - bp.RIDGE_H - r):
        return "off the plate"
    return None


# ------------------------------------------------------------------ holders lying on the backplate
WAGO = (137.0, 159.0, 0.5, 40.8)          # ends before the N bridge (former PE bar, y 41)
WAGO_EARS = [(130.6, 137.5, 0.3, 7.5), (137.0, 147.5, 40.3, 46.6)]   # bottom-left (clear of the cable hole), top (below CT L3)
WAGO_SCREWS = [(134.2, 3.9), (142.0, 43.5)]    # 2 mm ears, nut ON TOP (no room for a pocket) -> M3 x 10 countersunk
RIB = 2.0
# one holder per CT: (rect incl. ribs, screw tab, 2 screw positions) - tabs point away from the hole / other CTs
SNAP_IN, SNAP_T = 0.8, 1.2    # CT retention: both end walls run up past the CT and end in a 0.8 mm snap lip over its top
CTH = {}
for _k, _tab in ((1, "bottom"), (2, "top"), (3, "right")):
    a0, a1, b0, b1, *_ = m.MODULES[f"CT L{_k} (AC1010)"]
    r = (a0 - 0.3 - RIB, a1 + 0.3 + RIB, b0 - 1.6, b1 + 1.6)     # end stops 1.3 mm (>= 3 lines)
    TW = 7.6                                                 # tab: nut pocket (5.8 AF) + 0.9 mm walls
    if _tab == "bottom":
        t = (r[0], r[1], r[2] - TW, r[2]); sc = [(r[0] + 4.0, r[2] - TW / 2), (r[1] - 4.0, r[2] - TW / 2)]
    elif _tab == "top":
        t = (r[0], r[1], r[3], r[3] + TW); sc = [(r[0] + 4.0, r[3] + TW / 2), (r[1] - 4.0, r[3] + TW / 2)]
    else:
        t = (r[1], r[1] + TW, r[2] + 1.0, r[3] - 1.0); sc = [(r[1] + TW / 2, r[2] + 5.5), (r[1] + TW / 2, r[3] - 5.5)]
    CTH[_k] = dict(rect=r, tab=t, screws=sc, flats_x=_tab == "right")
HOLDER_BOXES = {"wago-holder": (*WAGO, T, T + 9.0), **{f"wago-holder ear {i}": (*e, T, T + 2.0 + 2.4) for i, e in enumerate(WAGO_EARS)}}   # + nut
for _k, _h in CTH.items():
    HOLDER_BOXES[f"ct-holder-L{_k}"] = (*_h["rect"], T, m.MODULES["CT L1 (AC1010)"][5] + SNAP_T + 0.2)
    HOLDER_BOXES[f"ct-holder-L{_k} tab"] = (*_h["tab"], T, T + HOLDER_T)


def wago_holder():
    x0, x1, y0, y1 = WAGO
    base = b(x0, x1, y0, y1, 0, 2.0)
    parts = [base]
    for (wn, (a0, a1, b0, b1, z0, z1)) in [(n, v) for n, v in m.MODULES.items() if n.startswith("Wago")]:
        # low walls left/right of each Wago (snug pocket, 0.3 mm clearance), 7 mm high
        parts.append(b(a0 - 1.8, a0 - 0.3, b0, b1, 0, 7.0))
        parts.append(b(a1 + 0.3, a1 + 1.8, b0, b1, 0, 7.0))
    for i, (ex0, ex1, ey0, ey1) in enumerate(WAGO_EARS):    # screw ears outside the Wago footprint
        parts.append(b(ex0, ex1, ey0, ey1, 0, 2.0))
    h = trimesh.boolean.union(parts, engine="manifold")
    for i, (sx, sy) in enumerate(WAGO_SCREWS):
        h = h.difference(cyl(sx, sy, -1, 3, HOLE_M3))
    h.apply_translation([0, 0, T])
    return h


def ct_holder(k):
    """CT stands on its edge (pins up, away from the wall) between two ribs. The two end walls (Y) rise past the CT and
    end in snap lips: push the CT in, the walls flex out 0.8 mm and the lips click over its top edges."""
    h_ = CTH[k]
    x0, x1, y0, y1 = h_["rect"]
    a0, a1, b0, b1, z0, z1 = m.MODULES[f"CT L{k} (AC1010)"]
    parts = [b(x0, x1, y0, y1, 0, 3.0), b(*h_["tab"], 0, HOLDER_T),
             b(x0, a0 - 0.3, y0, y1, 0, 15.0), b(a1 + 0.3, x1, y0, y1, 0, 15.0),      # ribs
             b(a0 - 0.3, a1 + 0.3, y0, b0 - 0.3, 0, 7.0), b(a0 - 0.3, a1 + 0.3, b1 + 0.3, y1, 0, 7.0)]   # end stops
    ctop = z1 - T + 0.2                                          # CT top above the holder bottom (+0.2 play)
    for (wy0, wy1, sgn) in ((y0, b0 - 0.3, 1), (b1 + 0.3, y1, -1)):
        parts.append(b(a0 - 0.3, a1 + 0.3, wy0, wy1, 0, ctop + SNAP_T))           # flexing end wall
        e = wy1 if sgn > 0 else wy0                                              # inner face of the wall
        lip = trimesh.convex.convex_hull(np.array([[x, y, z] for x in (a0 - 0.3, a1 + 0.3)
                                                    for (y, z) in ((e - sgn * 0.01, ctop), (e + sgn * SNAP_IN, ctop),
                                                                   (e + sgn * 0.3, ctop + SNAP_T), (e - sgn * 0.01, ctop + SNAP_T))]))
        parts.append(lip)                                                        # flat underside, lead-in slope on top
    h = trimesh.boolean.union(parts, engine="manifold")
    yc, zc = (b0 + b1) / 2, (z0 + z1) / 2 - T
    h = h.difference(b(x0 - 1, x1 + 1, yc - 5.5, yc + 5.5, zc - 6.0, 16.0))        # pigtail passes the ribs
    for (sx, sy) in h_["screws"]:
        h = m3_from_behind(h, sx, sy, HOLDER_T, flats_x=h_["flats_x"])
    h.apply_translation([0, 0, T])
    return h


ROUND = 1.5           # tray outline = board outline, corners rounded R1.5; a pin too close to the edge gets an ear
FRAME_IN = 2.5        # frame reaches 2.5 mm under the board edge (only the edge row of holes sits above it)
REST_D = 3.0          # support post under a free corner hole


def tray_outline(t):
    from shapely.geometry import box as sbox
    from shapely.ops import unary_union
    from shapely.geometry import Point
    rs = t.get("rects") or [t["rect"]]
    o = unary_union([sbox(r[0], r[2], r[1], r[3]) for r in rs]).buffer(-ROUND, join_style="mitre").buffer(ROUND, quad_segs=8)
    ears = [Point(px, py).buffer(PIN_D / 2 + 0.6, quad_segs=16) for (px, py, _h) in t["pins"]]
    o = unary_union([o] + ears)
    return o.buffer(1.5, quad_segs=8).buffer(-1.5, quad_segs=8)            # fillet where an ear meets the edge


def extrude(poly, h):
    """Clean manifold prism from a shapely polygon (manifold3d - no zero-area faces, survives STL export)."""
    from manifold3d import CrossSection, FillRule
    rings = [list(poly.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in poly.interiors]
    mf = CrossSection(rings, FillRule.EvenOdd).extrude(h)
    mm = mf.to_mesh()
    return trimesh.Trimesh(vertices=mm.vert_properties[:, :3], faces=mm.tri_verts, process=True)


def ct_pin_zones():
    """Footprint of each CT's pins (up, centred on the hole line) + soldered leads: keep tray plates away."""
    from shapely.geometry import box as sbox
    out = []
    for k in (1, 2, 3):
        a0, a1, b0, b1, *_ = m.MODULES[f"CT L{k} (AC1010)"]
        out.append(sbox(a0, (b0 + b1) / 2 - 6, a1, (b0 + b1) / 2 + 6))
    return out


def tray_plan(t):
    """2D plan of the tray plate (shapely)."""
    from shapely.geometry import box as sbox, Point, LineString
    from shapely.ops import unary_union, nearest_points
    outer = tray_outline(t)
    if t.get("frame"):
        board = unary_union([sbox(r[0], r[2], r[1], r[3]) for r in t["board"]])
        solid = outer.difference(board.buffer(-FRAME_IN, join_style="mitre"))
        ring = outer.exterior
        keep = []
        for (sx, sy) in t["spacers"]:
            keep.append(Point(sx, sy).buffer(5.5))
            bx0, by0, bx1, by1 = outer.bounds                  # straight bar to the closest edge that misses the CT pins
            opts = sorted([(sx - bx0, (bx0, sy)), (bx1 - sx, (bx1, sy)), (sy - by0, (sx, by0)), (by1 - sy, (sx, by1))])
            for _d, end in opts:
                bar = LineString([(sx, sy), end]).buffer(3.0)
                if not any(bar.intersects(zn) for zn in ct_pin_zones()):
                    break
            keep.append(bar)
        for (px, py, _h) in t["pins"]:
            keep.append(Point(px, py).buffer(4.2))
        for (px, py, _h) in t.get("rests", []):
            keep.append(Point(px, py).buffer(2.5))
        y0, y1 = outer.bounds[1], outer.bounds[3]
        for bx in t.get("bars_x", []):
            keep.append(sbox(bx - 3.0, y0, bx + 3.0, y1))
        solid = unary_union([solid] + keep).intersection(outer)
        solid = solid.difference(unary_union([zn.buffer(0.5) for zn in ct_pin_zones()]))   # open above the CT pins
    else:
        solid = outer
    import shapely
    solid = solid.buffer(0.1, quad_segs=4).buffer(-0.1, quad_segs=4).simplify(0.05)
    return shapely.set_precision(solid, 0.01)                 # no sub-0.01 mm edges: the STL stays one clean solid


def tray(name, t):
    """Flat printed tray: rounded outline around the board, open frame (A / B) with bosses and bars at the
    spacers, screw pins (stand-off + self-tapper) at the board's mount holes, support posts at free corners."""
    from shapely.geometry import box as sbox, Point, LineString
    from shapely.ops import unary_union, nearest_points
    z0 = T + t["sp"] + t.get("boss", 0.0)              # tray bottom = top of the spacer (+ optional boss)
    TRAY = t.get("t", 3.0)
    solid = tray_plan(t)
    polys = [pg for pg in (list(solid.geoms) if solid.geom_type == "MultiPolygon" else [solid]) if pg.area > 1.0]
    parts = [extrude(pg, TRAY) for pg in polys]
    pin_d = PIN_D_NUT if t.get("nylon") else PIN_D
    for (px, py, ph) in t["pins"]:
        if ph > 0:
            parts.append(cyl(px, py, TRAY - 0.01, TRAY + ph, pin_d))
    for (px, py, ph) in t.get("rests", []):
        if ph > 0:
            parts.append(cyl(px, py, TRAY - 0.01, TRAY + ph, REST_D))
    for (wx0, wx1, wy0, wy1, wh) in t["walls"]:
        if wh > 0:
            parts.append(b(wx0, wx1, wy0, wy1, TRAY - 0.01, TRAY + wh))   # partition wall
    h = trimesh.boolean.union(parts, engine="manifold") if len(parts) > 1 else parts[0]
    if t.get("tie"):                                                       # slot for the cable tie round IRM / board / tray
        tx0, tx1, ty = t["tie"]
        h = h.difference(b(tx0, tx1, ty - 1.6, ty + 1.6, -1, TRAY + 1))
    for (sx, sy) in t["spacers"]:
        if t.get("fix") == "stud":                                         # nylon M-F: stud through, nylon nut on top
            h = h.difference(cyl(sx, sy, -5, TRAY + 1, HOLE_M3))
            h = h.difference(hexprism(sx, sy, TRAY - 1.5, TRAY + 1))       # nut 1.5 mm sunk (0.9 proud), stud cut to ~4 mm
        else:
            if t.get("fix") == "csk":                                      # countersunk M3 from the top, flush (board above)
                r, R, zt = HOLE_M3 / 2, 3.5, TRAY + 0.3                    # 90° sink, Ø6.4 at the top face
                prof = [[0, -5], [r, -5], [r, zt - (R - r)], [R, zt], [0, zt]]
                sink = trimesh.creation.revolve(prof, sections=48)          # hole + sink in ONE solid: no slivers
                sink.apply_translation([sx, sy, 0])
                h = h.difference(sink)
            else:
                h = h.difference(cyl(sx, sy, -5, TRAY + 1, HOLE_M3))
    for (px, py, ph) in t["pins"]:
        if t.get("nylon") and ph > 0:                                      # nylon M3 x 6 from the top, nut from below
            h = h.difference(cyl(px, py, -1, TRAY + ph + 1, HOLE_M3))
            zc = TRAY + ph - 2.0                                           # pocket ceiling (M3x6 still reaches)
            h = h.difference(hexprism(px, py, -1, zc))
            # stepped ceiling ("bridge trick"): each layer bridges onto solid edges, the hole is never in mid-air
            h = h.difference(b(px - HOLE_M3 / 2, px + HOLE_M3 / 2, py - NUT_AF / 2, py + NUT_AF / 2, zc - 0.01, zc + 0.2))
            h = h.difference(b(px - HOLE_M3 / 2, px + HOLE_M3 / 2, py - HOLE_M3 / 2, py + HOLE_M3 / 2, zc + 0.19, zc + 0.4))
        else:                                                              # ST2.9 self-tapper, real through hole
            h = h.difference(cyl(px, py, -1, TRAY + ph + 1, PIN_HOLE))
    h.apply_translation([0, 0, z0])
    return h


def place_spacers():
    """Move every blocked spacer to the nearest free point under its tray (grid search, 0.5 mm)."""
    moved = []
    for n, t in TRAYS.items():
        x0, x1, y0, y1 = t["rect"]
        z_top = T + t["sp"]
        new = []
        for (sx, sy) in t["spacers"]:
            if not spacer_free(sx, sy, z_top, n):
                new.append((sx, sy)); continue
            best = None
            for ix in range(int((x1 - x0 - 8) / 0.5) + 1):
                for iy in range(int((y1 - y0 - 8) / 0.5) + 1):
                    cx, cy = x0 + 4 + ix * 0.5, y0 + 4 + iy * 0.5
                    inside = any(bx0 + 3.5 <= cx <= bx1 - 3.5 and by0 + 3.5 <= cy <= by1 - 3.5 for bx0, bx1, by0, by1, *_ in tray_boxes(t))
                    if inside and spacer_free(cx, cy, z_top, n) is None and all((cx - a) ** 2 + (cy - c) ** 2 > 100 for a, c in new):
                        d2 = (cx - sx) ** 2 + (cy - sy) ** 2
                        if best is None or d2 < best[0]:
                            best = (d2, cx, cy)
            if best:
                new.append((best[1], best[2])); moved.append(f"{n}: ({sx}, {sy}) -> ({best[1]}, {best[2]})")
            else:
                new.append((sx, sy)); moved.append(f"{n}: ({sx}, {sy}) NO FREE SPOT")
        t["spacers"] = new
    return moved


def tray_box(t):
    x0, x1, y0, y1 = t["rect"]
    z0 = T + t["sp"] + t.get("boss", 0.0)
    return (x0, x1, y0, y1, z0, z0 + t.get("t", TRAY))            # bosses under the spacers are checked with the spacers


def tray_boxes(t):
    """Tray as boxes for collision checks (two for an L-shaped tray)."""
    x0, x1, y0, y1, z0, z1 = tray_box(t)
    if not t.get("rects"):
        return [(x0, x1, y0, y1, z0, z1)]
    ears = [(px - PIN_D / 2 - 0.6, px + PIN_D / 2 + 0.6, py - PIN_D / 2 - 0.6, py + PIN_D / 2 + 0.6, z0, z1) for (px, py, ph) in t["pins"]]
    return [(rx0, rx1, ry0, ry1, z0, z1) for rx0, rx1, ry0, ry1 in t["rects"]] + ears


def check():
    problems = []
    for n, t in TRAYS.items():                                  # tray plates vs old parts / foreign modules
        for tb in tray_boxes(t):
            for on, ob in m.old_boxes().items():
                if m.overlap(tb, ob):
                    problems.append(f"{n}: tray hits old part {on}")
            for mn, mb in m.MODULES.items():
                if m.overlap(tb, mb):
                    problems.append(f"{n}: tray hits module {mn}")
    from shapely.geometry import box as sbox
    for k, zone in enumerate(ct_pin_zones(), 1):               # CT pins (up, ~4 mm + lead) need an opening above them
        z1 = m.MODULES[f"CT L{k} (AC1010)"][5]
        for n, t in TRAYS.items():
            if tray_box(t)[4] < z1 + 8 and tray_plan(t).intersection(zone).area > 1.0:
                problems.append(f"{n}: tray plate above the pins of CT L{k}")
    for n, t in TRAYS.items():                                  # support posts / pins never over a spacer screw
        for (px, py, _h) in t.get("rests", []) + t["pins"]:
            for (sx, sy) in t["spacers"]:
                if (px - sx) ** 2 + (py - sy) ** 2 < hb.REST_CLEAR ** 2:
                    problems.append(f"{n}: post/pin at ({px:.1f}, {py:.1f}) sits over the spacer screw at ({sx}, {sy})")
    for n, t in TRAYS.items():
        z_top = T + t["sp"]
        for (sx, sy) in t["spacers"]:
            why = spacer_free(sx, sy, z_top, n)
            if why:
                problems.append(f"{n}: spacer at ({sx}, {sy}) hits {why}")
    return problems


if __name__ == "__main__":
    for line in place_spacers():
        print("spacer moved:", line)
    parts = {**{f"ct-holder-L{k}": ct_holder(k) for k in CTH}}
    for n, t in TRAYS.items():
        parts[n] = tray(n, t)
    for n, p in parts.items():
        bodies = len(p.split(only_watertight=False))
        print(f"{n:16s} bodies={bodies} watertight={p.is_watertight} size="
              f"{p.extents[0]:.0f}x{p.extents[1]:.0f}x{p.extents[2]:.0f} mm")
        p.export(OUT / f"{n}.stl")
    w = cyl(0, 0, 0, 2.5, 8.0).difference(cyl(0, 0, -1, 4, HOLE_M3))      # 2.5 mm washer under the ZMPT tray (x2)
    w.export(OUT / "washer-2.5mm-x2.stl")
    print("washer-2.5mm-x2   bodies=1 (print 2) - lifts the ZMPT tray clear of the N bridge (former PE bar)")
    probs = check()
    print("spacer check:", probs if probs else "all spacers free")
    need = {}
    for n, t in TRAYS.items():                                  # sum per length (several trays share a length)
        k = f"M3 x {t['sp']} mm" + (" nylon" if t.get("nylon") else "") + (" PRINTED tube (print/)" if t.get("printed") else "")
        need[k] = need.get(k, 0) + len(t["spacers"])
    print("spacers needed:", need)
