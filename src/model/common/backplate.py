"""Existing SaunaTop wall box: backplate + rough internals (reference model, v0.1).

Coordinates (mm): X = width, 0 at the left edge seen from the front.
                  Y = height, 0 at the bottom edge.
                  Z = distance from the wall, 0 = back of the plate (wall surface).

Sources: hand measurements (2026-11-21, measured values marked M),
photo estimates (marked P, about ±2 mm; heights ±3 mm). Edit the values here and re-run:
    python model/common/backplate.py
Outputs: src/out/backplate.stl, internals.stl, box-reference.glb (+ drawings from backplate_drawing.py).
"""
from pathlib import Path
import numpy as np
import trimesh
from trimesh.creation import box, cylinder

OUT = Path(__file__).resolve().parents[2] / "out"
OUT.mkdir(exist_ok=True)

# ------------------------------------------------------------------ backplate (M)
W = 160.45          # M plate width
H = 110.92          # M plate height, measured over the top ridge
T = 3.9             # M plate thickness
RIDGE_T = 1.8       # M ridge ("hrana") thickness, along the top edge
RIDGE_H = 1.7       # M ridge stands this much above the rest of the top edge
RIDGE_AT_BACK = False # M ridge on the ROOM side; the lid hooks in behind it (wall-side step) with a counter lip

# lid screw boss on the bottom edge (M position, P size)
BOSS_X = W / 2      # M lid screw hole is in the middle of the bottom edge (80.23)
BOSS_HOLE_Z = 9.0   # M hole axis 9 mm from the wall
BOSS_HOLE_D = 3.0   # M
BOSS_W, BOSS_H, BOSS_TOP = 11.0, 8.0, 13.0  # P width (X), height (Y), front face at Z

# white plastic clamp holding the SA-M3 board's right edge, upper part (M: right end 84.72 from
# the left plate edge; 160.45 = 84.72 + 75.73 was measured in two steps, caliper too short)
CLAMP = dict(x1=84.72, w=4.0, y0=72.0, y1=H - 1.7, h=14.0)   # x1 M, rest P

# wall fixing (P)
SLOT = dict(x=148.7, y=94.0, l=9.5, w=5.0)   # top right, horizontal slot
HOLE_BL = dict(x=12.4, y=14.6, d=5.0)        # bottom left
CABLE = dict(x=122.0, y=18.0, d=25.0)        # cable entry from the wall, bottom right

# ------------------------------------------------------------------ internals (P)
# Photo positions of parts on the board are scaled about the photo centre: raised parts sit
# closer to the camera and look larger. Factor from the clamp: 84.72 measured vs 90.6 in the photo.
PHOTO_K, PHOTO_C = 84.72 / 90.6, (72.0, 64.0)
PCB_GAP = 4.5       # P board front face ~10 mm from the wall (side photo, scaled on the 42 mm transformer)
TALLEST = 42.0      # M top of the tallest part (transformer), measured from the wall-side face of the plate
PCB = dict(x0=0.0, x1=88.0, y0=25.0, y1=H - 0.5, z0=T + PCB_GAP, t=1.6)
PZ = PCB["z0"] + PCB["t"]                                                # PCB top surface

# name: (x0, x1, y0, y1, z0, height, colour)
PARTS = {
    "transformer EI30 (HAHN BV EI 306)": (22, 55, 80, 108, PZ, TALLEST - PZ, (40, 40, 40)),  # top M
    "relay L3 (M25, 16 A)":              (26, 39, 40, 69, PZ, 28 - PZ, (235, 230, 215)),
    "relay L2":                          (49, 62, 40, 69, PZ, 28 - PZ, (235, 230, 215)),
    "relay L1":                          (71, 84, 40, 69, PZ, 28 - PZ, (235, 230, 215)),
    "light relay":                       (14, 25, 49, 71, PZ, 21 - PZ, (230, 120, 60)),
    "fuse holders":                      (0, 12, 59, 109, PZ, 22 - PZ, (30, 30, 30)),
    "X2 capacitor":                      (0, 9, 39, 56, PZ, 21 - PZ, (120, 120, 120)),
    "electrolytic + bridge":             (69, 80, 70, 94, PZ, 30 - PZ, (40, 60, 140)),
    "ribbon header 2x8 + IDC plug":      (80, 88, 66, 87, PZ, 30 - PZ, (180, 180, 180)),
    "terminals 08-15 (T3 L3 T2 L2 T1 L1)": (21, 87, 23, 38, PZ, 30 - PZ, (200, 200, 200)),
    "terminal 1-3 (supply / light)":     (0, 17, 25, 38, PZ, 25 - PZ, (200, 200, 200)),
    "N bridge (former PE bar)":          (149, 160, 41, 73, T, 22, (190, 150, 80)),   # old neutral bridge removed; PE now joined behind the wall
}


