"""The two connectors to the old sauna electronics, final pinout, as pictures.

    python src/hardware/gen_connectors.py  -> hardware/connectors.png

Left: the cabin sensor RJ12 (6P6C) plug, wire colour per contact (re-pinned for board B) and where each goes.
Right: the 2x8 SA-M3 header / ribbon: what each row carries.
"""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

OUT = pathlib.Path(__file__).resolve().parents[2] / "hardware" / "connectors.png"

PLUG = [  # contact, wire colour (draw), label colour, signal, board B / sensor end
    (1, "#d32f2f", "red", "5 V (sensor VDD)", "board A 5 V via link 11  ->  DS1820 VDD"),
    (2, "#f5f5f5", "white", "DQ (1-Wire data)", "R9 100 Ω -> GPIO7, 4.7 k pull-up to 3.3 V"),
    (3, "#212121", "black", "rail OUT to the fuse", "SA-M3 ~19 V (ribbon row 3) -> 128 °C thermal fuse"),
    (4, "#bdbdbd", "bare", "GND", "DS1820 GND (both bare cores)"),
    (5, "#1e88e5", "blue", "rail BACK from the fuse", "BC327 emitter + sense divider -> GPIO18"),
    (6, None, "empty", "–", "not connected"),
]
ROWS = [  # row, signal, detail, colour
    (1, "GND", "red ribbon wire; SA-M3 end next to its big capacitor", "#212121"),
    (2, "coil supply IN", "BC327 collector (watchdog switch) -> common of all 4 coils", "#c0ca33"),
    (3, "rail OUT ~19 V", "unregulated SA-M3 DC -> RJ12 contact 3 -> thermal fuse", "#f4511e"),
    (4, "light relay", "GPIO20 -> 1k RS1 (NPN base input, HIGH = on)", "#8e24aa"),
    (5, "–", "not used", "#9e9e9e"),
    (6, "heater L1 (left relay)", "GPIO21 -> 1k RS2", "#1e88e5"),
    (7, "heater L2 (middle relay)", "GPIO22 -> 1k RS3", "#43a047"),
    (8, "heater L3 (right relay)", "GPIO23 -> 1k RS4", "#e53935"),
]

fig = plt.figure(figsize=(17, 7.6))
ax = fig.add_axes([0.01, 0.02, 0.48, 0.9]); ax.set_xlim(0, 100); ax.set_ylim(0, 80); ax.axis("off")
ax.set_title("Cabin sensor plug (RJ12 6P6C) – contacts facing you, latch DOWN, cable away", fontsize=12, weight="bold", loc="left")
ax.add_patch(FancyBboxPatch((4, 22), 30, 38, boxstyle="round,pad=0.5,rounding_size=2", fc="#eceff1", ec="#455a64", lw=2))
ax.add_patch(Rectangle((14, 18), 10, 5, fc="#cfd8dc", ec="#455a64"))
ax.text(19, 15, "latch", ha="center", fontsize=9, color="#455a64")
for i, (n, col, cname, sig, dest) in enumerate(PLUG):
    x = 8 + i * 4.6
    ax.add_patch(Rectangle((x - 1.2, 50), 2.4, 8, fc="#ffd54f", ec="#795548"))
    ax.text(x, 61.5, str(n), ha="center", fontsize=11, weight="bold")
    if col:
        ax.plot([x, x], [50, 26], color=col, lw=5, solid_capstyle="butt", zorder=3)
        if cname in ("white", "bare"):
            ax.plot([x - 1.25, x - 1.25], [50, 26], color="#757575", lw=0.6, zorder=4)
            ax.plot([x + 1.25, x + 1.25], [50, 26], color="#757575", lw=0.6, zorder=4)
    y = 72 - i * 9.5
    ax.text(41, y + 1.2, f"{n}  {cname}: {sig}", fontsize=10.5, weight="bold", va="center")
    ax.text(41, y - 2.6, dest, fontsize=9, color="#455a64", va="center")
ax.text(2, 9, "Check which contact is 1 with a meter before crimping/soldering (the jack on board B: contact 1 at (5,7)).\n"
              "The original SaunaTop panel used: 1 white, 2 red, 3 bare, 4 black, 5 empty, 6 blue (same cable, other order).\n"
              "Re-pin the plug back before ever plugging the old panel in again.  Contacts 3 + 5 = the thermal fuse loop:\n"
              "it is in series with ALL relay coils, so an overheated cabin cuts the heater in hardware.", fontsize=9, color="#b71c1c", va="top")

bx = fig.add_axes([0.51, 0.02, 0.48, 0.9]); bx.set_xlim(0, 100); bx.set_ylim(0, 80); bx.axis("off")
bx.set_title("SA-M3 header / 16-wire ribbon – rows (top + bottom pin of a row = same signal)", fontsize=12, weight="bold", loc="left")
for i, (r, sig, det, col) in enumerate(ROWS):
    y = 70 - i * 8.2
    for dx in (0, 4):
        bx.add_patch(Rectangle((4 + dx, y - 1.6), 3.2, 3.2, fc=col, ec="#333"))
    bx.text(2.5, y, str(r), ha="right", va="center", fontsize=11, weight="bold")
    bx.text(14, y + 1.2, sig, fontsize=10.5, weight="bold", va="center", color=col if col != "#9e9e9e" else "#616161")
    bx.text(14, y - 2.4, det, fontsize=9, color="#455a64", va="center")
bx.text(2, 3.5, "The SA-M3 inputs are NPN bases behind 4.7 kΩ (BC817): drive them HIGH. A ULN2003-style sink does not work.\n"
               "Measure live before plugging the new board in: row 1 -> row 3 ≈ 19 V, row 1 -> row 2 ≈ 1 V (ribbon out).",
        fontsize=9, color="#b71c1c", va="top")
fig.savefig(OUT, dpi=110)
print(OUT)
