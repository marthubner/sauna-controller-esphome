"""Shared display data and placement for both cover sizes.

Coordinates as in backplate.py: X width (0 = left plate edge, from the front), Y height (0 = bottom
plate edge), Z distance from the wall. M = measured, D = datasheet/online, P = photo, A = assumption.
The VISIBLE SCREEN is centred horizontally on the plate/cover; the board may sit off-centre.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import backplate as bp
from backplate import b, cyl

WALL = 2.0
CLEAR = 2.0                       # air gap between parts and the display back
SCREW_D = 3.4                     # original Ø3 screw from below into the boss
TOP_T = bp.RIDGE_H
BACK_PARTS = 3.5                  # components on the WHOLE display back (ESP module, USB-C, SD slot) - keep-out
MIN_CHIN5 = 17.3                  # 5": free height under the board: VEML7700 16.4 + VL53L0X offset + clearances (fbr1 boards)
TOP5_FRAME = None                 # 5": frame above the screen; None = as slim as the backplate allows (~17 mm)
CHIN7 = 20.0                      # 7": chin below the plate holds only the sensor pocket (14 mm boards + clearance)

DISPLAYS = {
    "5": dict(name='5" Guition JC8048W550 (IPS)', w=137.0, h=84.0, t=7.0, conn=5.0,     # D outline, M t/conn
              hole_dx=128.3, hole_dy=74.0, act_w=110.3, act_h=68.0, act_dx=0.0, act_dy=2.0,  # M holes; M screen edges 9/9 mm from L/R hole centres, 1/5 mm from top/bottom
              glass_w=120.84, glass_h=75.94, glass_dy=-2.0,  # M glass; centred on the screen horizontally, border 2 mm top / 6 mm bottom
              ribbon=(-21.0, 1.0, -5.5, 0.5),         # M photo: touch FPC at the bottom edge, right end (x from glass right, y from glass bottom)
              conn_rect=(109.0, 137.0, 0.0, 84.0)),   # M photo: headers on the back-left edge = right edge seen from the front (board-relative x0,x1,y0,y1)
    "7": dict(name='7" Sunton ESP32-8048S070 (TN)', w=181.0, h=108.0, t=7.0, conn=5.0,  # D outline (181x108), A t/conn
              hole_dx=174.6, hole_dy=101.0, act_w=156.6, act_h=88.0, act_dx=-1.0, act_dy=2.5,  # M holes + visible screen (edges 8/10 mm from L/R hole centres, 4/9 mm from top/bottom)
              conn_rect=(24.0, 108.0, 82.0, 108.0), extra_depth=6.0),   # 6.0 (was 4.0, 2026-12-22): display ESP32 can MEASURED 3.0 mm sits over the ZMPT transformer -> ~1 mm air   # +4 mm so modules clear the parts on the board back  # photo: header row P2-P6 along the top, left half seen from the front
}


def layout(v):
    d = DISPLAYS[v]
    # the VISIBLE SCREEN is centred on the plate/cover horizontally (the board may be off-centre)
    x0 = bp.W / 2 - d["w"] / 2 - d.get("act_dx", 0.0)
    half = max(bp.W / 2 + WALL, bp.W / 2 - (x0 - WALL - 1), (x0 + d["w"] + WALL + 1) - bp.W / 2)
    X0, X1 = bp.W / 2 - half, bp.W / 2 + half          # symmetric around the screen centre
    side = X1 - (bp.W / 2 + d["act_w"] / 2 + 0.5)       # frame width left/right of the window
    win_h = d["act_h"] + 1.0
    if v == "5":
        # the frame must also leave >= MIN_CHIN5 mm under the board for the sensor boards -> widen if needed
        need = MIN_CHIN5 + (d["h"] / 2 + d.get("act_dy", 0.0) - win_h / 2) + 0.3 + 1.6 + WALL
        bot = max(side, need)                            # bottom frame: the sensor row decides, not the sides
        # equal frame on all four sides: window bottom = cover bottom + side frame (screen sits lower)
        Y0 = -WALL
        wy0 = Y0 + bot
        cy = wy0 + win_h / 2                            # screen centre
        y0 = cy - d.get("act_dy", 0.0) - d["h"] / 2
        # top: slimmer than the sides (TOP5_FRAME); never below the closed skin over the backplate hook
        ytop = max(bp.H + 1.8, cy + win_h / 2 + (TOP5_FRAME if TOP5_FRAME is not None else 0.0))
    else:
        y1 = bp.H - TOP_T - 0.5
        y0 = y1 - d["h"]                                # 7": board fills the plate height ...
        Y0 = -WALL - CHIN7                              # ... so the cover grows downwards for the sensor chin
        ytop = None                                     # 7": top band computed in cover_7 (equal to the sides)
        bot = None
    y1 = y0 + d["h"]
    # tallest old part under the board footprint (+ connector strip)
    under = 0.0
    for n, (px0, px1, py0, py1, pz0, ph, _) in bp.PARTS.items():
        if px1 > x0 and px0 < x0 + d["w"] and py1 > y0 and py0 < y1:
            under = max(under, pz0 + ph)
    cx0, cx1, cy0, cy1 = d["conn_rect"]
    under_c = 0.0
    for n, (px0, px1, py0, py1, pz0, ph, _) in bp.PARTS.items():
        if px1 > x0 + cx0 and px0 < x0 + cx1 and py1 > y0 + cy0 and py0 < y0 + cy1:
            under_c = max(under_c, pz0 + ph)
    zback = max(under + CLEAR + BACK_PARTS, under_c + CLEAR + d["conn"]) + d.get("extra_depth", 0.0)
    zf = zback + d["t"]                               # glass front = inner face of the front wall
    depth = zf + WALL
    Y1 = bp.H
    return dict(d=d, x0=x0, y0=y0, zback=zback, zf=zf, depth=depth, X0=X0, X1=X1, Y0=Y0, Y1=Y1, under=under,
                side=side, bot=bot, ytop=ytop)


# Sensor boards - MEASURED and print-tested in the fbr1 room unit (fbr1-replacement/room-unit/case/enclosure.py, Rev 1.8).
# All geometry relative to the sensor chip = window centre, front view (x right, y up), in the fbr1 orientation
# (rot 0); a cover places each board with (window x, window y, rot in 90 deg steps).
#   c: board centre, pins: (x, y, hole D, boss) - printed pin D = hole - 0.3, glued / heat-staked at the back,
#   posts: D2.5 support posts in free board areas, clr: pocket clearance per side (VL53 +0.35 after the test print).
SENSOR_BOARDS = {
    "VL53L0X": dict(w=10.4, h=12.8, c=(2.4, 2.35), clr=0.35, chip=(4.45, 2.4, 1.0),       # GY-VL53L0X 12.8 x 10.4, pins on top
                    pins=[(5.0, -1.5, 3.0, False)], posts=[(-1.4, 3.75), (6.1, 4.25)], side_walls=True),
    "VEML7700": dict(w=16.4, h=16.4, c=(0.45, -0.2), clr=0.2, chip=(3.5, 6.6, 0.85),      # 3-5 V board, pins on top, 2 holes below
                     pins=[(5.95, -5.8, 2.6, True), (-5.5, -5.8, 2.6, True)], posts=[(-6.75, 6.6)], side_walls=False),
    # LaskaKit SHT40 v2.1: only the snapped-off sensor TAB, stepped: narrow sensor end 5.09 x 8.70, pad end 6.86 wide,
    # 14.95 long, chip 1.4 mm from the tip (tip towards +x at rot 0). Rests on 0.6 mm ledges along the narrow end.
    "SHT40": dict(w=14.95, h=6.86, c=(1.4 - 14.95 / 2, 0.0), clr=0.15, chip=(1.5, 1.5, 0.5),
                  pins=[], posts=[], side_walls=False, tab=dict(tip=1.4, nw=5.09, nl=8.70, ww=6.86)),
}
PCB_T = 1.6
FRONT_W = 1.2                     # front wall thinned to 1.2 mm in front of every board (fbr1)
RELIEF = 1.5                      # room for the parts on the sensor side (board front face 2.7 mm behind the outer face)
SHT_BACK = 0.5                    # SHT40 tab 0.5 mm further back -> 2.0 mm air gap in front of the chip
WIN_W, WIN_H = 5.4, 2.6           # pill window, long axis horizontal (VL53L0X 4.45 mm + cone) - same for VL53 and VEML
PIN_EXTRA = 0.8                   # pin length behind the board (glue / heat-stake)
GUIDE_T = 1.2                     # locating walls


def _r(x, y, rot):
    return {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[rot % 360]


def _rect(wx, wy, rot, cx, cy, w, h, grow=0.0):
    """Rotated rectangle (relative centre cx,cy, size w x h) -> absolute (x0, x1, y0, y1)."""
    x, y = _r(cx, cy, rot)
    if rot % 180:
        w, h = h, w
    return (wx + x - w / 2 - grow, wx + x + w / 2 + grow, wy + y - h / 2 - grow, wy + y + h / 2 + grow)


def board_z(name, D):
    """(back face, front face) of the board for a front wall whose OUTER face is at z = D."""
    zf = D - FRONT_W - RELIEF - (SHT_BACK if name == "SHT40" else 0.0)
    return zf - PCB_T, zf


def board_box(name, wx, wy, rot, D):
    sb = SENSOR_BOARDS[name]
    x0, x1, y0, y1 = _rect(wx, wy, rot, *sb["c"], sb["w"], sb["h"])
    zb, zf = board_z(name, D)
    return (x0, x1, y0, y1, zb, zf + sb["chip"][2])


def sensor_extent(name, rot):
    """Board + clearance, relative to the window: (x0, x1, y0, y1)."""
    sb = SENSOR_BOARDS[name]
    return _rect(0, 0, rot, *sb["c"], sb["w"], sb["h"], sb["clr"])


def sensor_mount(c, name, wx, wy, rot, D, window=True):
    """Cut / add everything one board needs in the cover: thinned front wall, pill window, pins, posts, guides."""
    import trimesh
    sb = SENSOR_BOARDS[name]
    zb, zf = board_z(name, D)
    zin = D - FRONT_W                                      # inner face of the thinned front wall
    x0, x1, y0, y1 = _rect(wx, wy, rot, *sb["c"], sb["w"], sb["h"], sb["clr"])
    c = c.difference(b(x0, x1, y0, y1, zf - 10.0, zin))    # relief / thinned wall over the whole board
    if window:
        r = WIN_H / 2
        pill = trimesh.boolean.union([b(wx - WIN_W / 2 + r, wx + WIN_W / 2 - r, wy - r, wy + r, zin - 1, D + 1),
                                      cyl(wx - WIN_W / 2 + r, wy, zin - 1, D + 1, WIN_H),
                                      cyl(wx + WIN_W / 2 - r, wy, zin - 1, D + 1, WIN_H)], engine="manifold")
        c = c.difference(pill)
    add = []
    for (px, py, hd, boss) in sb["pins"]:
        x, y = _r(px, py, rot)
        add.append(cyl(wx + x, wy + y, zb - PIN_EXTRA, zin + 0.05, hd - 0.3))
        if boss:
            add.append(cyl(wx + x, wy + y, zf, zin + 0.05, hd + 2.0))
    for (px, py) in sb["posts"]:
        x, y = _r(px, py, rot)
        add.append(cyl(wx + x, wy + y, zf, zin + 0.05, 2.5))
    if sb["side_walls"]:                                   # locating walls left / right of the board (board frame)
        for sx in (-1, 1):
            gx0, gx1, gy0, gy1 = _rect(wx, wy, rot, sb["c"][0] + sx * (sb["w"] / 2 + sb["clr"] + GUIDE_T / 2), sb["c"][1],
                                       GUIDE_T, sb["h"] + 2 * sb["clr"])
            add.append(b(gx0, gx1, gy0, gy1, zb, zin + 0.05))
    if "tab" in sb:                                        # SHT40: ledges along the narrow end + guides at the pad end
        t = sb["tab"]
        wl = sb["w"] - t["nl"]
        for sy in (-1, 1):
            lx0, lx1, ly0, ly1 = _rect(wx, wy, rot, t["tip"] - t["nl"] / 2, sy * (t["nw"] / 2 - 0.5), t["nl"], 1.0)   # >= 2 lines (0.4 nozzle)
            add.append(b(lx0, lx1, ly0, ly1, zf, zin + 0.05))
            gx0, gx1, gy0, gy1 = _rect(wx, wy, rot, t["tip"] - t["nl"] - wl / 2, sy * (t["ww"] / 2 + sb["clr"] + 0.5), wl, 1.0)
            add.append(b(gx0, gx1, gy0, gy1, zb, zin + 0.05))
    if add:
        c = trimesh.boolean.union([c] + add, engine="manifold")
    return c


def press_points(name, wx, wy, rot):
    """Where the cassette presses the board from behind: (x, y, bore D or 0) - tubes over the pins, pads at the posts."""
    sb = SENSOR_BOARDS[name]
    pts = []
    for (px, py, hd, _bo) in sb["pins"]:
        x, y = _r(px, py, rot)
        pts.append((wx + x, wy + y, hd + 0.6))
    for (px, py) in sb["posts"]:
        x, y = _r(px, py, rot)
        pts.append((wx + x, wy + y, 0.0))
    if "tab" in sb:
        x, y = _r(sb["tab"]["tip"] - 4.0, 0.0, rot)
        pts.append((wx + x, wy + y, 0.0))
    return pts


def row_y(names_rots, lo, hi):
    """Window line y that centres the union of the boards (with clearance) between lo and hi."""
    e = [sensor_extent(n, r) for n, r in names_rots]
    y0, y1 = min(v[2] for v in e), max(v[3] for v in e)
    if y1 - y0 > hi - lo + 1e-6:
        raise ValueError(f"sensor row needs {y1 - y0:.2f} mm, chin has {hi - lo:.2f} mm")
    return (lo + hi) / 2 - (y0 + y1) / 2


def cassette(sensors, sides, py, pocket_z, D, divider_x, thick=2.5, notches=(), wire_x=None):
    """Sensor cassette: plate closing the chin pocket from behind + press pads on each board's back (tubes over the
    pins). 2 x M2 into the inserts in the pocket side walls; one open wire SLOT per compartment from the display-side edge
    (wires with plugs just lay in, no threading; hot-glue the SHT40 one).
    Prints plate-down. sensors = {name: (window x, window y, rot)}."""
    import trimesh
    pcy = (py[0] + py[1]) / 2
    x0, x1 = sides[0] - 3.5, sides[1] + 3.5
    z0 = pocket_z - thick
    plate = b(x0, x1, py[0] + 0.4, py[1] - 0.4, 0, thick)
    parts = []
    bores = []
    for n, (wx, wy, rot) in sensors.items():
        top = board_z(n, D)[0] - 0.1 - z0                  # pads stop 0.1 mm behind the board
        for (px, py_, bore) in press_points(n, wx, wy, rot):
            parts.append(cyl(px, py_, thick - 0.01, top, max(5.0, bore + 2.0)))    # tube wall >= 1 mm
            if bore:
                bores.append((px, py_, bore, top))
    pads = trimesh.boolean.union(parts, engine="manifold").intersection(        # pads stay inside the pocket
        b(x0, x1, py[0] + 0.3, py[1] - 0.3, 0, 100))
    h = trimesh.boolean.union([plate, pads], engine="manifold")
    for x in sides:
        h = h.difference(cyl(x, pcy, -1, thick + 1, 2.4))
    for (px, py_, bore, top) in bores:
        h = h.difference(cyl(px, py_, top - PIN_EXTRA - 0.5, top + 1, bore))
    for wxh in (wire_x or ((sides[0] + divider_x) / 2, (divider_x + sides[1]) / 2)):
        h = h.difference(b(wxh - 2.75, wxh + 2.75, py[1] - 5.0, py[1] + 1, -1, thick + 1))   # open slot 5.5 x 4.6
    for (nx0, nx1, ny1) in notches:                        # edge notches (x0, x1, up to y) to slide past cover features
        h = h.difference(b(nx0, nx1, py[0] - 1, ny1, -1, 100))
    h.apply_translation([0, 0, z0])
    return h


def overlap(a, c, tol=0.2):
    return all(min(a[2 * i + 1], c[2 * i + 1]) - max(a[2 * i], c[2 * i]) > tol for i in range(3))
