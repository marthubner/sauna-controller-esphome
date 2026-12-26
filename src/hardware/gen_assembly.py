# How the 7" controller comes together: one overview sheet.
#
#   python src/hardware/gen_assembly.py  -> hardware/assembly.png
#
# Left: front view of the backplate in the box (real positions from the 7" model and boards.py) with every cable
# between boards / modules / the old SA-M3 board drawn and numbered. Right: side view of the layers (plate ->
# spacers -> trays -> boards -> display) and the build order. Cable ends that are not measured yet are marked (A).
import contextlib
import io
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "model" / "common"), str(ROOT / "model" / "7inch"), str(HERE)]
with contextlib.redirect_stdout(io.StringIO()):
    import backplate as bp
    import cover_7 as cv
    import brackets_7 as br
    import boards as bd
    br.place_spacers()

OLD = cv.old_boxes()
ZP = bd.z_pcb(bp.T)
BCOL = {"M": "#c62828", "A": "#1565c0", "B": "#2e7d32"}


def pad(board, ref):
    """Absolute (x, y) of a pad / pin of a board part (first pin)."""
    b = bd.BOARDS[board]
    for c in b["comps"]:
        if c["ref"] == ref:
            cc, rr, _ = c["pins"][0]
            return b["x0"] + bd.U(cc), b["y0"] + bd.U(rr)
    raise KeyError(ref)


def centre(box):
    return (box[0] + box[1]) / 2, (box[2] + box[3]) / 2


# old SA-M3 screw terminals 08-15, left to right: T3 L3 T2 L2 T1 L1 (L1 = terminal 15, the supply)
t0, t1, ty = OLD["terminals 08-15 (T3 L3 T2 L2 T1 L1)"][0], OLD["terminals 08-15 (T3 L3 T2 L2 T1 L1)"][1], 31.0
TERM = {n: (t0 + (t1 - t0) * (i + 0.5) / 6, ty) for i, n in enumerate(["T3", "L3", "T2", "L2", "T1", "L1"])}
CT = {k: cv.MODULES[f"CT L{k} (AC1010)"] for k in (1, 2, 3)}
WAGO = {k: cv.MODULES[f"Wago T{k}"] for k in (1, 2, 3)}
ZM = cv.MODULES["ZMPT101B (L1)"]
HDR = OLD["ribbon header 2x8 + IDC plug"]
NB = OLD["N bridge (former PE bar)"]
HOLE = (bp.CABLE["x"], bp.CABLE["y"])
DISP_PLUG = (60.0, 96.0)                                  # (A) UART plug on the display back - check on the display

# cables: (no, label, colour, width, style, [points])
C = []


def cable(label, col, pts, w=2.0, ls="-"):
    C.append((len(C) + 1, label, col, w, ls, pts))


for k, (tname) in ((1, "T1"), (2, "T2"), (3, "T3")):
    wy = centre(WAGO[k])[1]
    cx, cy = centre(CT[k])
    tx, tyy = TERM[tname]
    cable(f"heater phase L{k} ({['left', 'middle', 'right'][k - 1]} relay): wall core -> Wago -> 2.5 mm² silicone pigtail through ONLY CT L{k} -> that relay's heater terminal (from below)",
          ["#6d4c41", "#212121", "#9e9e9e"][k - 1],
          [(HOLE[0] + 6, HOLE[1] + 4 * k - 8), (WAGO[k][0] + 4, wy), (WAGO[k][0] - 1 - 2 * k, wy),
           (WAGO[k][0] - 1 - 2 * k, cy), (CT[k][1] + 2, cy), (CT[k][0] - 2, cy), (94 - 1.5 * k, cy),
           (94 - 1.5 * k, 23 - 1.5 * k), (tx, 23 - 1.5 * k), (tx, 26.5)], w=3.2)
