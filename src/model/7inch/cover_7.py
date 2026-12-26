"""v0.3 for the 7" display: printable cover + carrier frame + module layout, with collision check.

    python model/7inch/cover_7.py   -> print/cover-7.stl   (mounting parts: brackets_7.py, drawing: drawing_7.py)

Coordinates as everywhere: X width (0 = left plate edge, from the front), Y height (0 = bottom plate edge),
Z distance from the wall. Values: M measured · D datasheet · P from photo · A assumption.
"""
import sys
from pathlib import Path
import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hardware"))
import backplate as bp
import displays as cv
import boards as hb
from backplate import b, cyl

PROJ = Path(__file__).resolve().parents[3]
DEV, BUILD, PRINT = PROJ / "src" / "out", PROJ / "hardware", PROJ / "case"
for _d in (DEV, BUILD, PRINT):
    _d.mkdir(parents=True, exist_ok=True)
OUT = DEV
V = "7"
L = cv.layout(V)
D = L["d"]
WALL = 2.4                      # printable wall (was 2.0)
ZF, DEPTH, ZBACK = L["zf"], L["depth"], L["zback"]
X0, X1, Y0, Y1 = L["X0"], L["X1"], L["Y0"], L["Y1"]
DX, DY = L["x0"] + D["w"] / 2, L["y0"] + D["h"] / 2
GLASS = D["t"] - 1.6            # glass + LCD in front of the PCB tabs (A: PCB 1.6 mm)

# ------------------------------------------------------------------ modules (x0, x1, y0, y1, z0, z1)
SHELF = 2.0                     # frame shelf thickness under each module
MODULES = {
    # heater cores from the wall -> Wago 221-412 (D ~20 x 13 x 16) -> flexible silicone pigtails 2.5 mm²
    "Wago T1": (138.0, 158.0, 1.0, 14.0, 4.0, 20.5),
    "Wago T2": (138.0, 158.0, 14.5, 27.5, 4.0, 20.5),
    "Wago T3": (138.0, 158.0, 28.0, 41.0, 4.0, 20.5),
    # 3 x Talema AC1010 (D 23.8 x 23.8 x 11.1, hole Ø9.5), hole axis along X, pins up. STAGGERED: each pigtail
    # line (y = hole centre) is >= 15 mm from the other CTs, so a pigtail can only pass through its own CT.
    "CT L1 (AC1010)": (95.0, 106.1, 19.1, 42.9, 6.9, 30.7),      # pigtail T1 along y 31, left of the cable hole
    "CT L2 (AC1010)": (112.0, 123.1, 34.1, 57.9, 6.9, 30.7),     # pigtail T2 along y 46, above the hole
    "CT L3 (AC1010)": (128.0, 139.1, 48.5, 72.3, 6.9, 30.7),     # pigtail T3 along y 60.4, where the old neutral bridge was
    # ZMPT101B measured 2026-12-21: 51 x 21 x 20.5 (PCB + transformer). Lies flat on tray-zmpt against its wall,
    # flush with the tray ends, 1.6 mm past the outer edge; rests on the 2 nylon nut tops (+0.9).
    # Bench-measured top: 47 mm from the backplate front face = z 50.9. 2.1 mm under the display PCB (z 53.0);
    # it reaches into the assumed 3.5 mm "display back parts" zone -> check on the real display (clay test).
    "ZMPT101B (L1)": (150.6, 171.6, 43.0, 94.0, 29.4, 50.8),
}
MODULES.update(hb.boxes(hb.z_pcb(bp.T)))          # boards M / A / B with their tallest parts (hardware/boards.py)
COLORS = {"Wago": (240, 150, 40), "CT": (230, 230, 230), "ZMPT": (40, 120, 200), "board M": (150, 60, 60), "board A": (20, 120, 160), "board B": (40, 140, 90)}


def color(n):
    for k, c in COLORS.items():
        if n.startswith(k):
            return c
    return (150, 150, 150)


