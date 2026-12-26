"""Door reed mounting picture -> hardware/door-reed-mount.png (top view section through the frame + the 'stick')."""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

OUT = pathlib.Path(__file__).resolve().parents[2] / "hardware" / "door-reed-mount.png"
WOOD, GL, GLE, LEAD, RED = "#d7a86e", "#e1f5fe", "#0288d1", "#757575", "#d32f2f"

fig = plt.figure(figsize=(19, 12), dpi=100)
fig.text(0.015, 0.97, "Door reed – how it sits in the frame", fontsize=19, weight="bold", va="top")
fig.text(0.015, 0.935, "Left: top view, frame + glass cut horizontally at the reed height (~25 cm above the floor, latch side). Not to scale.",
         fontsize=12, va="top")


def lab(ax, xy, txt, at, col="#212121", fs=11):
    ax.annotate(txt, xy, at, fontsize=fs, color=col, weight="bold", va="center",
                arrowprops=dict(arrowstyle="->", color=col, lw=1.3), zorder=20)


# ================= panel 1: section through the frame (glass door at the top)
ax = fig.add_axes([0.0, 0.04, 0.6, 0.86]); ax.set_aspect("equal"); ax.axis("off")
ax.set_xlim(-12, 132); ax.set_ylim(-42, 62)
ax.text(66, 56, "ROOM side (outside the sauna)", fontsize=11, color="#616161", ha="center")
ax.text(66, -38, "CABIN side (hot)", fontsize=11, color="#c62828", ha="center")
ax.add_patch(Rectangle((0, -25), 45, 62, fc=WOOD, ec="#6d4c41", lw=2, zorder=1))
ax.text(3, -22, "door FRAME / jamb (wood)", fontsize=11.5, weight="bold", color="#5d4037")
ax.add_patch(Rectangle((49, 0), 83, 8, fc="#b3e5fc", ec=GLE, lw=2, alpha=0.85, zorder=2))
ax.text(95, 4, "GLASS DOOR (closed) - its EDGE faces the frame", fontsize=11, weight="bold", color="#01579b", va="center", ha="center")
ax.annotate("", (45, -4), (49, -4), arrowprops=dict(arrowstyle="<->", lw=1))
ax.text(47, -6, "gap", fontsize=9, ha="center", va="top")
ax.add_patch(Rectangle((49, 8), 5, 10, fc="#616161", ec="k", lw=1.2, zorder=3))                 # magnet on its rim
lab(ax, (54, 15), "MAGNET Ø10×5 standing on its RIM, flat face towards the frame,\n"
                  "glued right at the glass edge on the ROOM-side face\n(best in a small printed holder, see right)", (60, 32), "#424242")
hy = 13
ax.add_patch(Rectangle((15, hy - 3), 30, 6, fc="#f5f5f5", ec="#424242", lw=1.2, zorder=3))      # the Ø6 hole
ax.add_patch(Rectangle((42, hy - 3), 3, 6, fc="#fff176", ec="none", zorder=4))                  # silicone plug
ax.add_patch(FancyBboxPatch((29, hy - 1.2), 12.6, 2.4, boxstyle="round,pad=0.25", fc=GL, ec=GLE, lw=1.6, zorder=5))
ax.plot([30, 37], [hy - 0.35, hy - 0.35], color="#78909c", lw=1.2, zorder=6)
ax.plot([33.5, 40.5], [hy + 0.35, hy + 0.35], color="#78909c", lw=1.2, zorder=6)
ax.plot([42, 43.3, 43.3, 22], [hy, hy, hy + 2.2, hy + 2.2], color=LEAD, lw=1.4, zorder=6)       # tip lead, returned
ax.plot([28.6, 22], [hy, hy], color=LEAD, lw=1.4, zorder=6)                                      # near lead
ax.add_patch(Rectangle((19, hy - 2.6), 25.6, 5.4, fc="none", ec=RED, lw=1.2, ls="--", zorder=7)) # heat-shrink
ax.add_patch(Rectangle((-12, hy - 2.4), 33, 4.8, fc="#212121", zorder=5))                       # cable
for dy in (-1.5, 1.5):
    ax.annotate("", (44.6, hy + dy), (49, hy + dy), arrowprops=dict(arrowstyle="->", color="#8e24aa", lw=1.2), zorder=8)
