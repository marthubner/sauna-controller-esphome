# Door magnet holder: NdFeB disc Ø10 x 5 mm sealed INSIDE the print (pause at height, drop the magnet in, resume).
#
#   python src/model/door_magnet_holder.py   -> print/door-magnet-holder.stl + src/model/out/door-magnet-holder.png
#
# Use (see build/door-reed-mount.png): glued with high-temp silicone on the ROOM-side face of the glass door,
# latch side, low (~25 cm above the floor). The FRONT face goes flush with the glass edge and faces the reed
# in the frame; the magnet stands on its rim, axis pointing at the reed.
#
# Print orientation = as modelled: FRONT face on the bed (it is the face towards the frame, so the wall between
# magnet and reed is only the bottom layers), the glue foot stands up as a vertical plate. No supports.
#   x  along the door height        y  away from the glass (y = 0 is the glue face)        z  print height
import pathlib

import manifold3d as mf
import numpy as np
import trimesh

HERE = pathlib.Path(__file__).parent
STL = HERE.parents[1] / "case" / "door-magnet-holder.stl"
PNG = HERE / "out" / "door-magnet-holder.png"

LAYER = 0.2
MAG_D, MAG_H = 10.0, 5.0          # Dratek NdFeB disc
CAV_D = MAG_D + 0.4               # print clearance (holes come out undersize)
FRONT = 0.8                       # wall between magnet and frame (4 layers, 2 perimeters wide elsewhere)
CAV_H = MAG_H + 0.2               # 0.2 mm headroom so the nozzle never touches the magnet
ROOF = 1.2                        # 6 layers over the magnet
WALL = 1.2                        # side walls around the magnet
FOOT_T = 2.0                      # glue foot thickness (against the glass)
FOOT_H = 22.0                     # glue foot length along the glass (away from the glass edge)
R = 2.0                           # outer corner radius

W = CAV_D + 2 * 1.8               # 14.0  (along the door height)
CY = WALL + CAV_D / 2             # magnet centre: 6.4 mm from the glass face
D = CY + CAV_D / 2 + WALL         # 12.8  (away from the glass)
H = FRONT + CAV_H + ROOF          # 7.2   body height (= depth along the glass edge)
PAUSE_Z = FRONT + CAV_H           # pause BEFORE the first layer that starts at this height
assert abs(PAUSE_Z / LAYER - round(PAUSE_Z / LAYER)) < 1e-6


def rounded_rect(w, d, r, sharp_y0=True):
    """Rectangle 0..w x 0..d, outer corners rounded; the two corners at y = 0 stay square (they meet the foot)."""
    pts = []
    for cx, cy, a0 in ((w - r, d - r, 0), (r, d - r, 90)):
        for a in np.linspace(a0, a0 + 90, 9):
            pts.append((cx + r * np.cos(np.radians(a)), cy + r * np.sin(np.radians(a))))
    pts += [(0, 0), (w, 0)] if sharp_y0 else []
    return mf.CrossSection([pts])


def model():
    body = mf.Manifold.extrude(rounded_rect(W, D, R), H)
    foot = mf.Manifold.cube([W, FOOT_T, FOOT_H])
    # 45° chamfer on the foot's outer top edge (leaves a 0.8 mm flat on top = 2 perimeters)
    c = FOOT_T - 0.8
    tri = mf.CrossSection([[(FOOT_T + 0.01, FOOT_H - c), (FOOT_T + 0.01, FOOT_H + 0.01), (FOOT_T - c, FOOT_H + 0.01)]])
    cut = mf.Manifold.extrude(tri, W + 2).rotate([0, 90, 0]).translate([-1, 0, 0])
    part = (body + foot) - cut
    cav = mf.Manifold.cylinder(CAV_H, CAV_D / 2, CAV_D / 2, 96).translate([W / 2, CY, FRONT])
    part = part - cav
    m = part.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(m.vert_properties)[:, :3], faces=np.asarray(m.tri_verts))


def picture(mesh):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(12, 6), dpi=100)
    ax = fig.add_subplot(121, projection="3d")
    ax.add_collection3d(Poly3DCollection(mesh.vertices[mesh.faces], fc="#cfd8dc", ec="#607d8b", lw=0.15, alpha=0.9))
    mag = trimesh.creation.cylinder(radius=MAG_D / 2, height=MAG_H, sections=48)
    mag.apply_translation([W / 2, CY, FRONT + MAG_H / 2])
    ax.add_collection3d(Poly3DCollection(mag.vertices[mag.faces], fc="#9e9e9e", ec="none", alpha=0.9))
    ax.set_xlim(-2, 24); ax.set_ylim(-6, 20); ax.set_zlim(-2, 24); ax.set_box_aspect((1, 1, 1))
    ax.view_init(22, -60); ax.set_title("as printed (front face on the bed)")
    ax2 = fig.add_subplot(122); ax2.axis("off")
    ax2.text(0, 1, "\n".join([
        "Door magnet holder - PETG, 0.2 mm layers, no supports",
        f"body {W:.1f} x {D:.1f} x {H:.1f} mm, glue foot {W:.1f} x {FOOT_H:.0f} mm",
        f"magnet Ø{MAG_D:.0f} x {MAG_H:.0f} in a Ø{CAV_D:.1f} x {CAV_H:.1f} pocket",
        "",
        f"PAUSE after the layer at {PAUSE_Z:.1f} mm, before layer {int(round(PAUSE_Z / LAYER)) + 1}",
        f"(slicer slider: {PAUSE_Z + LAYER:.2f} mm = first layer over the pocket).",
        "Drop the magnet in, check it lies flat, resume.",
        "Keep steel tweezers away; the magnet jumps to the",
        "nozzle/bed screws - drop it in with a plastic stick.",
        "",
        "Mounting: FRONT (bed) face flush with the glass edge,",
        "glue foot on the ROOM-side face of the glass, latch side,",
        "low. Magnet centre is 6.4 mm from the glass face:",
        "drill the reed hole in the frame at that offset.",
    ]), va="top", fontsize=11, family="monospace", transform=ax2.transAxes)
    PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PNG, bbox_inches="tight")


if __name__ == "__main__":
    mesh = model()
    assert mesh.is_watertight and mesh.volume > 0
    STL.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(STL)
    picture(mesh)
    print(f"{STL.name}: {W:.1f} x {max(D, FOOT_T):.1f} x {FOOT_H:.1f} mm, volume {mesh.volume / 1000:.2f} cm3, "
          f"pause at Z {PAUSE_Z:.1f} mm, magnet centre {CY:.1f} mm from the glass")