# ------------------------------------------------------------------ sensor pocket (chin)
PCX = bp.W / 2
PY0, PY1 = Y0 + WALL, -0.5                      # chin interior below the plate
PCY = (PY0 + PY1 - 1.1) / 2           # middle between the chin floor and the pocket roof (bottom at -1.6)
ROW_Y = cv.row_y([("VEML7700", 180), ("VL53L0X", 0)], PY0, PY1 - 1.6)   # window line, boards centred in the chin
SENSORS = {   # name: (window / chip x, y, rotation) - measured fbr1 boards in common/displays.py
    "VEML7700": (PCX - 14.0, ROW_Y, 180),   # turned 180 deg vs fbr1 (holes up)
    "VL53L0X": (PCX + 14.0, ROW_Y, 0),      # as fbr1: pins on top
    "SHT40": (PCX + 37.0, PY0 + 0.15 + 1.4 + 0.3, 270),   # sensor tab upright, tip (chip) down at the bottom vents
}
DIVIDER_X = PCX + 29.0                  # SHT40 compartment wall (in the cover, floor to roof, back to POCKET_Z)
POCKET_SIDES = (PCX - 46.0, PCX + 46.0)   # pocket side walls (x)
SCREW_TUBE = dict(x=bp.BOSS_X, z=bp.BOSS_HOLE_Z, d_in=3.4, sleeve_d=7.0, recess=0.0, flange_d=12.0, flange_t=1.2)   # the screw itself locates the sleeve
# Bottom fixing: M3 x 35 from below through the chin floor + a separate printed SLEEVE (floor -> old boss) = a solid
# column under the screw; the sleeve goes in after the sensor cassette (a fixed tube would block the cassette).
GAP_UP = 0.3                                  # cover may rise 0.3 mm before it bears on the plate (= top groove gap)
SLEEVE_LEN = (-GAP_UP) - (Y0 + WALL - SCREW_TUBE["recess"])
BOTTOM_RIBS = [(12.0, 16.0), (144.0, 148.0)]  # full-depth ribs whose tops bear on the backplate's bottom edge


def old_boxes():
    o = {n: (x0, x1, y0, y1, z0, z0 + h) for n, (x0, x1, y0, y1, z0, h, _) in bp.PARTS.items()}
    p = bp.PCB
    o["SA-M3 PCB"] = (p["x0"], p["x1"], p["y0"], p["y1"], p["z0"], bp.PZ)
    o["lid screw boss"] = (bp.BOSS_X - bp.BOSS_W / 2, bp.BOSS_X + bp.BOSS_W / 2, 0, bp.BOSS_H, bp.T, bp.BOSS_TOP)
    return o


def free_xy(x, y, r=3.5, ztop=99.0, own=None):
    """True if a frame post at (x, y) up to ztop clears old parts, other modules, plate holes and the cable hole."""
    for n, (a0, a1, b0, b1, z0, z1) in MODULES.items():
        if n != own and z0 - SHELF < ztop - 0.5 and a0 - r < x < a1 + r and b0 - r < y < b1 + r:
            return False
    for n, (a0, a1, b0, b1, z0, z1) in old_boxes().items():
        if a0 - r < x < a1 + r and b0 - r < y < b1 + r:
            return False
    for hx, hy, hd in [(bp.CABLE["x"], bp.CABLE["y"], bp.CABLE["d"]), (bp.HOLE_BL["x"], bp.HOLE_BL["y"], bp.HOLE_BL["d"]),
                       (bp.SLOT["x"], bp.SLOT["y"], bp.SLOT["l"])]:
        if (x - hx) ** 2 + (y - hy) ** 2 < (hd / 2 + r + 1) ** 2:
            return False
    return 0 + r < x < bp.W - r and 0 + r < y < bp.H - bp.RIDGE_H - r


TOP_SKIN = 1.8                  # closed skin above the ridge groove (the groove must not cut through the top)
POCKET_Z = 22.0                 # back edge of the sensor pocket walls; the cassette closes it from behind
CASSETTE_T = 2.5
# equal frame around the screen: the top band matches the side frame (the sides cannot shrink - board width)
WIN_X1 = DX + D.get("act_dx", 0.0) + D["act_w"] / 2 + 0.5
WIN_Y1 = DY + D.get("act_dy", 0.0) + D["act_h"] / 2 + 0.5
SIDE_FRAME = X1 - WIN_X1
YTOP = max(Y1 + TOP_SKIN, WIN_Y1 + SIDE_FRAME)          # outer top of the cover