lab(ax, (44, hy + 3), "silicone, flush with\nthe frame face", (52, 46))
lab(ax, (35, hy - 1.4), "REED: glass tube points AT the magnet\n(same axis as the magnet's field)", (56, -16), GLE)
lab(ax, (30, hy + 2.4), "far (tip) lead bent back\nalong the glass", (2, 48), "#616161")
lab(ax, (20, hy - 2.7), "heat-shrink over everything\n= one stiff stick", (2, -8), RED)
lab(ax, (-5, hy + 2.4), "SiHF cable out through\nthe back of the jamb", (-11, 33))
ax.text(30, hy - 7, "Ø6 hole drilled into the frame's\nside face, at the MAGNET's height\n(not at the glass), ~30 mm deep",
        fontsize=10, weight="bold", ha="center", va="top", zorder=9, bbox=dict(fc=WOOD, ec="none"))

# ================= panel 2: the stick
ax2 = fig.add_axes([0.6, 0.47, 0.39, 0.43]); ax2.set_aspect("equal"); ax2.axis("off")
ax2.set_xlim(-6, 62); ax2.set_ylim(-16, 18)
ax2.set_title("Making the stick (on the bench, before the frame)", fontsize=13, weight="bold", loc="left")
ax2.add_patch(FancyBboxPatch((4, -1.2), 14.2, 2.4, boxstyle="round,pad=0.25", fc=GL, ec=GLE, lw=1.6))
ax2.plot([5, 13], [-0.25, -0.25], color="#78909c", lw=1.2); ax2.plot([9, 17], [0.25, 0.25], color="#78909c", lw=1.2)
ax2.plot([4, 0.8], [0, 0], color=LEAD, lw=1.6); ax2.plot([0.8, 0.8, 24], [0, 3, 3], color=LEAD, lw=1.6)    # tip lead, returned
ax2.add_patch(Rectangle((2, 2.2), 20, 1.6, fc="#ffcdd2", ec=RED, lw=0.8, alpha=0.7))                       # sleeve on it
ax2.plot([18.2, 24], [0, 0], color=LEAD, lw=1.6)                                                           # near lead
ax2.add_patch(Rectangle((23, -0.8), 3, 1.6, fc="#bdbdbd", ec="k", lw=0.6))
ax2.add_patch(Rectangle((23, 2.2), 3, 1.6, fc="#bdbdbd", ec="k", lw=0.6))
ax2.plot([26, 33], [0, 0], color="#c62828", lw=2.2); ax2.plot([26, 33], [3, 3], color="#1565c0", lw=2.2)
ax2.add_patch(Rectangle((33, -1.8), 25, 6.6, fc="#212121"))
ax2.text(45, 1.5, "SiHF 2×0.5", color="white", ha="center", va="center", fontsize=10, weight="bold")
ax2.add_patch(Rectangle((-0.5, -2.6), 40, 8.2, fc="none", ec=RED, lw=1.5, ls="--"))
ax2.text(1, 15.5, "1  tip lead: 3 mm out, then bend it BACK over the glass (hold it with pliers at the glass!)", fontsize=9.5)
ax2.text(1, 12.5, "2  thin sleeve (small heat-shrink) on the returned lead: it must not touch the other lead", fontsize=9.5)
ax2.text(1, 9.5, "3  each lead to one core, solder fast; then ONE heat-shrink over reed + joints + 1 cm of cable", fontsize=9.5)
ax2.text(29, -7, "→ total Ø ≈ 4.5–5 mm: fits the Ø6 hole", fontsize=10.5, weight="bold", ha="center")
ax2.text(29, -11, "the reed's tip end (left) faces the magnet", fontsize=10.5, ha="center", color=GLE, weight="bold")

# ================= panel 3: why
ax3 = fig.add_axes([0.62, 0.05, 0.36, 0.36]); ax3.axis("off")
ax3.text(0, 1.0, "Why the magnet stands on its rim", fontsize=13, weight="bold", va="top", transform=ax3.transAxes)
ax3.text(0, 0.86,
         "• A reed closes when the magnet's field runs ALONG its tube.\n"
         "• So the magnet's axis (through its flat faces) must point at the\n  reed: disc standing on its rim, flat face towards the frame.\n"
         "• A disc glued FLAT on the glass would have its axis across the\n  reed - weak and unreliable (it may close only in a narrow spot).\n"
         "• The room-side face of the glass is cool, so a PETG holder\n  (a small cap that holds the magnet at the edge, glued on with\n  high-temp silicone) is fine and looks neat.\n\n"
         "Check before drilling: meter on continuity, hold the stick in\n"
         "front of the magnet at the real gap + 1-2 mm silicone.",
         fontsize=11, va="top", transform=ax3.transAxes)
fig.savefig(OUT)
print(OUT)
