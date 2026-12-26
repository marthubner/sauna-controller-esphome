"""Dimensioned check drawing + 3D view of the backplate model.  python model/common/backplate_drawing.py"""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

sys.path.insert(0, str(Path(__file__).parent))
import backplate as bp

OUT = bp.OUT
M_COL, P_COL, A_COL = "#c0392b", "#2c6fbb", "#8e44ad"   # measured / photo estimate / assumption


def dim(ax, p0, p1, off, text, col, horiz=True, fs=9):
    (x0, y0), (x1, y1) = p0, p1
    if horiz:
        y = y0 + off
        ax.plot([x0, x0], [y0, y], color=col, lw=0.6)
        ax.plot([x1, x1], [y1, y], color=col, lw=0.6)
        ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", color=col, lw=0.8))
        ax.text((x0 + x1) / 2, y + (1.5 if off > 0 else -1.5), text, color=col, ha="center",
                va="bottom" if off > 0 else "top", fontsize=fs)
    else:
        x = x0 + off
        ax.plot([x0, x], [y0, y0], color=col, lw=0.6)
        ax.plot([x1, x], [y1, y1], color=col, lw=0.6)
        ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", color=col, lw=0.8))
        ax.text(x + (1.5 if off > 0 else -1.5), (y0 + y1) / 2, text, color=col, rotation=90,
                ha="left" if off > 0 else "right", va="center", fontsize=fs)


def front(ax):
    W, H, T = bp.W, bp.H, bp.T
    ax.add_patch(Rectangle((0, 0), W, H - bp.RIDGE_H, fc="#eeebe2", ec="k", lw=1.2))
    ax.add_patch(Rectangle((0, H - bp.RIDGE_H), W, bp.RIDGE_H, fc="#d8d3c4", ec="k", lw=0.8))
    # holes
    s = bp.SLOT
    ax.add_patch(FancyBboxPatch((s["x"] - s["l"] / 2, s["y"] - s["w"] / 2), s["l"], s["w"],
                                boxstyle=f"round,pad=0,rounding_size={s['w']/2}", fc="white", ec=P_COL))
    ax.add_patch(Circle((bp.HOLE_BL["x"], bp.HOLE_BL["y"]), bp.HOLE_BL["d"] / 2, fc="white", ec=P_COL))
    ax.add_patch(Circle((bp.CABLE["x"], bp.CABLE["y"]), bp.CABLE["d"] / 2, fc="white", ec=P_COL, ls="--"))
    ax.text(bp.CABLE["x"], bp.CABLE["y"], "cable\nentry", ha="center", va="center", fontsize=7, color=P_COL)
    # boss
    ax.add_patch(Rectangle((bp.BOSS_X - bp.BOSS_W / 2, 0), bp.BOSS_W, bp.BOSS_H, fc="#cfc9b8", ec=M_COL))
    ax.text(bp.BOSS_X, bp.BOSS_H + 1, "lid screw Ø3\nfrom below, centred", ha="center", va="bottom",
            fontsize=7, color=M_COL)
    # internals footprints
    p = bp.PCB
    ax.add_patch(Rectangle((p["x0"], p["y0"]), p["x1"] - p["x0"], p["y1"] - p["y0"],
                           fc="#2e8b57", alpha=0.18, ec="#2e8b57"))
    ax.text(44, p["y1"] - 3, "SA-M3 PCB (z %.1f)" % bp.PZ, ha="center", fontsize=7, color="#1d5e3a")
    for name, (x0, x1, y0, y1, z0, h, col) in bp.PARTS.items():
        c = tuple(v / 255 for v in col)
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=c, alpha=0.55, ec="k", lw=0.4))
        short = name.split(" (")[0]
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, f"{short}\n↑{z0 + h:.0f}", ha="center", va="center",
                fontsize=5.5, rotation=90 if (x1 - x0) < 16 else 0,
                color="white" if sum(col) < 300 else "black")
    # dimensions
    dim(ax, (0, H), (W, H), 9, "160.45 (M)", M_COL)
    cx1, cy1 = bp.CLAMP["x1"], bp.CLAMP["y1"]
    dim(ax, (0, H), (cx1, cy1), 3, "84.72 (M) to board clamp end", M_COL)
    dim(ax, (cx1, cy1), (W, H), 3, "75.73 (M) to plate edge", M_COL)
    dim(ax, (0, 0), (bp.BOSS_X, 0), -9, f"{bp.BOSS_X:.2f} = centre (lid screw, M)", M_COL)
    dim(ax, (W, 0), (W, H), 9, "110.92 (M, over ridge)", M_COL, horiz=False)
    dim(ax, (0, 0), (bp.HOLE_BL["x"], 0), -18, f"{bp.HOLE_BL['x']:.0f}", P_COL)
    dim(ax, (0, bp.HOLE_BL["y"]), (0, 0), -6, f"{bp.HOLE_BL['y']:.0f}", P_COL, horiz=False)
    dim(ax, (s["x"], s["y"]), (W, s["y"]), -6, f"{W - s["x"]:.0f}", P_COL)
    dim(ax, (W, s["y"]), (W, H), 22, f"{H - s['y']:.0f}", P_COL, horiz=False)
    ax.set_title("FRONT VIEW (from the room)  ·  ↑n = top of part, mm from the wall", fontsize=10)
    ax.set_xlim(-14, W + 34); ax.set_ylim(-34, H + 18); ax.set_aspect("equal"); ax.axis("off")