FRONT_CHAMFER = 0.6            # 45° chamfer on the front outline + display window: no elephant's foot lip (front on the bed)


def _frustum(x0, x1, y0, y1, z0, z1, grow):
    """Convex block whose rectangle grows by `grow` from z0 to z1 (chamfers)."""
    import numpy as np
    pts = [(x, y, z0) for x in (x0, x1) for y in (y0, y1)] + \
          [(x, y, z1) for x in (x0 - grow, x1 + grow) for y in (y0 - grow, y1 + grow)]
    return trimesh.convex.convex_hull(np.array(pts))


def _teardrop_y(x, z, y0, y1, d, apex=+1):
    """Round tube / bore along Y with ONE 45° point (teardrop) toward z * apex. The cover prints front-down
    (print 'up' = -z here): a solid tube needs its point at +z (underside), a bore at -z (ceiling)."""
    s = d                                                  # square of side d turned 45°: flats tangent to the circle
    sq = b(-s / 2, s / 2, y0, y1, -s / 2, s / 2)
    sq.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 4, [0, 1, 0]))
    zt = d / 2 / 2 ** 0.5                                  # tangent points of the 45° flats: keep only the point beyond them
    sq = sq.intersection(b(-d, d, y0 - 1, y1 + 1, zt, d) if apex > 0 else b(-d, d, y0 - 1, y1 + 1, -d, -zt))
    sq.apply_translation([x, 0, z])
    return trimesh.boolean.union([cyl(x, z, y0, y1, d, axis="y"), sq], engine="manifold")


