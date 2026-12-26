# Build sheet for one perfboard: component-side view, solder-side view (mirrored, as you hold it while soldering),
# side stack, parts list, wire / bridge list, flying leads, order of work.
#   python src/hardware/gen_buildsheet.py M A B  ->  hardware/board-M.png, board-A.png, board-B.png
#
# Holes, parts, pins and wires come from boards.py + gen_perfboards.py (the same data the 3D model and checks use).
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

import boards as bd
import gen_perfboards as g

P = bd.PITCH
NETCOL = {"L1": "#6d4c41", "L1_F": "#a1887f", "N": "#1565c0", "5V": "#d50000", "GND": "#212121", "3V3": "#ef6c00"}
RES_CODE = {"100R": "brown-black-brown (5-band: brown-black-black-black)",
            "1k": "brown-black-red (5-band: brown-black-black-brown)",
            "10k": "brown-black-orange (5-band: brown-black-black-red)"}

# ---------------------------------------------------------------- per-board build facts
INFO = {
    "M": dict(
        title="Board M – mains (fuse, varistor, IRM-10-5 5 V supply)  –  BUILD THIS ONE FIRST",
        board="Perfboard 2.54 mm, double-sided plated: cut 24 x 15 holes (61.0 x 38.1 mm), then cut the lower-right block off\n"
              "(columns 11-24, rows 1-4) -> L-shape. Always cut through the MIDDLE between two hole rows.\n"
              "LaskaKit 50x70 (24 x 18, silk 1-24 / A-R): column = silk number, row 1 = silk D ... row 15 = silk R.\n"
              "So: cut off rows A-B-C and both strips of long edge pads, then the block silk 11-24 x D-G.",
        parts=[
            ("F1", "Bulgin FX0330 fuse holder 5x20 + fuse T 500 mA (0218.500MXP)", "legs (1,12) + (5,12), side tab (3,6)", "LYING FLAT, knob DOWN (hangs ~1.3 mm over the bottom edge); solder BOTH legs"),
            ("RV1", "Varistor S10K275 (blue disc), not polarised", "(2,14) + (5,14)", "standing, either way round; disc parallel to the top edge"),
            ("PS1", "Mean Well IRM-10-5 (230 V -> 5 V 2 A)", "AC/L (8,7), AC/N (8,11), -V (23,7), +V (23,10)",
             "LABEL UP, text upside-down, AC end left; do not drill the holes - the pins fit"),
            ("MNT", "Nylon M3 x 6 screw + nylon M3 nut (LaskaKit kit)", "hole (8,3) drilled 3.2 mm", "screw from the top into the tray pin, nut sits in the pin's hex pocket"),
            ("TIE", "Nylon cable tie <= 3.0 mm wide, ~200 mm", "notch under cols 15-18 (row 5)", "over the IRM, round the board's top edge, through the notch and the tray slot"),
            ("Tray", "tray-M.stl on 3 x nylon M-F spacer M3 x 10 + 3 nylon nuts (studs cut to ~4 mm!)", "backplate M1-M3", "spacers: M3 x 8 countersunk from behind the backplate"),
        ],
        leads={
            "J1L": ("L1 in", "from SA-M3 terminal 15 (L1)", "18 AWG brown, ~20 cm, cable 4"),
            "J1N": ("N in", "from the N bridge (former PE bar)", "18 AWG blue, ~20 cm, cable 5"),
            "J2L": ("ZMPT L", "to ZMPT101B screw terminal (L)", "18 AWG brown, ~20 cm, cable 6"),
            "J2N": ("ZMPT N", "to ZMPT101B screw terminal (N)", "18 AWG blue, ~20 cm, cable 6"),
            "J3+": ("5V +", "to board A pad P+ (23,15)", "22 AWG red, ~10 cm, cable 7"),
            "J3-": ("5V -", "to board A pad P- (23,14)", "22 AWG black, ~10 cm, cable 7"),
        },
        lead_note="18 AWG does not fit the 1.0 mm holes: solder a clipped component leg in as a post and wrap the lead round it (or thin the strands). Never drill the holes.",
        wire_note="18 AWG for the mains links, 22 AWG for W1/W2 (5 V)",
        steps=[
            "1  Cut the board to the L-shape (grey 'CUT OFF' block). File the edges; no copper burrs.",
            "2  Drill hole (8,3) to 3.2 mm (mount screw). Cut the cable-tie notch into the bottom edge under holes 15-18 of row 5.",
            "3  Test-fit F1, RV1 and PS1 together, nothing soldered.",
            "4  Leave EMPTY: (1,1), (1,15), (24,15) = tray posts underneath; the 3 x 3 holes round (8,3); columns 15-20 (isolation band).",
            "5  Solder F1 (both bracket legs + the side tab), then RV1, then PS1 - from the solder side; clip RV1 legs to ~2 mm.",
            "6  Lay the insulated wires W1-W9 on the SOLDER side, each end soldered along its pin.",
            "7  Solder the 6 flying leads (see the lead note), tie them to the tray close to the board (strain relief).",
            "8  Multimeter, no mains: L1 in -> F1 -> IRM AC/L; N in -> IRM AC/N; L1 in to N in = open with the fuse out; 5V+ to 5V- not short.",
            "9  First mains test only with the board fixed in the box or fully covered: 5.0 V at 5V+/5V-.",
            "10 Nylon nut into tray-M's pin pocket (from below), tray onto its 3 spacers, board on the tray, M3 x 6 screw, cable tie.",
        ],
        warn="MAINS BOARD: all copper in cols 1-14 is live at 230 V. Keep cols 15-20 bare. No bare wire links - insulated wire only. "
             "First power-up only through the fuse, with the board fixed in the box or fully covered.",
        mount_text="DRILL Ø3.2 here\nnylon M3 x 6 screw\n(keep the 3x3 holes\naround it empty)",
        stack=[("backplate (M3x8 csk from behind)", 3.9, "#9e9e9e"), ("nylon M-F spacer M3x10", 10.0, "#fff9c4"),
               ("tray-M 3 mm (nylon nut on the stud)", 3.0, "#90caf9"), ("tray pin / posts 3 mm", 3.0, None),
               ("board M", 1.6, "#e8d2a6")],
        stack_note="Red = nylon M3 x 6 through hole (8,3) into the tray pin; its nut sits in the pin's hex pocket.",
        labels={"F1": ("F1 fuse holder, lying\nknob DOWN", 90), "RV1": ("RV1 varistor S10K275", 0),
                "PS1": ("PS1  Mean Well IRM-10-5\nLABEL UP\n(plastic body may cover the band)", 0)},
    ),
    "A": dict(
        title="Board A – nanoESP32-C6 controller + current / voltage inputs  (low voltage only)",
        board="Perfboard 2.54 mm, double-sided plated: cut 23 x 16 holes (58.4 x 40.6 mm), plain rectangle.\n"
              "LaskaKit 50x70 (24 x 18, silk 1-24 / A-R), same orientation as board M: column = silk number,\n"
              "row 1 = silk C ... row 16 = silk R.  So: cut off silk column 24, rows A-B and both strips of long edge pads.",
        parts=[
            ("U1", "LaskaKit nanoESP32-C6 on its own male pin headers, plugged flat into the board", "rows 2 + 12, columns 5-19",
             "headers first, module LAST (steps 6 + 11); USB-C RIGHT, 5V in column 19 (next to the USB), GND in column 5"),
            ("R3-R5", "100 Ω (CT burdens) x3, " + RES_CODE["100R"], "row 15: (3,15)-(6,15), (7,15)-(10,15), (11,15)-(14,15)", "lying flat"),
            ("R6-R8", "1 kΩ (ADC series) x3, " + RES_CODE["1k"], "row 13: (3,13)-(6,13), (7,13)-(10,13), (11,13)-(14,13)", "lying flat"),
            ("R1, R2", "10 kΩ (1.65 V bias divider) x2, " + RES_CODE["10k"], "row 16: (15,16)-(18,16), (19,16)-(22,16)", "lying flat"),
            ("R9", "1 kΩ (ZMPT output series), " + RES_CODE["1k"], "row 1: (9,1)-(12,1)", "lying flat"),
            ("C1", "100 µF / 35 V electrolytic AISHI ERS1VM101E12OT (LaskaKit), lying flat towards the right", "+ (15,14), - (15,13)",
             "POLARISED: stripe (-) leg in (15,13); body pushed up against R1/R2, clear of the header row (the module edge comes there)"),
            ("MNT", "2 x self-tapping screw ST2.9 x 6.5, PAN head (head <= 2.2 mm high)", "(3,2) + (22,11) drilled 3.0 mm", "into the tray pins; (22,11) sits under the module: screw it in BEFORE the module goes on"),
            ("Tray", "tray-A.stl on 3 x spacer M3 x 30", "backplate A1-A3", "plate -> spacer: M3 x 8 csk from behind; tray -> spacer: M3 x 6 csk from the top"),
        ],
        leads={
            **{f"CT{k}a": (f"CT{k} a", f"CT on L{k}, pin 1 (comes over the top edge)", "26 AWG, ~6 cm") for k in (1, 2, 3)},
            **{f"CT{k}b": (f"CT{k} b", f"CT on L{k}, pin 2", "26 AWG, ~6 cm") for k in (1, 2, 3)},
            "ZV": ("ZMPT VCC", "ZMPT101B module VCC", "26 AWG, ~12 cm, Dupont female at the module"),
            "ZG": ("ZMPT GND", "ZMPT101B module GND", "26 AWG, ~12 cm, Dupont female"),
            "ZO": ("ZMPT OUT", "ZMPT101B module OUT", "26 AWG, ~12 cm, Dupont female"),
            "P+": ("5V in +", "from board M '5V +' (22 AWG red)", "soldered at both ends"),
            "P-": ("5V in -", "from board M '5V -' (22 AWG black)", "soldered at both ends"),
            "D5": ("disp 5V", "display P1 5V", "22 AWG, ~40 cm, 4-pin inline plug near board A"),
            "DG": ("disp GND", "display P1 GND", "22 AWG, same cable"),
            "DT": ("disp TX", "display P4 IO17 (display TX) -> ESP RX", "26 AWG, same cable"),
            "DR": ("disp RX", "display P4 IO18 (display RX) <- ESP TX", "26 AWG, same cable"),
            **{f"L{i}": (f"link {i}", f"board B pad L{i}", "~6 cm; an 11-way strip of ribbon cable is ideal") for i in range(1, 12)},
        },
        lead_note="CT polarity: pin 1 -> 'a', pin 2 -> 'b'. If a current later reads negative, swap it in software, no resoldering.",
        wire_note="26-28 AWG for all, 5V + GND too (< 1 A, short runs)",
        tags={"ZV": "ZV", "ZG": "ZG", "ZO": "ZO", "P+": "P+", "P-": "P-", "D5": "D5", "DG": "DG", "DR": "DR", "DT": "DT"},
        steps=[
            "1  Cut 23 x 16 holes (see BOARD). File the edges.",
            "2  Drill (3,2) and (22,11) to 3.0 mm. Leave EMPTY: posts (23,1), (1,16), (23,16) and the 3 x 3 holes round both mounts.",
            "3  Resistors first, flat on the board: R3-R5 100 Ω, R6-R8 1 kΩ, R1/R2 10 kΩ, R9 1 kΩ - check each with the meter.",
            "4  All solder bridges (S list): one blob joining the two neighbouring pads (solder side).",
            "5  C1 (100 µF) lying flat to the right, stripe (-) leg in (15,13); keep its body off the header strip.",
            "6  HEADERS ONLY (no module yet): two 15-pin strips into rows 2 + 12, cols 5-19, short pins down, plastic on the board.",
            "   Push the module on loosely to hold them straight, solder the 30 pins UNDERNEATH, pull the module off again.",
            "7  Lay the wires on the SOLDER side in the order of the list (26-28 AWG, 5V/GND included).",
            "8  Flying leads: links L1-L11 (ribbon strip), CT pairs, ZMPT (Dupont at the module), display cable (inline plug).",
            "9  Meter, no power: 5V to GND and 3V3 to GND not short.",
            "10 Tray-A on its 3 x M3x30 spacers (M3 x 6 csk from the top). Board on the tray, BOTH self-tapping screws in now:",
            "   the (22,11) head ends up UNDER the module's USB end (pan head max 2.2 mm high; the module sits 2.5 mm up).",
            "11 Module onto the headers, USB-C right (5V pins in column 19 next to the USB, GND in column 5), solder the 30 pins from the TOP.",
            "12 USB power only (no board M yet): the module boots; the R1/R2 midpoint reads ~1.65 V.",
        ],
        warn="Low voltage only (5 V / 3.3 V). The CT leads are isolated from the mains by the CTs; the ZMPT module isolates the voltage input.",
        mount_text="DRILL Ø3.0\nself-tapping screw\n(keep 3x3 free)",
        stack=[("backplate (M3x8 csk from behind)", 3.9, "#9e9e9e"), ("spacer M3x30", 30.0, "#e0e0e0"),
               ("tray-A 2.5 mm (M3x6 csk into the spacer)", 2.5, "#90caf9"), ("tray pin / posts 1.5 mm", 1.5, None),
               ("board A", 1.6, "#e8d2a6")],
        stack_note="Red = self-tapping screw through (3,2) / (22,11) into the tray pin. The CTs sit under board A, between the spacers.",
        labels={"U1": ("U1  nanoESP32-C6\nUSB-C  -->", 0), "C1": ("C1 100µF", 0)},
    ),
    "B": dict(
        title="Board B – relay inputs (4 x 1k), watchdog (74HC123 + IRLZ44N + BC327 high-side), cabin sensor jack, door input",
        board="Perfboard 2.54 mm: cut a blank 34 columns x 15 rows = the drawing's columns 1-33 PLUS one spare column left of column 1,\n"
              "rows 1-14 PLUS one spare row above row 14 (light strip in the drawing) - the corner mount (1,14) needs that material round its hole.\n"
              "Then cut the upper-right corner off (columns 26-33, rows 11-14 and the spare row above them): the SA-M3's big capacitor + ribbon plug go there.\n"
              "Copper on one side only? That side is the SOLDER side (wires, bridges); parts go on the bare side.",
        parts=[
            ("U2", "74HC123 in a DIP16 socket", "pin 1 = (14,2), pins 1-8 along row 2, 9-16 back along row 5", "notch / dot to the LEFT (column 14)"),
            ("Q1", "IRLZ44N lying on its tab, label up, legs bent down", "G (22,7), D (23,7), S (24,7)", "Kapton tape under the tab; the holes under it stay empty"),
            ("Q2", "BC327 PNP (TO-92)", "C (26,7), B (27,7), E (28,7)", "check C-B-E on its print; R13 10k standing (28,8)-(27,8), R14 1k standing (27,9)-(26,9)"),
            ("RS1-RS4", "1 kΩ x4, standing under J1, " + RES_CODE["1k"], "(15,8)-(15,11), (17,8)-(17,11), (18,8)-(18,11), (19,8)-(19,11)", "light / L1 / L2 / L3 relay inputs (J1 rows 4 / 6 / 7 / 8)"),
            ("J1", "2 x 8 box header for the ribbon to the SA-M3", "T1-T8 = (12..19,13), B1-B8 = (12..19,12)", "new 16-wire 1.27 mm cable, IDC plug at both ends: the RED wire (row 1 = GND) on column 12 here and on the SA-M3 header pins next to its big capacitor. Ignore the plug triangles; check (12,13) beeps to that capacitor's minus"),
            ("J2", "RJ12 6P6C PCB jack, opening flush with the lower board edge (the cable comes up from under the box)", "1 (5,7), 2 (5,8), 3 (4,7), 4 (4,8), 5 (3,7), 6 (3,8)", "BEFORE soldering: find contact 1 with a meter + a plugged cable, it must land on (5,7). Bend the legs into the holes, cut the pegs, glue the body"),
            ("J3", "door terminal 5.08 mm 2-pole (WJ500V)", "(9,2) + (11,2)", "wire openings to the lower edge"),
            ("D2", "TVS P6KE6.8A - POLARISED: band = K", "K (9,4), A (9,8)", "door line only. NO TVS on the cabin sensor line (kills 1-Wire)"),
            ("10k", "R2-R6, R11, R12 = 10 kΩ x7, " + RES_CODE["10k"], "R2 (22,3)-(22,6), R3 (13,4)-(13,7), R4 (28,2)-(31,2), R5 (31,3)-(28,3), R6 (28,4)-(31,4), R11 (12,4)-(12,7), R12 (23,2)-(23,5)", "lying flat"),
            ("others", "R7 5.6 kΩ (green-blue-red), R1 + R10 1 kΩ, R8 4.7 kΩ (yellow-violet-red), R9 100 Ω", "R7 (31,5)-(28,5), R1 (18,7)-(21,7), R10 (11,4)-(11,7), R8 (10,8)-(13,8), R9 (10,9)-(13,9)", "lying flat. R7 never above 5.6 k: the SA-M3 rail is ~19 V, up to 21 V"),
            ("C", "C1 100 µF 35 V electrolytic standing (POLARISED), C2 + C3 100 nF ceramic", "C1 + (15,7) - (16,7);  C2 (19,6)-(21,6);  C3 (13,2)-(13,3)", "C1 stripe (-) leg into (16,7)"),
            ("MNT", "2 x self-tapping screw ST2.9 x 6.5", "(1,14) + (30,9) drilled 3.0 mm", "into the tray pins; (1,14) only with the spare column + row left on"),
            ("Tray", "tray-B.stl on the 3 relay tops (foam pad) + 2 x spacer M3 x 25 at its right end", "backplate B1, B2", "tray -> spacer: M3 x 6 csk from the top"),
        ],
        leads={f"L{i}": (f"link {i}", f"board A pad 'link {i}' (1,{i + 2})", "26 AWG ~8 cm; L1 = 3V3 ... L10 = GND, L11 = 5V") for i in range(1, 12)},
        lead_note="Board A's link pads run up its left edge (L1 at the bottom); B's run along its bottom edge (L1 at the left). Keep the 11 wires in order (ribbon strip).",
        wire_note="26-28 AWG; the SA-M3 rail (VRAW, VRAW_F, COIL_SUP) and GND 22-24 AWG",
        steps=[
            "1  Cut the blank (see BOARD), then the upper-right corner. File the edges.",
            "2  Drill (30,9) to 3.0 mm; (1,14) sits ~1 mm from the edge: file an open 3.0 mm slot from the edge instead. Leave EMPTY: posts (1,1), (30,4), (25,14); the 3 x 3 round both mounts; the holes under Q1's tab.",
            "3  Resistors (check each with the meter), RS1-RS4 standing, D2 with the band on K (9,4).",
            "4  Solder bridges (S list): one blob joining the two neighbouring pads, solder side.",
            "5  U2 socket (notch LEFT), C2, C3, C1 (stripe leg in (16,7)), Q2 + R13 + R14.",
            "6  J3 door terminal, J2 RJ12 (contact 1 on (5,7)!), J1 box header. Q1 last: Kapton under it, legs bent down.",
            "7  Lay the wires on the solder side in the order of the list.",
            "8  Link leads L1-L11 into (19..29,1), ~8 cm, in order. At fitting: solder each to board A's 'link n' pad.",
            "9  Meter, no power: 3V3-GND, 5V-GND, VRAW-GND, VRAW_F-GND, COIL_SUP-GND not short; J2 contact 4 (4,8) to contact 6 (3,8) OPEN.",
            "10 74HC123 into its socket (notch LEFT). Bench: ESP running -> Q1 gate ~3 V; ESP held in reset (BOOT/EN) -> gate 0 V.",
            "11 Foam pad on the 3 relay tops, tray-B on them + its 2 spacers (M3 x 6 csk), board on the tray with the 2 screws.",
            "12 First live test (heater breaker OFF): ribbon + cabin sensor plugged, J1 row 3 (14,12) reads ~19 V to GND, the display's service page clicks light / L1 / L2 / L3.",
        ],
        warn="SA-M3 rail (~19 V unregulated) + 5 V / 3.3 V only - no mains on this board. Do not short J1 rows 2/3 to GND.",
        mount_text="DRILL Ø3.0\nself-tapping screw\n(keep 3x3 free)",
        stack=[("backplate (M3x8 csk from behind)", 3.9, "#9e9e9e"), ("spacer M3x25 (right end); left: tray on the relay tops", 25.0, "#e0e0e0"),
               ("tray-B 2.5 mm (M3x6 csk into the spacers)", 2.5, "#90caf9"), ("tray pin / posts 1.5 mm", 1.5, None),
               ("board B", 1.6, "#e8d2a6")],
        stack_note="Red = self-tapping screw through (1,14) / (30,9) into the tray pin.",
        labels={"Q2": ("Q2 BC327", 0), "U2": ("U2 74HC123", 0), "Q1": ("Q1 IRLZ44N\nlying, label up", 90), "J1": ("J1 2x8 box header", 0),
                "J2": ("J2 RJ12\nopening at the lower edge", 0), "J3": ("J3 door", 0), "C1": ("C1\n100µ", 0), "C2": ("C2", 0), "C3": ("C3", 0),
                "D2": ("D2 TVS", 0)},
        pinrow_parts={"U2", "J1"},
        margin=dict(left=1, top=1, top_cols=25),
    ),
}


