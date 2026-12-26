# 1:1 drilling template for the backplate (7" build): every new hole, plus the plate's existing holes to align on.
#   python drill_template_7.py  ->  build/drill-template-7.pdf (print at 100 % / "actual size", A4 landscape) + .png preview
import sys, contextlib, io
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "common"), str(Path(__file__).parents[2] / "hardware")]
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

with contextlib.redirect_stdout(io.StringIO()):
    import brackets_7 as br
    import backplate as bp
    br.place_spacers()

PROJ = Path(__file__).resolve().parents[3]
DEV, BUILD, PRINT = PROJ / "src" / "out", PROJ / "hardware", PROJ / "case"
for _d in (DEV, BUILD, PRINT):
    _d.mkdir(parents=True, exist_ok=True)
OUT = BUILD
HOLE = 3.4

GROUPS = [  # (tray key, label, colour, what goes in)
    ("tray-M", "M", "#c62828", "nylon M-F spacer M3x10"),
    ("tray-zmpt", "Z", "#6a1b9a", "nylon M-F spacer M3x20"),
    ("tray-A", "A", "#1565c0", "spacer M3x30"),
    ("tray-B", "B", "#2e7d32", "spacer M3x25"),
]


def holes():
    out = []
    for key, lab, col, what in GROUPS:
        for i, (x, y) in enumerate(br.TRAYS[key]["spacers"]):
            out.append((x, y, f"{lab}{i + 1}", col, what))
    for k, h in br.CTH.items():
        for i, (x, y) in enumerate(h["screws"]):
            out.append((x, y, f"C{k}{'ab'[i]}", "#ef6c00", f"CT holder L{k} (M3x8 csk + nut)"))
    return out


def main(back=False):
    X = (lambda x: bp.W - x) if back else (lambda x: x)   # back = seen from the WALL side (mirrored)
    W, H = 297.0, 210.0
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ox, oy = 25.0, 45.0                                    # plate origin on the sheet
    ax.set_xlim(-ox, W - ox); ax.set_ylim(-oy, H - oy); ax.set_aspect("equal"); ax.axis("off")
    # plate outline (room side view) + existing features
    ax.add_patch(Rectangle((0, 0), bp.W, bp.H, fill=False, ec="black", lw=1.2))
    ax.text(bp.W / 2, bp.H + 1.5, "TOP edge (ridge)", ha="center", va="bottom", fontsize=7)
    ax.text(bp.W / 2, -1.5, "BOTTOM edge (lid screw boss)", ha="center", va="top", fontsize=7)
    ax.add_patch(Rectangle((X(bp.BOSS_X) - 5.5, 0), 11, 8, fill=False, ec="#757575", ls="--", lw=0.6))
    for (x, y, d, t) in ((bp.HOLE_BL["x"], bp.HOLE_BL["y"], bp.HOLE_BL["d"], "existing Ø5"),
                         (bp.CABLE["x"], bp.CABLE["y"], bp.CABLE["d"], "existing cable hole Ø25")):
        x = X(x)
        ax.add_patch(Circle((x, y), d / 2, fill=False, ec="#757575", ls="--", lw=0.8))
        ax.text(x, y - d / 2 - 1, t, ha="center", va="top", fontsize=6, color="#555")
    s = bp.SLOT
    import numpy as np
    r, dx = s["w"] / 2, (s["l"] - s["w"]) / 2
    t1 = np.linspace(-np.pi / 2, np.pi / 2, 20); t2 = np.linspace(np.pi / 2, 3 * np.pi / 2, 20)
    xs = X(np.r_[s["x"] + dx + r * np.cos(t1), s["x"] - dx + r * np.cos(t2), s["x"] + dx])
    ys = np.r_[s["y"] + r * np.sin(t1), s["y"] + r * np.sin(t2), s["y"] - r]
    ax.plot(xs, ys, color="#757575", ls="--", lw=0.8)
    ax.text(X(s["x"]), s["y"] + s["w"] / 2 + 1.0, "existing slot", ha="center", va="bottom", fontsize=6, color="#555")
    # new holes
    hs = [(X(x), y, lab, col, what) for (x, y, lab, col, what) in holes()]
    for (x, y, lab, col, what) in hs:
        ax.add_patch(Circle((x, y), HOLE / 2, fill=False, ec=col, lw=0.9))
        ax.plot([x - 3.5, x + 3.5], [y, y], color=col, lw=0.35); ax.plot([x, x], [y - 3.5, y + 3.5], color=col, lw=0.35)
        ax.text(x + 2.4, y + 1.6, lab, fontsize=7, color=col, weight="bold")
    # scale bar
    ax.plot([0, 50], [-12, -12], "k-", lw=1.2)
    for xx in (0, 50):
        ax.plot([xx, xx], [-13.5, -10.5], "k-", lw=1.2)
    ax.text(25, -14, "50 mm - measure this! (print at 100 % / actual size)", ha="center", va="top", fontsize=7)
    # legend
    side = "WALL side (flat back) - MIRRORED" if back else "ROOM side"
    ax.text(-20, H - oy - 6, f"BACKPLATE DRILL TEMPLATE (7\") - seen from the {side}, plate off the wall", fontsize=10, weight="bold")
    ax.text(-20, H - oy - 11, "Tape it on, aligned to the plate's left + bottom edges as you look at it; the dashed existing holes must line up. "
                              "Punch, drill Ø3.4 (Ø2 pilot first),", fontsize=7)
    ax.text(-20, H - oy - 15, ("then countersink every hole from THIS side (90°, head flush) - all screws go in from behind."
                               if back else "then countersink every hole from the WALL side (90°, head flush) - all screws go in from behind."),
            fontsize=7)
    y = -22
    for key, lab, col, what in GROUPS:
        n = len(br.TRAYS[key]["spacers"])
        ax.text(0, y, f"{lab}1-{lab}{n}: {what}  x{n}  (M3x8 countersunk from behind into its female end)", fontsize=7, color=col)
        y -= 4
    ax.text(0, y, "C1a-C3b: CT holders, M3x8 countersunk from behind + M3 nut in the holder's tab pocket  x6", fontsize=7, color="#ef6c00")
    ax.text(bp.W + 6, bp.H - 2, "hole list (mm from the\nplate's LEFT / BOTTOM edge)", fontsize=6.5, va="top", weight="bold")
    yy = bp.H - 12
    for (x, y_, lab, col, what) in hs:
        ax.text(bp.W + 6, yy, f"{lab:4s} {x:6.1f} {y_:6.1f}", fontsize=6.5, family="monospace", color=col); yy -= 3.6
    name = "drill-template-7-back" if back else "drill-template-7"
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=110)
    plt.close(fig)
    print(f"{len(hs)} holes -> {OUT / (name + '.pdf')}")


if __name__ == "__main__":
    main()
    main(back=True)