def cover():
    C = FRONT_CHAMFER
    pts = [(x, y, DEPTH) for x in (X0 + C, X1 - C) for y in (Y0 + C, YTOP - C)] + \
          [(x, y, z) for x in (X0, X1) for y in (Y0, YTOP) for z in (0.0, DEPTH - C)]
    outer = trimesh.convex.convex_hull(np.array(pts))          # box with a 45° chamfer round the front face
    c = outer.difference(b(X0 + WALL, X1 - WALL, Y0 + WALL, Y1 - bp.RIDGE_H, -1, ZF))
    if YTOP - WALL > Y1 + TOP_SKIN + 0.5:          # hollow band above the hook/skin, open to the wall side
        c = c.difference(b(X0 + WALL, X1 - WALL, Y1 + TOP_SKIN, YTOP - WALL, -1, ZF))
    c = c.difference(b(0, bp.W, 0, bp.H - bp.RIDGE_H, -1, bp.T + 0.3))                 # open back over the plate
    rz0 = bp.T - bp.RIDGE_T
    # groove for the room-side ridge, cut from the inside only (closed top skin); the wall-side part of the
    # top wall (z < rz0) is the hook lip that catches behind the ridge
    c = c.difference(b(0, bp.W + 0.3, bp.H - bp.RIDGE_H - 0.2, bp.H + 0.3, rz0 - 0.2, bp.T + 0.3))
    # display window + bosses with M3 heat-set inserts (Ø4.2 x 5) - screws from behind through the PCB tabs
    WX, WY = DX + D.get("act_dx", 0.0), DY + D.get("act_dy", 0.0)          # visible screen is off-centre (M)
    c = c.difference(b(WX - D["act_w"] / 2 - 0.5, WX + D["act_w"] / 2 + 0.5, WY - D["act_h"] / 2 - 0.5, WY + D["act_h"] / 2 + 0.5, ZF - 1, DEPTH + 1))
    c = c.difference(_frustum(WX - D["act_w"] / 2 - 0.5, WX + D["act_w"] / 2 + 0.5, WY - D["act_h"] / 2 - 0.5,
                              WY + D["act_h"] / 2 + 0.5, DEPTH - FRONT_CHAMFER, DEPTH + 1.0, FRONT_CHAMFER + 1.0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx, hy = DX + sx * D["hole_dx"] / 2, DY + sy * D["hole_dy"] / 2
            c = c.union(cyl(hx, hy, ZF - GLASS, ZF + 0.1, 8.0))
            # a boss that (nearly) touches an inner wall is fused to it with a web: no line contact (non-manifold)
            iy0, iy1, ix0, ix1 = Y0 + WALL, Y1 - bp.RIDGE_H, X0 + WALL, X1 - WALL
            if hy + 4.0 > iy1 - 1.5:
                c = c.union(b(hx - 4.0, hx + 4.0, hy, iy1 + 0.5, ZF - GLASS, ZF + 0.1))
            if hy - 4.0 < iy0 + 1.5:
                c = c.union(b(hx - 4.0, hx + 4.0, iy0 - 0.5, hy, ZF - GLASS, ZF + 0.1))
            if hx + 4.0 > ix1 - 1.5:
                c = c.union(b(hx, ix1 + 0.5, hy - 4.0, hy + 4.0, ZF - GLASS, ZF + 0.1))
            if hx - 4.0 < ix0 + 1.5:
                c = c.union(b(ix0 - 0.5, hx, hy - 4.0, hy + 4.0, ZF - GLASS, ZF + 0.1))
            c = c.difference(cyl(hx, hy, ZF - GLASS - 0.1, ZF - GLASS + 5.0, 4.2))
    # chin: sensor pocket = side walls + roof, OPEN TO THE BACK. The sensor cassette (sensor_cassette())
    # carries the boards, slides in from behind and closes the pocket; 2 x M2 into inserts in the side walls.
    pcy = (PY0 + PY1) / 2
    for x in POCKET_SIDES:
        c = c.union(b(x - 0.8, x + 0.8, Y0 + WALL - 0.1, 0.0, POCKET_Z, ZF + 0.1))         # side walls
        c = c.union(cyl(x, pcy, POCKET_Z, POCKET_Z + 7.0, 6.0))                              # insert boss
        c = c.difference(cyl(x, pcy, POCKET_Z - 0.1, POCKET_Z + 4.3, 3.0))                   # M2x4x3.2 heat-set insert (OD 3.2 -> hole 3.0)
        c = c.difference(cyl(x, pcy, POCKET_Z + 4.0, POCKET_Z + 6.5, 2.2))                   # M2x8 tip: 8 - 2.5 plate = 5.5 deep, 1 mm spare
    c = c.union(b(POCKET_SIDES[0] - 0.8, POCKET_SIDES[1] + 0.8, -1.6, 0.0, POCKET_Z, ZF + 0.1))   # roof under the display
    # sealed SHT40 compartment: divider wall from the floor to the roof and from the front wall back to POCKET_Z
    c = c.union(b(DIVIDER_X - 0.8, DIVIDER_X + 0.8, Y0 + WALL - 0.1, 0.0, POCKET_Z, ZF + 0.1))
    # sensor mounts as in the fbr1 room unit: thinned 1.2 mm wall, pill windows, pins / posts / SHT40 ledges
    for n, (wx, wy, rot) in SENSORS.items():
        c = cv.sensor_mount(c, n, wx, wy, rot, DEPTH, window=(n != "SHT40"))
    gap0 = cv.board_z("SHT40", DEPTH)[1]
    sht_x = SENSORS["SHT40"][0]
    # vents MIRROR-SYMMETRIC about the cover centre: the SHT40 set (pitch 5.5, clear of its ledges at +-2 mm) and its mirror image
    sht_set = [sht_x - 5.5, sht_x, sht_x + 5.5]
    vent_x = sorted(sht_set + [2 * PCX - x for x in sht_set])
    assert all(abs((a - PCX) + (b2 - PCX)) < 1e-9 for a, b2 in zip(vent_x, reversed(vent_x)))
    for xc in vent_x:
        if True:
            x = xc - 0.7
            c = c.difference(b(x, x + 1.4, pcy - 5, pcy + 5, ZF - 1, DEPTH + 1))
            c = c.difference(b(x, x + 1.4, Y0 - 1, Y0 + WALL + 0.5, gap0 - 6.0, DEPTH - 1.2))   # bottom: into the air gap
    # screw tube from the chin floor up to the original boss (M3 x 35)
    # bottom fixing: ribs under the plate's bottom edge (the screw pulls the cover up against them), screw hole,
    # recess that locates the sleeve on the inside of the floor
    for (rx0, rx1) in BOTTOM_RIBS:
        c = c.union(b(rx0, rx1, Y0 + WALL - 0.1, -GAP_UP, 0.3, ZF + 0.1))
    t = SCREW_TUBE
    c = c.difference(cyl(t["x"], t["z"], Y0 - 1, Y0 + WALL + 0.1, t["d_in"], axis="y"))
    # cable exit for the door / sensor cables: none needed (they come through the wall hole)
    return c


def sensor_cassette():
    """Closing plate + press pads on the board backs (fbr1-measured boards); slides in from behind, 2 x M2."""
    return cv.cassette(SENSORS, POCKET_SIDES, (PY0, PY1 - 1.6), POCKET_Z, DEPTH, DIVIDER_X,
                       wire_x=(POCKET_SIDES[0] + 5.5, POCKET_SIDES[1] - 5.5))   # slots at both ends, next to the side walls: cables follow the walls


def screw_sleeve():
    """Printed column between the chin floor and the old lid-screw boss (prints standing). M3 x 35 runs through it."""
    t = SCREW_TUBE
    s = trimesh.boolean.union([cyl(0, 0, 0, SLEEVE_LEN, t["sleeve_d"]), cyl(0, 0, 0, t["flange_t"], t["flange_d"])],
                              engine="manifold")                          # flange: sits on the floor, good bed contact
    return s.difference(cyl(0, 0, -1, SLEEVE_LEN + 1, t["d_in"] + 0.2))


def overlap(a, c, tol=0.2):
    return all(min(a[2 * i + 1], c[2 * i + 1]) - max(a[2 * i], c[2 * i]) > tol for i in range(3))


def collisions():
    old = old_boxes()
    new = dict(MODULES)
    new["display"] = (L["x0"], L["x0"] + D["w"], L["y0"], L["y0"] + D["h"], ZBACK, ZF)
    cx0, cx1, cy0, cy1 = D["conn_rect"]
    new["display connectors"] = (L["x0"] + cx0, L["x0"] + cx1, L["y0"] + cy0, L["y0"] + cy1, ZBACK - D["conn"], ZBACK)
    new["display back parts"] = (L["x0"], L["x0"] + D["w"], L["y0"], L["y0"] + D["h"], ZBACK - cv.BACK_PARTS, ZBACK)
    for n, (wx, wy, rot) in SENSORS.items():
        new[n] = cv.board_box(n, wx, wy, rot, DEPTH)
    hits = []
    names = list(new)
    for i, n in enumerate(names):
        for m, o in old.items():
            if overlap(new[n], o):
                hits.append((n, m))
        for k in names[i + 1:]:
            if {n, k} <= {"display", "display connectors", "display back parts"}:
                continue
            if overlap(new[n], new[k]):
                hits.append((n, k))
    return hits


if __name__ == "__main__":
    hits = collisions()
    cov = cover()
    print(f"frame around the screen: sides {SIDE_FRAME:.1f} mm, top {YTOP - WIN_Y1:.1f} mm")
    print(f"cover {X1 - X0:.0f} x {YTOP - Y0:.0f} x {DEPTH:.0f} mm · display holes {D['hole_dx']} x {D['hole_dy']}")
    print("collisions:", hits if hits else "none")
    print(f"cover watertight {cov.is_watertight}  (mounting parts: brackets_7.py)")
    cov.export(PRINT / "cover-7.stl")
    cas = sensor_cassette()
    print(f"sensor cassette bodies={len(cas.split(only_watertight=False))} watertight={cas.is_watertight} "
          f"size={cas.extents[0]:.0f}x{cas.extents[1]:.0f}x{cas.extents[2]:.0f} mm (fbr1-measured boards)")
    (OUT / "print").mkdir(exist_ok=True)
    cas.export(PRINT / "sensor-cassette.stl")
    sl = screw_sleeve()
    sl.export(PRINT / "screw-sleeve.stl")
    print(f"screw sleeve D{SCREW_TUBE['sleeve_d']} x {SLEEVE_LEN:.1f} mm (floor recess -> old boss), M3 x 35 through it")