cable("L1 supply: SA-M3 terminal 15 (L1) -> board M 'L1 in'", "#795548", [TERM["L1"], (88.5, 38), (88.5, 66), pad("M", "J1L")])
cable("N: N bridge (the former PE bar) -> board M 'N in'", "#1565c0", [(NB[0] + 2, centre(NB)[1]), (pad("M", "J1N")[0] + 1.5, 72.5), pad("M", "J1N")])
cable("ZMPT feed L + N (0.75 mm², from board M) -> ZMPT101B screw terminal (A: end at the top)", "#a1887f",
      [pad("M", "J2L"), (pad("M", "J2L")[0], 82.0), (148.5, 82.0), (160.0, 90.0)], ls="--")
cable("5 V + GND (2 wires): board M '5V out' -> board A '5V in'", "#d50000",
      [pad("M", "J3+"), (pad("M", "J3+")[0], 72.0), (147.0, 72.0), (147.0, 57.0), pad("A", "P+")])
cable("ZMPT signal VCC / GND / OUT (3 wires, Dupont at the module): board A -> ZMPT101B pins (A: end at the bottom)", "#00838f",
      [pad("A", "ZO"), (pad("A", "ZO")[0] + 4, 43.0), (160.0, 43.0), (160.0, 48.0)])
for k in (1, 2, 3):
    cx = (CT[k][0] + CT[k][1]) / 2
    cable(f"CT L{k} leads (pins 1, 2) up over the top edge of board A -> pads CT{k} a / b" if k == 1 else f"CT L{k} leads -> board A CT{k} a / b",
          "#00897b", [(cx, CT[k][3]), (cx, CT[k][3] + 2), (pad("A", f"CT{k}a")[0] + 3, CT[k][3] + 2), (pad("A", f"CT{k}a")[0] + 3, 56.0)], w=1.4)
cable("link, 11 wires (~6 cm): board A pads L1-L11 -> board B pads L1-L11 (same order)", "#ef6c00",
      [pad("A", "L5"), (89.0, pad("A", "L5")[1]), (89.0, 52.0), pad("B", "L5")], w=3.0)
cable("16-wire ribbon (IDC both ends, red = row 1 = GND): SA-M3 header -> board B header J1 (red at column 12)", "#757575",
      [centre(HDR), (centre(HDR)[0] - 4, 79.0), (pad("B", "J1")[0] + 9, 79.0), (pad("B", "J1")[0] + 9, pad("B", "J1")[1])], w=5.0)
cable("display cable 4 wires (5V, GND, TX, RX) with a JST-SM inline plug: board A pads -> display P1 / P4", "#5e35b1",
      [pad("A", "D5"), (pad("A", "D5")[0] - 6, 14.0), (75.0, 14.0), (75.0, 60.0), DISP_PLUG], ls="--")
cable("cabin sensor: original 6-wire cable from the wall (plug re-pinned, docs/wiring.md) -> RJ12 into board B J2 from below", "#8e24aa",
      [(HOLE[0] - 8, HOLE[1] - 2), (60.0, 12.0), (14.0, 12.0), (12.5, 33.0), (12.5, 40.0)], w=2.4)
cable("door reed: SiHF 2 x 0.5 from the door frame (through the wall) -> board B door terminal J3", "#fbc02d",
      [(HOLE[0] - 6, HOLE[1] + 3), (66.0, 15.0), (30.0, 15.0), (pad("B", "J3")[0] + 3, 37.0), (pad("B", "J3")[0] + 3, 41.0)], w=2.0)