def side(ax):
    W, H, T = bp.W, bp.H, bp.T
    # section seen from the right: horizontal = Z (wall at 0), vertical = Y
    ax.axvspan(-8, 0, color="#d9b98c", alpha=0.6)
    ax.text(-4, H / 2, "WALL", rotation=90, ha="center", va="center", fontsize=8)
    top_main = H - bp.RIDGE_H
    rz0, rz1 = (0, bp.RIDGE_T) if bp.RIDGE_AT_BACK else (T - bp.RIDGE_T, T)
    ax.add_patch(Polygon([(0, 0), (T, 0), (T, top_main), (rz1, top_main), (rz1, H), (rz0, H),
                          (rz0, top_main), (0, top_main)] if bp.RIDGE_AT_BACK else
                         [(0, 0), (T, 0), (T, H), (rz0, H), (rz0, top_main), (0, top_main)],
                         fc="#eeebe2", ec="k"))
    ax.add_patch(Rectangle((T, 0), bp.BOSS_TOP - T, bp.BOSS_H, fc="#cfc9b8", ec=M_COL))
    ax.plot([bp.BOSS_HOLE_Z] * 2, [0, bp.BOSS_H - 1.5], color=M_COL, ls="--", lw=0.8)
    p = bp.PCB
    ax.add_patch(Rectangle((p["z0"], p["y0"]), p["t"], p["y1"] - p["y0"], fc="#2e8b57", ec="k", lw=0.5))
    for name, (x0, x1, y0, y1, z0, h, col) in bp.PARTS.items():
        ax.add_patch(Rectangle((z0, y0), h, y1 - y0, fc=tuple(v / 255 for v in col), alpha=0.45, ec="k", lw=0.3))
    # old lid outline
    D = bp.LID["depth"]
    ax.add_patch(Rectangle((0, 0), D, H, fill=False, ec="#999", ls=":", lw=1))
    ax.text(D - 1, H - 3, "old lid 45", ha="right", fontsize=7, color="#777")
    dim(ax, (0, H), (D, H), 8, "45 (M)", M_COL)
    dim(ax, (0, 0), (bp.BOSS_HOLE_Z, 0), -7, "9 (M)", M_COL)
    dim(ax, (0, -14), (T, -14), -1, "3.9 (M)", M_COL)
    top = max(z0 + h for (_, _, _, _, z0, h, _) in bp.PARTS.values())
    ax.plot([top, top], [0, H], color=A_COL, lw=0.8, ls="--")
    ax.text(top + 0.5, 30, f"tallest part ≈{top:.0f}\n(transformer, M)", color=A_COL, fontsize=7)
    dim(ax, (T, 60), (p["z0"], 60), 0, "", P_COL)
    ax.text(T + 1, 62, f"PCB standoff ≈{p['z0'] - T:.0f} (P)", fontsize=6.5, color=P_COL)
    ax.set_title("SIDE SECTION (from the right)", fontsize=10)
    ax.set_xlim(-10, 52); ax.set_ylim(-26, H + 18); ax.set_aspect("equal"); ax.axis("off")