def _netcolours(nets):
    g.COLORS.clear()
    for n in sorted(nets):
        g.netcol(n)
    return lambda n: NETCOL.get(n) or g.netcol(n)


def build(k):
    b = bd.BOARDS[k]
    info = INFO[k]
    g.SPOTS.update(g.spacer_spots())
    pins, wires, bridges, probs, _ = g.route_board(k, b)
    if probs:
        raise SystemExit("\n".join(probs))
    col_of = _netcolours({p[2] for p in pins if p[2]})
    W, H = b["cols"], b["rows"]
    WM, HM = W * P, H * P
    rects = bd.rects(b)
    rests = bd.rests(b)
    mounts = b.get("mounts", [])
    tie = b.get("tie")
    wires = sorted(wires, key=lambda w: (w[0], w[1][:2]))
    wid = {id(w): f"W{i + 1}" for i, w in enumerate(wires)}
    bridges = sorted(bridges, key=lambda x: (x[0], x[1][:2]))
    pads = {c["ref"]: c for c in b["comps"] if c["kind"] == "pad"}
    parts = [c for c in b["comps"] if c["kind"] != "pad"]
    is_res = lambda cp: cp["ref"].startswith("R") and len(cp["pins"]) == 2 and cp["ref"] not in ("RV1",)
    is_mod = lambda cp: cp["ref"] in info.get("pinrow_parts", {"U1"})

    def hc(c, r):
        return (c - 0.5) * P, (r - 0.5) * P

    # ------------------------------------------------ figure size from content
    FW = 24.0
    xr, yr = WM + 30, HM + 26
    stacked = W > 28                      # wide board (B): views above each other, full width -> ~2x larger
    pan_w = FW * (0.97 if stacked else 0.485)
    pan_h = pan_w * yr / xr
    S = 0.8 if stacked else 1.0           # line / label weight relative to the board scale
    lh = 0.205
    nl_left = 5 + len(info["board"].split("\n")) + 2 * len(info["parts"]) + 3 + len(info["leads"]) + 3
    nl_right = 3 + len(wires) + len(bridges) + 3 + len(info["steps"]) + 12
    FH = 1.95 + (2 * pan_h + 0.35 if stacked else pan_h) + 0.5 + max(nl_left, nl_right) * lh + 0.4
    fig = plt.figure(figsize=(FW, FH), dpi=80)

    def ftext(xin, yin_top, s, **kw):      # position in inches from the top-left corner
        fig.text(xin / FW, 1 - yin_top / FH, s, va="top", **kw)

    ftext(0.35, 0.25, info["title"], fontsize=22, weight="bold")
    ftext(0.35, 0.7, info["warn"], fontsize=12, color="#c62828", weight="bold")
    ftext(0.35, 1.0, "Holes are named (column, row): column 1 = LEFT and row 1 = BOTTOM when the components face you. "
                      "The solder view is mirrored - column numbers run right-to-left there, exactly as the board lies when you flip it.",
          fontsize=12)

    def panel(ax, mirror):
        X = (lambda u: WM - u) if mirror else (lambda u: u)
        sgn = -1 if mirror else 1
        ax.set_aspect("equal")
        ax.set_xlim(-15, WM + 15)
        ax.set_ylim(-13, HM + 13)
        ax.axis("off")
        ax.add_patch(Rectangle((min(X(0), X(WM)), 0), WM, HM, fc="#bdbdbd", ec="#757575", hatch="//", lw=1, zorder=0))
        for (u0, u1, v0, v1) in rects:
            ax.add_patch(Rectangle((min(X(u0), X(u1)), v0), u1 - u0, v1 - v0, fc="#f3e3c3" if not mirror else "#e8d2a6",
                                   ec="#5d4037", lw=2.5, zorder=1))
        mg = info.get("margin")
        if mg:
            for (u0, u1, v0, v1) in [(-mg["left"] * P, 0, 0, HM + mg["top"] * P), (-mg["left"] * P, mg["top_cols"] * P, HM, HM + mg["top"] * P)]:
                ax.add_patch(Rectangle((min(X(u0), X(u1)), v0), u1 - u0, v1 - v0, fc="#fff3d6", ec="#5d4037", lw=1.2, ls="--", zorder=0.9))
            ax.text(X(mg["top_cols"] * P / 2), HM + mg["top"] * P / 2, "spare row - leave it on (material for the (1,14) mount)",
                    ha="center", va="center", fontsize=8, color="#5d4037", zorder=2)
        for (u0, u1, v0, v1) in b.get("cuts", []):
            ax.text(X(u1 - 6), v0 + 2.2, "CUT OFF", ha="center", va="center", fontsize=13, weight="bold",
                    color="#424242", zorder=2, bbox=dict(fc="white", ec="none", alpha=0.7))
        if b.get("zones"):
            c0, c1 = b["zones"]["mains"][1] + 1, b["zones"]["selv"][0] - 1
            r0 = tie[2] if tie else 1
            xa, xb = sorted((X((c0 - 1) * P), X(c1 * P)))
            ax.add_patch(Rectangle((xa, (r0 - 1) * P), xb - xa, HM - (r0 - 1) * P, fc="white", alpha=0.55, ec="#c62828",
                                   ls="--", lw=1.5, zorder=2))
            ax.text((xa + xb) / 2, HM - 1.3, "ISOLATION BAND - no copper", ha="center", va="top", fontsize=8.5,
                    color="#c62828", weight="bold", zorder=6)
            ax.text((X(0) + X((c0 - 1) * P)) / 2, -11.5, "230 V side (cols 1-14)", ha="center", fontsize=10, color="#c62828", weight="bold")
            ax.text((X(c1 * P) + X(WM)) / 2, -11.5, "5 V side (21-24)", ha="center", fontsize=10, color="#2e7d32", weight="bold")
        for c in range(1, W + 1):
            u, _ = hc(c, 1)
            ax.text(X(u), HM + 1.6 + (info.get("margin", {}).get("top", 0) * P if c <= info.get("margin", {}).get("top_cols", 0) else 0),
                    str(c), ha="center", va="bottom", fontsize=9, color="#555")
            ax.text(X(u), -1.6, str(c), ha="center", va="top", fontsize=9, color="#555")
        for r in range(1, H + 1):
            _, v = hc(1, r)
            ax.text(min(X(0), X(WM)) - 1.5 - (info.get("margin", {}).get("left", 0) * P if not mirror else 0), v, str(r), ha="right", va="center", fontsize=9, color="#555")
            ax.text(max(X(0), X(WM)) + 1.5 + (info.get("margin", {}).get("left", 0) * P if mirror else 0), v, str(r), ha="left", va="center", fontsize=9, color="#555")
        used = {(p[0], p[1]): p for p in pins}
        for c in range(1, W + 1):
            for r in range(1, H + 1):
                if bd.hole_ok(b, c, r):
                    u, v = hc(c, r)
                    ax.add_patch(Circle((X(u), v), 0.85, fc="#d4b98a" if (c, r) not in used else "#c9a227",
                                        ec="#8d6e63", lw=0.6, zorder=3))
                    ax.add_patch(Circle((X(u), v), 0.35, fc="white", ec="none", zorder=3))
        for (c, r) in rests:
            u, v = hc(c, r)
            ax.add_patch(Circle((X(u), v), 1.5, fc="#90a4ae", ec="#37474f", lw=1.2, zorder=4))
            ax.text(X(u), v, "P", ha="center", va="center", fontsize=8, weight="bold", color="white", zorder=6)
        for (c, r) in mounts:
            u, v = hc(c, r)
            ax.add_patch(Rectangle((X(u) - 1.5 * P, v - 1.5 * P), 3 * P, 3 * P, fc="#eceff1", ec="#546e7a", ls=":", zorder=4))
            ax.add_patch(Circle((X(u), v), 1.6, fc="white", ec="#c62828", lw=2.5, zorder=5))
            ax.text(X(u), v, "M", ha="center", va="center", fontsize=8, weight="bold", color="#c62828", zorder=6)
        if tie:
            c0, c1, r = tie
            xa, xb = sorted((X(hc(c0, r)[0] - 1.27), X(hc(c1, r)[0] + 1.27)))
            v = hc(c0, r)[1]
            edge = (r - 1) * P
            ax.add_patch(Rectangle((xa, edge - 0.3), xb - xa, v + 1.5 - edge + 0.3, fc="white", ec="black", lw=2, zorder=5))
            ax.annotate("NOTCH 10 wide x 3 deep\n(cable tie)", ((xa + xb) / 2, edge + 1), ((xa + xb) / 2 + 6 * sgn, edge - 4.5),
                        ha="center", va="top", fontsize=8.5, weight="bold", zorder=8, arrowprops=dict(arrowstyle="->"))
        # parts: outline on both sides (dashed under the board), labels on the component side
        for cp in parts:
            u0, v0, u1, v1 = cp["body"]
            xa, xb = sorted((X(u0), X(u1)))
            if cp["kind"] == "solder":            # part on the solder side: only in the solder view, solid
                if mirror:
                    ax.add_patch(Rectangle((xa, v0), xb - xa, v1 - v0, fc="#ffcc80", ec="#e65100", lw=1.2, alpha=0.55, zorder=6.8))
                    ax.text((xa + xb) / 2, v0 - 0.6, f"{cp['ref']} {cp['label']}", ha="center", va="top", fontsize=8,
                            weight="bold", color="#e65100", zorder=8, bbox=dict(fc="white", ec="#e65100", lw=0.5, pad=0.2))
                continue
            ax.add_patch(Rectangle((xa, v0), xb - xa, v1 - v0, fc="#78909c", alpha=0.22 if not mirror else 0.06,
                                   ec="#263238", lw=1.2 if not mirror else 0.6, ls="-" if not mirror else "--", zorder=4))
            if mirror:
                continue
            cx, cy = (xa + xb) / 2, (v0 + v1) / 2
            if is_res(cp):
                horiz = (v1 - v0) < (u1 - u0)
                ax.text(cx, cy, f"{cp['ref']} {cp['label']}", ha="center", va="center", fontsize=8.5, zorder=7,
                        rotation=0 if horiz else 90, bbox=dict(fc="white", ec="#9e9e9e", lw=0.4, pad=0.2))
            else:
                lab, rot = info["labels"].get(cp["ref"], (cp["ref"], 0))
                ax.text(cx, cy + (2.0 if is_mod(cp) and cp["ref"] == "U1" and k == "A" else 0), lab, ha="center", va="center", rotation=rot, fontsize=10.5,
                        weight="bold", zorder=7, bbox=dict(fc="white", ec="none", alpha=0.75, pad=0.5))
        if mirror:
            for (net, a, z, path) in wires:
                pts = [((n[0] / 2 - 0.5) * P, (n[1] / 2 - 0.5) * P) for n in path]
                ax.plot([X(p[0]) for p in pts], [p[1] for p in pts], color="white", lw=4.2 * S, solid_capstyle="round", zorder=4.5)
                ax.plot([X(p[0]) for p in pts], [p[1] for p in pts], color=col_of(net), lw=2.4 * S, solid_capstyle="round", zorder=4.6)
            for i, (net, a, z) in enumerate(bridges):
                (ua, va_), (ub, vb) = hc(a[0], a[1]), hc(z[0], z[1])
                ax.plot([X(ua), X(ub)], [va_, vb], color="#424242", lw=7 * S, solid_capstyle="round", zorder=6.5)
                ax.plot([X(ua), X(ub)], [va_, vb], color=col_of(net), lw=4 * S, solid_capstyle="round", zorder=6.6)
                ax.text((X(ua) + X(ub)) / 2 + 1.6 * sgn, (va_ + vb) / 2, f"S{i + 1}", fontsize=7.5, zorder=8,
                        ha="left" if not mirror else "right", va="center", color="#212121",
                        bbox=dict(fc="#fff59d", ec="#9e9e9e", lw=0.4, pad=0.15))
            for w in wires:
                net, a, z, path = w
                pts = [((n[0] / 2 - 0.5) * P, (n[1] / 2 - 0.5) * P) for n in path]
                m = pts[len(pts) // 2]
                ax.text(X(m[0]), m[1], wid[id(w)], ha="center", va="center", fontsize=7.5, color="white",
                        zorder=7, bbox=dict(boxstyle="round,pad=0.12", fc=col_of(net), ec="white", lw=0.5))
        # pins / pads
        for p in pins:
            c, r, net, ref, pn = p
            u, v = hc(c, r)
            colr = col_of(net) if net else "#bdbdbd"
            cp = next((q for q in parts if q["ref"] == ref), None)
            ax.add_patch(Circle((X(u), v), 0.8, fc=colr, ec="black", lw=0.6, zorder=6))
            if ref in pads:
                ax.add_patch(Circle((X(u), v), 1.3, fc="none", ec=colr, lw=1.3, zorder=6))
                lab = info.get("tags", {}).get(ref, info["leads"][ref][0])
                if c == 1:                                     # left edge: label outside, horizontal
                    ax.text(X(u) - 2.0 * sgn, v, lab, ha="right" if not mirror else "left", va="center", fontsize=8,
                            zorder=8, bbox=dict(fc="white", ec=colr, lw=0.5, pad=0.2))
                else:
                    up = r > H / 2
                    rot = (60 if up else -60) * sgn
                    ax.text(X(u) + 1.1 * sgn, v + (1.1 if up else -1.1), lab, ha="left" if not mirror else "right",
                            va="bottom" if up else "top", fontsize=8, zorder=8, rotation=rot, rotation_mode="anchor",
                            bbox=dict(fc="white", ec=colr, lw=0.5, pad=0.2))
            elif cp is not None and is_mod(cp) and not mirror:
                top_row = r > (cp["body"][1] + cp["body"][3]) / 2 / P
                ax.text(X(u), v + (-1.5 if top_row else 1.5), pn, ha="center", va="top" if top_row else "bottom", rotation=90,
                        fontsize=7, weight="bold" if net else "normal", color="black" if net else "#9e9e9e", zorder=8)
            elif cp is not None and not is_res(cp) and not is_mod(cp):
                ax.text(X(u) + 1.4 * sgn, v + 1.2, f"{ref}.{pn}", ha="left" if not mirror else "right", va="bottom", fontsize=7.5,
                        zorder=8, bbox=dict(fc="white", ec=colr, lw=0.5, pad=0.15, alpha=0.9))
        ax.set_title(("COMPONENT SIDE (top) - parts sit here; grey boxes = part bodies, coloured dots = their pins"
                      if not mirror else
                      f"SOLDER SIDE (bottom, flipped left<->right) - wires W1-W{len(wires)}"
                      + (f" and bridges S1-S{len(bridges)}" if bridges else "")),
                     fontsize=14, weight="bold", loc="left")

    top = 1.75
    if stacked:
        ax1 = fig.add_axes([0.015, 1 - (top + pan_h) / FH, 0.97, pan_h / FH])
        ax2 = fig.add_axes([0.015, 1 - (top + 2 * pan_h + 0.35) / FH, 0.97, pan_h / FH])
    else:
        ax1 = fig.add_axes([0.005, 1 - (top + pan_h) / FH, 0.485, pan_h / FH])
        ax2 = fig.add_axes([0.505, 1 - (top + pan_h) / FH, 0.485, pan_h / FH])
    panel(ax1, False)
    panel(ax2, True)
    y = top + (2 * pan_h + 0.35 if stacked else pan_h) + 0.05
    ftext(0.35, y, "Legend:  gold hole = used   ·   coloured dot = pin / wire end (colour = net)   ·   ringed dot = flying lead   ·   "
                   "grey P = tray support post underneath: leave EMPTY   ·   red M = mount hole: " + info["mount_text"].replace("\n", " ")
          + ("   ·   yellow S = solder bridge" if bridges else ""), fontsize=11)
    y0 = y + 0.45

    # ------------------------------------------------ left column: board, parts, leads
    y = y0
    ftext(0.35, y, "BOARD", fontsize=13, weight="bold"); y += 0.28
    ftext(0.35, y, info["board"], fontsize=10.5); y += lh * len(info["board"].split("\n")) + 0.25
    ftext(0.35, y, "PARTS", fontsize=13, weight="bold"); y += 0.28
    for ref, what, where, note in info["parts"]:
        ftext(0.35, y, ref, fontsize=10.5, weight="bold")
        ftext(1.25, y, what, fontsize=10.5)
        ftext(1.25, y + lh, f"holes: {where}   -   {note}", fontsize=9.5, color="#424242")
        y += 2 * lh + 0.03
    y += 0.15
    ftext(0.35, y, "FLYING LEADS (soldered in; the other end is connected at fitting)", fontsize=13, weight="bold"); y += 0.28
    for ref, (lab, dest, wire) in info["leads"].items():
        p = next(pp for pp in pins if pp[3] == ref)
        fig.patches.append(Rectangle((0.35 / FW, 1 - (y + 0.15) / FH), 0.14 / FW, 0.13 / FH, fc=col_of(p[2]),
                                     transform=fig.transFigure, figure=fig))
        tag = info.get("tags", {}).get(ref)
        ftext(0.55, y, (f"{tag} = " if tag else "") + f"{lab}  ({p[0]},{p[1]})", fontsize=10.5, weight="bold")
        ftext(3.0, y, f"{dest}   [{wire}]", fontsize=10.5)
        y += lh
    ftext(0.35, y + 0.05, info["lead_note"], fontsize=9.5, color="#424242", style="italic")

    # ------------------------------------------------ right column: wires, bridges, steps, stack
    xr0 = FW * 0.55
    y = y0
    ftext(xr0, y, f"WIRES ON THE SOLDER SIDE ({info['wire_note']})", fontsize=13, weight="bold"); y += 0.28

    def nm(pp):
        return info["leads"][pp[3]][0] if pp[3] in pads else f"{pp[3]}.{pp[4]}"
    for w in wires:
        net, a, z, path = w
        L = (len(path) - 1) * P / 2
        fig.patches.append(Rectangle((xr0 / FW, 1 - (y + 0.15) / FH), 0.14 / FW, 0.13 / FH, fc=col_of(net),
                                     transform=fig.transFigure, figure=fig))
        ftext(xr0 + 0.2, y, f"{wid[id(w)]:4s} {net:11s} {nm(a)} ({a[0]},{a[1]})  ->  {nm(z)} ({z[0]},{z[1]})   ~{L + 8:.0f} mm",
              fontsize=9.8, family="monospace")
        y += lh
    for i, (net, a, z) in enumerate(bridges):
        ftext(xr0 + 0.2, y, f"S{i + 1:<3d} {net:11s} solder bridge  {nm(a)} ({a[0]},{a[1]})  +  {nm(z)} ({z[0]},{z[1]})",
              fontsize=9.8, family="monospace", color="#5d4037")
        y += lh
    y += 0.2
    ftext(xr0, y, "ORDER OF WORK", fontsize=13, weight="bold"); y += 0.28
    for s in info["steps"]:
        ftext(xr0, y, s, fontsize=9.8)
        y += lh
    y += 0.25
    # side stack
    ax5 = fig.add_axes([xr0 / FW, 1 - (y + 2.0) / FH, 0.3, 1.85 / FH]); ax5.axis("off")
    vis = lambda t: 12.0 if t > 8 else max(t, 3.0)
    total = sum(vis(t) for _, t, _ in info["stack"])
    ax5.set_xlim(0, 100); ax5.set_ylim(-1, total + 2)
    z = 0
    for lab, t, colr in info["stack"]:
        t = vis(t)
        if colr:
            ax5.add_patch(Rectangle((2, z), 30, t, fc=colr, ec="k", lw=0.8))
        else:
            ax5.add_patch(Rectangle((15, z), 5, t, fc="#90caf9", ec="k", lw=0.8))
        ax5.text(36, z + t / 2, lab, fontsize=8.5, va="center")
        z += t
    ax5.plot([17.5, 17.5], [total - 7.5, total + 1.5], "r-", lw=2)
    ax5.set_title("Side view (wall at the bottom, not to scale in height). " + info["stack_note"], fontsize=9, loc="left")

    import pathlib
    out = pathlib.Path(bd.__file__).resolve().parents[2] / "hardware" / f"board-{k}.png"
    fig.savefig(out, dpi=100 if stacked else 80)
    print(out)


if __name__ == "__main__":
    for kk in (sys.argv[1:] or ["M"]):
        build(kk)
