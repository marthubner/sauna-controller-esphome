"""Drawings for the 7" cover + frame.  python model/7inch/drawing_7.py"""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
sys.path.insert(0, str(Path(__file__).parent))
import backplate as bp
import cover_7 as m
import brackets_7 as br
from backplate_drawing import dim, M_COL, A_COL

PROJ = Path(__file__).resolve().parents[3]
DEV, BUILD, PRINT = PROJ / "src" / "out", PROJ / "hardware", PROJ / "case"
for _d in (DEV, BUILD, PRINT):
    _d.mkdir(parents=True, exist_ok=True)
OUT = DEV
D_COL = "#16805a"


def rgb(c):
    return tuple(v / 255 for v in c)


def front(ax, posts):
    for n, t in br.TRAYS.items():
        for (x0, x1, y0, y1, _z0, _z1) in br.tray_boxes(t):
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#c05050", lw=1.0, ls="--"))
    for n, (x0, x1, y0, y1, z0, z1) in br.HOLDER_BOXES.items():
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#c05050", lw=1.0, ls=":"))
    L, D = m.L, m.D
    ax.add_patch(Rectangle((m.X0, m.Y0), m.X1 - m.X0, m.YTOP - m.Y0, fill=False, ec="k", lw=1.6))
    ax.add_patch(Rectangle((0, 0), bp.W, bp.H, fill=False, ec="#888", ls="--", lw=0.8))
    for n, (x0, x1, y0, y1, z0, h, col) in bp.PARTS.items():
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=rgb(col), alpha=0.15, ec="#aaa", lw=0.3))
    ax.add_patch(Rectangle((bp.CABLE["x"] - 12.5, bp.CABLE["y"] - 12.5), 25, 25, fill=False, ec="#999", ls=":"))
    ax.text(bp.CABLE["x"], bp.CABLE["y"], "wall\nhole", ha="center", va="center", fontsize=5, color="#888")
    for n, (x0, x1, y0, y1, z0, z1) in m.MODULES.items():
        c = m.color(n)
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=rgb(c), alpha=0.8, ec="k", lw=0.6))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, n.replace(" (", "\n(") + f"\nz {z0:.0f}–{z1:.0f}", ha="center", va="center",
                fontsize=4.8, color="white" if sum(c) < 380 else "black")
    for n, (wx, wy, rot) in m.SENSORS.items():
        x0, x1, y0, y1, z0, z1 = m.cv.board_box(n, wx, wy, rot, m.DEPTH)
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=(0.95, 0.8, 0.25), alpha=0.85, ec="k", lw=0.5))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, n.split(" (")[0], ha="center", va="center", fontsize=4.8)
    for (px, py, zt) in posts:
        ax.add_patch(Circle((px, py), 3.2, fc="#c05050", ec="k", lw=0.4, alpha=0.9))
        ax.text(px + 4, py, f"M3×{zt:.0f}", fontsize=5, color="#c05050", va="center")
    ax.add_patch(Rectangle((L["x0"], L["y0"]), D["w"], D["h"], fill=False, ec="#111", lw=1.4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax.add_patch(Circle((m.DX + sx * D["hole_dx"] / 2, m.DY + sy * D["hole_dy"] / 2), 2.1, fc="w", ec="k"))
    t = m.SCREW_TUBE
    ax.add_patch(Rectangle((t["x"] - 3.5, m.Y0), 7, -m.Y0 + 8, fc="none", ec="#7030a0", lw=1.0, ls="--"))
    ax.text(t["x"] + 5, m.Y0 + 4, "screw tube\nM3×35 → old boss", fontsize=5, color="#7030a0")
    dim(ax, (m.X0, m.Y1), (m.X1, m.Y1), 9, f"{m.X1 - m.X0:.0f}", D_COL)
    dim(ax, (m.X1, m.Y0), (m.X1, m.YTOP), 8, f"{m.YTOP - m.Y0:.0f}", D_COL, horiz=False)
    dim(ax, (m.DX - D["hole_dx"] / 2, L["y0"] + D["h"] + 1), (m.DX + D["hole_dx"] / 2, L["y0"] + D["h"] + 1), 4,
        f'{D["hole_dx"]} (M)', M_COL, fs=7)
    ax.set_title('FRONT (display outline only) · red dashed = printed trays, dotted = holders on the plate, dots = M3 spacers', fontsize=9)
    ax.set_xlim(m.X0 - 10, m.X1 + 20); ax.set_ylim(m.Y0 - 10, m.YTOP + 18); ax.set_aspect("equal"); ax.axis("off")


def iso(ax, meshes, title, elev=20, azim=-60, ylim=(-70, 5)):
    tris, cols = [], []
    light = np.array([-0.35, -0.75, 0.55]); light /= np.linalg.norm(light)
    for mesh, col in meshes:
        vv, ff = trimesh.remesh.subdivide_to_size(mesh.vertices, mesh.faces, max_edge=8.0)
        tri = vv[ff][:, :, [0, 2, 1]].copy(); tri[:, :, 1] *= -1
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        k = 0.55 + 0.45 * np.clip(n @ light, 0, 1)
        tris.extend(tri); cols.extend([(col[0] * s, col[1] * s, col[2] * s, 1) for s in k])
    ax.add_collection3d(Poly3DCollection(tris, facecolors=cols, edgecolor="none"))
    ax.set_xlim(m.X0 - 5, m.X1 + 5); ax.set_ylim(*ylim); ax.set_zlim(m.Y0 - 5, m.YTOP + 5)
    ax.set_box_aspect((m.X1 - m.X0 + 10, ylim[1] - ylim[0], m.YTOP - m.Y0 + 10), zoom=1.1)
    ax.view_init(elev=elev, azim=azim); ax.axis("off"); ax.set_title(title, fontsize=10)


if __name__ == "__main__":
    br.place_spacers()
    posts = [(sx, sy, t["sp"]) for t in br.TRAYS.values() for (sx, sy) in t["spacers"]]
    prints = [br.wago_holder()] + [br.ct_holder(k) for k in br.CTH] + [br.tray(n, t) for n, t in br.TRAYS.items()]
    spacers = [m.cyl(sx, sy, bp.T, bp.T + t["sp"], br.SP_D) for t in br.TRAYS.values() for (sx, sy) in t["spacers"]]
    fr = trimesh.util.concatenate(prints)
    cov = m.cover()
    old = [(x, tuple(float(c) / 255 for c in x.visual.face_colors[0][:3])) for _, x in bp.internals()]
    mods = [(m.b(*v), rgb(m.color(n))) for n, v in m.MODULES.items()]
    fig = plt.figure(figsize=(18, 11), dpi=130)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.35, 1])
    front(fig.add_subplot(gs[:, 0]), posts)
    iso(fig.add_subplot(gs[0, 1], projection="3d"), [(bp.backplate(), (0.93, 0.91, 0.85))] + old + [(fr, (0.85, 0.35, 0.3))] + [(x, (0.6, 0.6, 0.65)) for x in spacers] + mods,
        "Printed holders/trays (red), spacers (grey), modules")
    iso(fig.add_subplot(gs[1, 1], projection="3d"), [(bp.backplate(), (0.93, 0.91, 0.85)), (cov, (0.95, 0.95, 0.93))],
        "Cover (printable, 2.4 mm walls)", elev=12, azim=-35)
    fig.suptitle(f'Sauna controller v0.3 – 7" · cover {m.X1 - m.X0:.0f} × {m.YTOP - m.Y0:.0f} × {m.DEPTH:.0f} mm · collisions: '
                 f'{"none" if not m.collisions() else len(m.collisions())}', fontsize=12, weight="bold")
    fig.tight_layout(); fig.savefig(OUT / "layout-7.png")
    # back view of the cover (display bosses, sensor pocket, screw tube)
    f2 = plt.figure(figsize=(10, 7), dpi=120)
    iso(f2.add_subplot(projection="3d"), [(cov, (0.92, 0.92, 0.9))], "Cover from behind (bosses, sensor pocket, screw tube)",
        elev=10, azim=125)
    f2.tight_layout(); f2.savefig(OUT / "cover-7-back.png")
    print("ok")