def _photo_fix(x0, x1, y0, y1):
    k, (cx, cy) = PHOTO_K, PHOTO_C
    return (cx + (x0 - cx) * k, cx + (x1 - cx) * k, cy + (y0 - cy) * k, cy + (y1 - cy) * k)


# board-mounted parts: photo-scale correction, then clip to the plate
for _n, (_x0, _x1, _y0, _y1, _z0, _h, _c) in list(PARTS.items()):
    if _z0 == PZ:
        _x0, _x1, _y0, _y1 = _photo_fix(_x0, _x1, _y0, _y1)
        PARTS[_n] = (max(_x0, 0.0), _x1, _y0, min(_y1, H - 2), _z0, _h, _c)
_px0, _px1, _py0, _py1 = _photo_fix(PCB["x0"], PCB["x1"], PCB["y0"], PCB["y1"])
PCB.update(x0=max(_px0, 0.0), x1=CLAMP["x1"] - 1.5, y0=_py0, y1=H - 2.5)   # right edge sits in the clamp
PARTS["board clamp (white, M right end)"] = (CLAMP["x1"] - CLAMP["w"], CLAMP["x1"], CLAMP["y0"],
                                             CLAMP["y1"], T, CLAMP["h"], (245, 245, 240))

LID = dict(depth=45.0)   # M existing lid outside depth incl. plate (box 160 x 110 x 45)


def b(x0, x1, y0, y1, z0, z1):
    m = box(extents=[x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m


def cyl(x, y, z0, z1, d, axis="z"):
    c = cylinder(radius=d / 2, height=z1 - z0, sections=48)
    if axis == "y":   # cylinder along Y, from y=z0 to y=z1, centre (x, ?, y→z)
        c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        c.apply_translation([x, (z0 + z1) / 2, y])
    else:
        c.apply_translation([x, y, (z0 + z1) / 2])
    return c


def backplate():
    top_main = H - RIDGE_H
    plate = b(0, W, 0, top_main, 0, T)
    rz0, rz1 = (0, RIDGE_T) if RIDGE_AT_BACK else (T - RIDGE_T, T)
    plate = plate.union(b(0, W, top_main - 0.01, H, rz0, rz1))
    boss = b(BOSS_X - BOSS_W / 2, BOSS_X + BOSS_W / 2, 0, BOSS_H, T - 0.01, BOSS_TOP)
    plate = plate.union(boss)
    cut = [
        cyl(BOSS_X, BOSS_HOLE_Z, -1, BOSS_H - 1.5, BOSS_HOLE_D, axis="y"),   # blind hole from below
        cyl(HOLE_BL["x"], HOLE_BL["y"], -1, T + 1, HOLE_BL["d"]),
        cyl(CABLE["x"], CABLE["y"], -1, T + 1, CABLE["d"]),
        b(SLOT["x"] - (SLOT["l"] - SLOT["w"]) / 2, SLOT["x"] + (SLOT["l"] - SLOT["w"]) / 2,
          SLOT["y"] - SLOT["w"] / 2, SLOT["y"] + SLOT["w"] / 2, -1, T + 1),
        cyl(SLOT["x"] - (SLOT["l"] - SLOT["w"]) / 2, SLOT["y"], -1, T + 1, SLOT["w"]),
        cyl(SLOT["x"] + (SLOT["l"] - SLOT["w"]) / 2, SLOT["y"], -1, T + 1, SLOT["w"]),
    ]
    for c in cut:
        plate = plate.difference(c)
    return plate


def internals():
    meshes = []
    pcb = b(PCB["x0"], PCB["x1"], PCB["y0"], PCB["y1"], PCB["z0"], PZ)
    pcb.visual.face_colors = (30, 110, 60, 255)
    meshes.append(("SA-M3 PCB", pcb))
    for name, (x0, x1, y0, y1, z0, h, col) in PARTS.items():
        m = b(x0, x1, y0, y1, z0, z0 + h)
        m.visual.face_colors = (*col, 255)
        meshes.append((name, m))
    return meshes


if __name__ == "__main__":
    plate = backplate()
    plate.visual.face_colors = (225, 222, 210, 255)
    plate.export(OUT / "backplate.stl")
    parts = internals()
    trimesh.util.concatenate([m for _, m in parts]).export(OUT / "internals.stl")
    scene = trimesh.Scene()
    scene.add_geometry(plate, node_name="backplate")
    for n, m in parts:
        scene.add_geometry(m, node_name=n)
    scene.export(OUT / "box-reference.glb")
    top = max(z0 + h for (_, _, _, _, z0, h, _) in PARTS.values())
    print(f"plate watertight: {plate.is_watertight}, volume {plate.volume / 1000:.1f} cm3")
    print(f"tallest internal part: {top:.1f} mm from the wall (lid depth {LID['depth']} mm)")