def front(ax):
    ax.add_patch(Rectangle((cv.X0, cv.Y0), cv.X1 - cv.X0, cv.YTOP - cv.Y0, fill=False, ec="#000", lw=1.4))
    ax.text(cv.X0 + 1, cv.YTOP + 1.5, "cover outline (189 x 139)", fontsize=7)
    ax.add_patch(Rectangle((0, 0), bp.W, bp.H, fc="#fafafa", ec="#888", lw=1.0))
    for n, (x0, x1, y0, y1, z0, z1) in OLD.items():
        if n == "SA-M3 PCB":
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#e8f5e9", ec="#a5d6a7", lw=0.8, zorder=0.5))
            continue
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#e0e0e0", ec="#9e9e9e", lw=0.6, zorder=1))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, n.split(" (")[0].replace("terminals 08-15", "SA-M3 terminals"), fontsize=5.2,
                ha="center", va="center", color="#616161", zorder=1.1)
    for n, t in TRAYS_SORTED():
        pass
    for k, t in TERM.items():
        ax.text(t[0], t[1] - 4.5, k, fontsize=6, ha="center", color="#424242")
    ax.add_patch(Circle(HOLE, bp.CABLE["d"] / 2, fc="#fff", ec="#000", lw=1.0, ls="--", zorder=1.2))
    ax.text(HOLE[0], HOLE[1] - 4, "cable hole\n(from the wall)", fontsize=6, ha="center", zorder=1.3)
    for n, (x0, x1, y0, y1, z0, z1) in cv.MODULES.items():
        if n.startswith("board"):
            continue
        col = "#ffcc80" if "Wago" in n else "#eeeeee" if "CT" in n else "#90caf9"
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=col, ec="#555", lw=0.8, zorder=2))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, n.replace(" (AC1010)", "").replace(" (L1)", ""), fontsize=6, ha="center",
                va="center", rotation=90 if y1 - y0 > 2 * (x1 - x0) else 0, zorder=2.1)
    for k, b in bd.BOARDS.items():
        for (u0, u1, v0, v1) in bd.rects(b):
            ax.add_patch(Rectangle((b["x0"] + u0, b["y0"] + v0), u1 - u0, v1 - v0, fc=BCOL[k], alpha=0.16, ec=BCOL[k], lw=1.8, zorder=3))
        for c in b["comps"]:
            if c["kind"] == "pad":
                continue
            u0, v0, u1, v1 = c["body"]
            ax.add_patch(Rectangle((b["x0"] + u0, b["y0"] + v0), u1 - u0, v1 - v0, fc="none", ec=BCOL[k], lw=0.5, alpha=0.7, zorder=3.1))
        W, H = bd.size(b)
        lx, ly = {"M": (b["x0"] + 40, b["y0"] + 30), "A": (b["x0"] + 30, b["y0"] + 20), "B": (b["x0"] + 30, b["y0"] + 28)}[k]
        ax.text(lx, ly, f"board {k}", fontsize=11, weight="bold", color=BCOL[k], ha="center", va="center", zorder=6,
                bbox=dict(fc="white", ec=BCOL[k], alpha=0.85, boxstyle="round,pad=0.2"))
    for t in br.TRAYS.values():
        for (sx, sy) in t["spacers"]:
            ax.add_patch(Circle((sx, sy), 2.2, fc="#78909c", ec="#263238", lw=0.6, zorder=3.5))
    for (no, lab, col, w, ls, pts) in C:
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color="white", lw=w + 2.4, solid_capstyle="round", zorder=4)
        ax.plot(xs, ys, color=col, lw=w, ls=ls, solid_capstyle="round", zorder=4.1)
        mx, my = pts[len(pts) // 2]
        ax.text(mx, my, str(no), fontsize=7.5, weight="bold", ha="center", va="center", color="white", zorder=5,
                bbox=dict(boxstyle="circle,pad=0.18", fc=col, ec="black", lw=0.6))
    for k, hd in br.CTH.items():                                   # the 3 printed CT holders
        for (x0, x1, y0, y1) in (hd["rect"], hd["tab"]):
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec="#6a1b9a", lw=0.9, ls=":", zorder=2.2))
        for (sx, sy) in hd["screws"]:
            ax.add_patch(Circle((sx, sy), 1.8, fc="white", ec="#6a1b9a", lw=0.8, zorder=2.3))
    ax.text(CT[1][0] - 1, CT[1][2] - 9, "dotted = printed CT holders\n(staggered: each pigtail line\nmisses the other two CTs)",
            fontsize=6.5, color="#6a1b9a", ha="right", zorder=7, bbox=dict(fc="white", ec="none", alpha=0.8))
    ax.plot(*DISP_PLUG, "s", ms=8, color="#5e35b1", zorder=5)
    ax.text(DISP_PLUG[0], DISP_PLUG[1] + 3, "display UART plug\n(on the display back, z 50)", fontsize=6, ha="center", zorder=5)
    ax.set_xlim(cv.X0 - 3, cv.X1 + 3); ax.set_ylim(cv.Y0 - 3, cv.YTOP + 6); ax.set_aspect("equal")
    ax.set_title("FRONT VIEW, display and cover removed – what sits where and which cable goes where\n"
                 "(grey = old SA-M3 board parts that stay; dots = spacers; numbers = cables, see list)", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([])


def TRAYS_SORTED():
    return sorted(br.TRAYS.items())


def side(ax):
    """Layer stack per board column (z from the wall)."""
    zl = cv.L["zback"] - 3.5
    cols = [("board B\n(over the relays)", "B"), ("board A\n(over the CTs)", "A"), ("board M\n(mains, top right)", "M"),
            ("ZMPT\n(standing)", None)]
    for i, (name, k) in enumerate(cols):
        x = i * 10
        ax.add_patch(Rectangle((x, 0), 7, bp.T, fc="#bdbdbd", ec="k", lw=0.6))
        if k:
            b = bd.BOARDS[k]; t = br.TRAYS[f"tray-{k}"]
            ax.add_patch(Rectangle((x + 2.5, bp.T), 2, b["sp"], fc="#90a4ae", ec="k", lw=0.6))
            ax.text(x + 5, bp.T + b["sp"] / 2, f"spacer M3x{b['sp']}" + (" nylon" if b.get("nylon") else " brass"), fontsize=6.5, va="center")
            zt = bp.T + b["sp"]
            ax.add_patch(Rectangle((x, zt), 7, b["t"], fc="#ef9a9a", ec="k", lw=0.6))
            ax.text(x - 0.3, zt + b["t"] / 2, "tray", fontsize=6, ha="right", va="center")
            zp = ZP[k]
            ax.add_patch(Rectangle((x, zp), 7, bd.PCB_T, fc="#a5d6a7", ec="k", lw=0.6))
            ax.text(x - 0.3, zp + 0.8, "PCB", fontsize=6, ha="right", va="center")
            top = max(c["h"] for c in b["comps"])
            tall = max(b["comps"], key=lambda c: c["h"])["ref"]
            ax.add_patch(Rectangle((x + 1, zp + bd.PCB_T), 5, top, fc=BCOL[k], alpha=0.35, ec=BCOL[k], lw=0.8))
            ax.text(x + 3.5, zp + bd.PCB_T + top + 0.8, f"{tall} top {zp + bd.PCB_T + top:.1f}", fontsize=6.5, ha="center")
            if k == "B":
                ax.add_patch(Rectangle((x + 0.5, 10), 6, 18, fc="#f5f5dc", ec="#999", lw=0.6))
                ax.text(x + 3.5, 19, "relay\n(old)", fontsize=6, ha="center", va="center")
            if k == "A":
                ax.add_patch(Rectangle((x + 0.5, 6.9), 6, 23.8, fc="#eeeeee", ec="#999", lw=0.6))
                ax.text(x + 3.5, 19, "CT", fontsize=6, ha="center", va="center")
        else:
            z0, z1 = ZM[4], ZM[5]
            ax.add_patch(Rectangle((x + 1, z0), 5, z1 - z0, fc="#90caf9", ec="k", lw=0.6))
            ax.text(x + 3.5, z1 + 0.8, f"top {z1:.1f}", fontsize=6.5, ha="center")
        ax.text(x + 3.5, -4, name, fontsize=7.5, ha="center", va="top")
    ax.axhline(cv.L["zback"], color="#5e35b1", lw=2)
    ax.text(39, cv.L["zback"] + 0.8, f"display back z {cv.L['zback']:.0f}", fontsize=7, color="#5e35b1", ha="right")
    ax.axhline(zl, color="#5e35b1", lw=0.8, ls="--")
    ax.text(39, zl - 2.2, f"limit z {zl:.1f} (back parts)", fontsize=6.5, color="#5e35b1", ha="right")
    ax.text(-1, 1.5, "wall / plate", fontsize=6.5, ha="right")
    ax.set_xlim(-6, 40); ax.set_ylim(-11, 60)
    ax.set_title("SIDE VIEW of the layers (z = mm from the wall)", fontsize=10)
    ax.set_xticks([]); ax.set_ylabel("z (mm)")


STEPS = [
    "1  Backplate off the wall. Drill the spacer holes with hardware/drill-template-7.pdf, countersink at the back.",
    "2  Measure the SA-M3 header live first (ribbon out): row 1 -> row 3 ~19 V, row 1 -> row 2 ~1 V. Then power OFF.",
    "3  Solder boards M, A, B from hardware/board-M.png, board-A.png, board-B.png.",
    "4  Bench test without mains: 5 V into A -> ESP boots, display link, watchdog gate ~3 V on board B.",
    "5  Screw the spacers to the plate, fit the 3 printed CT holders, trays and the ZMPT tray (the Wagos hang on their wires).",
    "6  CT holders on, CTs in (pins up). Pigtails: Wago -> through ITS OWN CT only (1-3) -> SA-M3 heater terminals.",
    "7  Board B on its tray over the relays (foam on the relay tops), ribbon (13), RJ12 (15) and door (16) plugged in.",
    "8  Board A on its tray over the CTs: CT leads (9-11), link to B (12), ZMPT signal (8).",
    "9  Board M on its tray (cable tie round the IRM): L1 (4) and N (5) in, ZMPT feed (6), 5 V to A (7).",
    "10 Display cable (14), cover on. First power-up with an electrician: heater breaker OFF, service page relay test, then heat + calibrate V / I.",
]


def main():
    fig = plt.figure(figsize=(24, 14.5))
    gs = fig.add_gridspec(2, 2, width_ratios=[2.15, 1], height_ratios=[1, 0.62])
    axf = fig.add_subplot(gs[:, 0]); front(axf)
    axs = fig.add_subplot(gs[0, 1]); side(axs)
    axl = fig.add_subplot(gs[1, 1]); axl.axis("off")
    y = 1.0
    axl.text(0, y, "Cables", fontsize=11, weight="bold", va="top"); y -= 0.055
    for (no, lab, col, w, ls, pts) in C:
        axl.text(0, y, f"{no:2d}", fontsize=8, weight="bold", color="white", va="top",
                 bbox=dict(boxstyle="circle,pad=0.15", fc=col, ec="k", lw=0.5))
        axl.text(0.05, y, lab, fontsize=7.6, va="top", wrap=True)
        y -= 0.052
    fig.text(0.015, 0.012, "Build order:  " + "   ".join(s.split("  ", 1)[0] + ") " + s.split("  ", 1)[1].strip() if "  " in s else s for s in STEPS[:0]),
             fontsize=1)
    axb = fig.add_axes([0.665, 0.0, 0.33, 0.0]); axb.axis("off")
    fig.suptitle("Sauna controller 7\" – how it comes together (real positions from the 3D model and boards.py)", fontsize=15, weight="bold")
    fig.tight_layout(rect=(0, 0.11, 1, 0.97))
    fig.text(0.012, 0.10, "Build order", fontsize=11, weight="bold", va="top")
    for i, s in enumerate(STEPS):
        fig.text(0.012 + (i // 5) * 0.49, 0.08 - (i % 5) * 0.016, s, fontsize=8.6, va="top")
    out = HERE.parents[1] / "hardware" / "assembly.png"
    fig.savefig(out, dpi=100)
    print(out)


if __name__ == "__main__":
    main()