def ridge(ax):
    T, RT, RH = bp.T, bp.RIDGE_T, bp.RIDGE_H
    s = 10
    pts = ([(0, -8), (T, -8), (T, 0), (RT, 0), (RT, RH), (0, RH)] if bp.RIDGE_AT_BACK
           else [(0, -8), (T, -8), (T, RH), (T - RT, RH), (T - RT, 0), (0, 0)])
    ax.add_patch(Polygon(pts, fc="#eeebe2", ec="k", lw=1.2))
    ax.axvspan(-2, 0, color="#d9b98c", alpha=0.6)
    dim(ax, (T - RT, RH), (T, RH), 1.2, "1.8 (M)", M_COL)
    dim(ax, (0, -8), (T, -8), -1.2, "3.9 (M)", M_COL)
    dim(ax, (T, 0), (T, RH), 1.5, "1.7 (M)", M_COL, horiz=False)
    ax.text(0.9, RH + 0.4, "lid hook\nlatches\nbehind", fontsize=6.5, color=M_COL, ha="center", va="bottom")
    ax.set_title("TOP EDGE DETAIL (ridge)\nwall left, room right (M)", fontsize=9, color=M_COL)
    ax.set_xlim(-3, 7.5); ax.set_ylim(-11, 4.5); ax.set_aspect("equal"); ax.axis("off")


def iso(ax):
    tris, cols = [], []
    def add(mesh, col):
        tri = mesh.vertices[mesh.faces][:, :, [0, 2, 1]].copy()
        tri[:, :, 1] *= -1          # X, -Z (depth, viewer in front), Y (height)
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        shade = 0.55 + 0.45 * np.clip(n @ np.array([-0.35, -0.75, 0.55]), 0, 1)
        tris.extend(tri)
        cols.extend([(col[0] * k, col[1] * k, col[2] * k, 1.0) for k in shade])
    import trimesh
    def fine(m, size=6.0):
        v, f = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, max_edge=size)
        return trimesh.Trimesh(v, f, process=False)
    add(fine(bp.backplate()), (0.93, 0.91, 0.85))
    for name, m0 in bp.internals():
        m = fine(m0)
        add(m, tuple(float(v) / 255 for v in m0.visual.face_colors[0][:3]))
    ax.add_collection3d(Poly3DCollection(tris, facecolors=cols, edgecolor="none"))
    ax.set_xlim(0, 160); ax.set_ylim(-100, 60); ax.set_zlim(-25, 135)
    ax.view_init(elev=24, azim=-58)
    ax.set_box_aspect((160, 160, 160)); ax.axis("off")
    ax.set_title("3D view from the front (backplate + rough internals)", fontsize=10)


if __name__ == "__main__":
    fig = plt.figure(figsize=(17, 9.5), dpi=150)
    gs = fig.add_gridspec(2, 3, width_ratios=[3.2, 1.25, 1.1], height_ratios=[1, 1])
    front(fig.add_subplot(gs[:, 0]))
    side(fig.add_subplot(gs[:, 1]))
    ridge(fig.add_subplot(gs[0, 2]))
    ax = fig.add_subplot(gs[1, 2]); ax.axis("off")
    ax.text(0, 0.95, "Legend", fontsize=10, weight="bold", va="top")
    for i, (c, t) in enumerate([(M_COL, "M = your measurement"), (P_COL, "P = from photos, ±2 mm"),
                                (A_COL, "assumption — please confirm")]):
        ax.text(0, 0.78 - i * 0.12, "■ " + t, color=c, fontsize=9, va="top")
    ax.text(0, 0.36, "Heights (↑, mm from the wall):\n• transformer 42 (M)\n• all others from the side photo,\n  scaled on the 42 mm, ±2 mm",
            fontsize=8, va="top")
    fig.suptitle("SaunaTop wall box — existing backplate, model v0.1 (check drawing)", fontsize=13, weight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "backplate-drawing.png")
    f2 = plt.figure(figsize=(9, 8), dpi=140)
    iso(f2.add_subplot(projection="3d"))
    f2.tight_layout(); f2.savefig(OUT / "backplate-3d.png")
    print("ok")
