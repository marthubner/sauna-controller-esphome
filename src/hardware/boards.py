"""Perfboard plans for the 7" build - ONE source for the boards, hole by hole.
model/7inch/cover_7.py and brackets_7.py import BOARDS from here; hardware/gen_perfboards.py routes the wires,
checks every connection against the schematic netlist (gen_schematic.py) and draws the soldering plans.

    python hardware/boards.py         -> src/out/boards-7.png (part outlines per board) + overlap checks
    python hardware/gen_perfboards.py -> src/out/perfboard-M/A/B.png + .txt (routing check)

Coordinates: holes (c, r), column 1 = left, row 1 = bottom, seen from the COMPONENT side in the box (front
view). Board-local mm: u = (c - 0.5) * 2.54, v = (r - 0.5) * 2.54. Box position (x0, y0) = lower-left board corner.
Pin key: index or label of the pin in gen_schematic.py (part "sch"), "net:NAME" for wire pads, "lab:TEXT" = no net.
Values: D = datasheet, M = measured, A = assumption (check the part before drilling).
"""
from pathlib import Path

PITCH = 2.54
PCB_T = 1.6


def U(c):
    return (c - 0.5) * PITCH


def comp(ref, label, h, body, pins, sch=None, src="", kind="part"):
    """body = (u0, v0, u1, v1) in board mm; pins = [(c, r, key)]."""
    return dict(ref=ref, label=label, h=h, body=body, pins=pins, sch=sch or ref, src=src, kind=kind)


def res(ref, a, b, value, sch=None, h=2.6, d=2.5):
    """Axial part (0207 resistor, DO-15 TVS) lying flat between holes a and b ((c, r, key), same row or column)."""
    (ca, ra, _), (cb, rb, _) = a, b
    uc, vc = (U(ca) + U(cb)) / 2, (U(ra) + U(rb)) / 2
    L = 7.6 if value.startswith("P6KE") else 6.3
    body = (uc - L / 2, vc - d / 2, uc + L / 2, vc + d / 2) if ra == rb else (uc - d / 2, vc - L / 2, uc + d / 2, vc + L / 2)
    return comp(ref, value, h, body, [a, b], sch=sch, src="D DO-15 Ø3.6 x 7.6" if L > 7 else "D 0207 Ø2.5 x 6.3")


def pad(ref, c, r, net, label, sch=None):
    """Wire pad (cable or flying lead soldered in); sch = schematic connector it stands for."""
    return comp(ref, label, 0.0, (U(c) - 0.9, U(r) - 0.9, U(c) + 0.9, U(r) + 0.9), [(c, r, "net:" + net)], sch=sch or ref, kind="pad")


def dip16(ref, c, r, sch, label):
    """DIP16 in a socket, pin 1 at (c, r), pins 1-8 to the right along row r, 9-16 back along row r + 3."""
    pins = [(c + k, r, f"{k + 1}") for k in range(8)] + [(c + 7 - k, r + 3, f"{9 + k}") for k in range(8)]
    body = (U(c) - 1.27, U(r) - 1.5, U(c + 7) + 1.27, U(r + 3) + 1.5)
    return comp(ref, label, 8.0, body, pins, sch=sch, src="D DIP16 + socket")


# ------------------------------------------------------------------ nanoESP32-C6 pin rows (same module as fbr1 / heating-monitor)
J6 = ["GND", "IO2", "IO3", "TX16", "RX17", "IO15", "IO23", "IO22", "IO21", "IO20", "IO19", "IO18", "IO9", "GND", "5V"]
J1 = ["GND", "3V3", "EN", "IO4", "IO5", "IO6", "IO7", "IO0", "IO1", "IO8", "IO10", "IO11", "IO12", "IO13", "5V"]
ESP_IDX = {"5V": 0, "3V3": 1, "GND": 2, "IO0": 3, "IO1": 4, "IO2": 5, "IO3": 6, "IO6": 7, "IO7": 8,     # A-U1 pin index
           "IO10": 9, "IO11": 10, "IO23": 11, "IO22": 12, "IO21": 13, "IO20": 14, "IO19": 15, "IO18": 16}   # = order of ESP_L + ESP_R in gen_schematic.py
ESP_SPARE = set()                                # all GND / 5V pins used: they are joined inside the module (junctions)       # the module joins them internally: 5V + GND only from the J1 row


def esp(row_j1, pin1_col):
    """Module soldered flat, USB-C to the right: J1 on row_j1, J6 ten rows higher. Seen from the top both rows read
    GND ... 5V from left to right, 5V next to the USB (photo of the real module 2026-12-20): header pin p in column
    pin1_col - 15 + p, i.e. pin 1 (GND) in column pin1_col - 14, pin 15 (5V) in column pin1_col."""
    pins = []
    for p in range(1, 16):
        c = pin1_col - 15 + p
        for row, hdr, names in ((row_j1, "J1", J1), (row_j1 + 10, "J6", J6)):
            n = names[p - 1]
            used = n in ESP_IDX and (hdr, n) not in ESP_SPARE
            pins.append((c, row, ESP_IDX[n] if used else "lab:" + n))
    body = (U(pin1_col - 14) - 8.6, U(row_j1) - 1.3, U(pin1_col) + 12.0, U(row_j1 + 10) + 1.3)   # antenna left, USB-C right (photo)
    return comp("U1", "nanoESP32-C6, soldered flat on its male headers, USB-C right", 7.4, body, pins, sch="A-U1",
                src="A 52x28; h = 2.5 header + 1.6 + 3.3 module")


# ------------------------------------------------------------------ board M: mains (L-shaped)
M_IRM_U0 = U(8) - 3.6                      # AC/L pin 3.6 mm from the left body end -> hole column 8
M_IRM_V1 = 15 * PITCH                      # body top flush with the board edge
M = dict(
    title="M - mains: Bulgin fuse holder, varistor, IRM-10-5 (L-shaped)", cols=24, rows=15, x0=87.5, y0=70.6, mains=True,
    cuts=[(10 * PITCH, 24 * PITCH, 0.0, 4 * PITCH)],          # lower-right corner off: the old neutral bridge sat here (since removed)
    sp=10, t=3.0, pin=3.0, nylon=True,                         # nylon M-F M3x10 from the LaskaKit kit LA180024
    mounts=[(8, 3)],                                           # nylon M3 screw; + one cable tie around IRM / board / tray
    tie=(15, 18, 5),                                           # tie slot: cols 15-18 on row 5 (isolation band)
    zones={"mains": (1, 14), "selv": (21, 24)},                # mains copper only in cols 1-14, 5 V only in cols 21-24
    comps=[
        comp("F1", "Bulgin FX0330 + T500mA 5x20, lying flat, knob down", 13.1, (U(3) - 6.5, U(12) + 1.5 - 32.0, U(3) + 6.5, U(12) + 1.5),
             [(5, 12, 0), (1, 12, "lab:leg 2, same contact"), (3, 6, 1)], sch="M-F1",
             src="measured dry fit 2026-12-19: end-bracket legs 4 holes apart, side tab 6 rows towards the knob, centre column"),
        comp("RV1", "S10K275", 17.5, (U(3.5) - 6.0, U(14) - 2.5, U(3.5) + 6.0, U(14) + 2.5),
             [(5, 14, 0), (2, 14, 1)], sch="M-RV1", src="D w12 th5 h14.5, e 7.5"),
        comp("PS1", "Mean Well IRM-10-5 - pins NOT on the grid: bend / drill per datasheet", 21.5,
             (M_IRM_U0, M_IRM_V1 - 25.4, M_IRM_U0 + 45.7, M_IRM_V1),
             [(8, 7, "AC L"), (8, 11, "AC N"), (23, 10, "+Vo"), (23, 7, "-Vo")], sch="M-PS1", src="D 45.7x25.4x21.5"),
        pad("J1L", 7, 1, "L1", "L1 in", sch="M-J1"), pad("J1N", 10, 1, "N", "N in", sch="M-J1"),
        pad("J2N", 11, 5, "N", "ZMPT N", sch="M-J2"), pad("J2L", 13, 5, "L1_F", "ZMPT L", sch="M-J2"),
        pad("J3+", 22, 5, "5V", "5V out +", sch="M-J3"), pad("J3-", 24, 5, "GND", "5V out -", sch="M-J3"),
    ],
    notes=["L1 in: wire from SA-M3 terminal 15; N in: wire from the N bridge (the former PE bar) - both 0.75 mm², tied to the tray",
           "IRM seen from the TOP (label up, AC end left): AC/L and -V 3.45 above the body's LOWER long edge, AC/N 10.75 and +V 8.0 above them; pins 3.6 from the ends (checked on the real part 2026-12-19: the pins sit at the lower edge, not the upper)",
           "cols 15-20 = isolation band: no copper used there, only the nylon cable tie (slot at row 5)",
           "every mains link on the solder side: insulated wire (0.5 mm²), not bare tinned wire"])

# ------------------------------------------------------------------ board A: ESP32-C6 + analog front end
A_CT = (3, 7, 11)                          # first column of each CT group (CT1, CT2, CT3)
A_LINK = ["3V3", "DOOR", "DQ", "COIL_SENSE", "WD_HB", "RELAY_LIGHT", "RELAY_L1", "RELAY_L2", "RELAY_L3", "GND", "5V"]
A_comps = [esp(2, 19)]
for k, c in enumerate(A_CT, start=1):
    A_comps += [pad(f"CT{k}a", c, 16, f"CT{k}_A", f"CT{k} a"), pad(f"CT{k}b", c + 3, 16, "VBIAS", f"CT{k} b"),
                res(f"R{2 + k}", (c, 15, 0), (c + 3, 15, 1), "100R", sch=f"A-R{2 + k}"),
                res(f"R{5 + k}", (c, 13, 0), (c + 3, 13, 1), "1k", sch=f"A-R{5 + k}")]
A_comps += [
    res("R1", (15, 16, 0), (18, 16, 1), "10k", sch="A-R1"),
    res("R2", (19, 16, 0), (22, 16, 1), "10k", sch="A-R2"),
    comp("C1", "100µF 35V lying, pushed up against R1/R2, + at row 14", 6.6, (U(15) + 0.3, U(12) + 1.4, U(15) + 13.3, U(12) + 1.4 + 6.4),
         [(15, 14, "+"), (15, 13, "-")], sch="A-C1",
         src="M AISHI ERS1VM101E12OT Ø6.3 x 12 (LaskaKit LA212004C), dry fit 2026-12-20: lies between the header row and R1/R2"),
    res("R9", (12, 1, 1), (9, 1, 0), "1k", sch="A-R9"),                 # V_ADC end straight under IO0 (12,2)
    pad("ZV", 21, 15, "3V3", "ZMPT VCC", sch="A-J3"), pad("ZG", 21, 14, "GND", "ZMPT GND", sch="A-J3"), pad("ZO", 21, 13, "V_OUT", "ZMPT OUT", sch="A-J3"),
    pad("P+", 23, 15, "5V", "5V in + from M", sch="A-J1"), pad("P-", 23, 14, "GND", "5V in - from M", sch="A-J1"),
    pad("DR", 15, 1, "DISP_RX", "disp RX", sch="A-J2"), pad("DT", 16, 1, "DISP_TX", "disp TX", sch="A-J2"),  # straight under IO10 / IO11
    pad("DG", 18, 1, "GND", "disp GND", sch="A-J2"), pad("D5", 19, 1, "5V", "disp 5V", sch="A-J2"),          # 5V straight under the 5V pin
] + [pad(f"L{i + 1}", 1, 3 + i, n, f"link {i + 1}") for i, n in enumerate(A_LINK)]
A = dict(
    title="A - ESP32-C6 + analog front end", cols=23, rows=16, x0=90.0, y0=16.0, sp=30, t=2.5, pin=1.5,
    mounts=[(3, 2), (22, 11)],                                 # one hole in from the edge: the stand-off pin stays inside the tray
    comps=A_comps,
    notes=["CT leads come over the top edge from the CT holder (pin face up): CT pin 1 -> CTk a, pin 2 -> CTk b",
           "link 1-11: 11 short wires (~6 cm) to board B pads L1-L11, same order",
           "display: 4-wire cable to the display UART plug (disp RX = display IO18, disp TX = display IO17)",
           "solder all 30 module pins for strength; only the marked ones carry wires"])

# ------------------------------------------------------------------ board B: relay drive, watchdog, cabin sensor + door
B = dict(
    title="B - relay drive, watchdog, cabin sensor + door (L-shaped)", cols=33, rows=14, x0=4.5, y0=40.5,
    cuts=[(25 * PITCH, 33 * PITCH, 10 * PITCH, 14 * PITCH)],   # upper-right corner off: old electrolytic + ribbon IDC there
    sp=25, t=2.5, pin=1.5,
    mounts=[(1, 14), (30, 9)],
    comps=[
        # connectors: positions fixed by the box (RJ12 plug enters from the lower edge, ribbon from above)
        comp("J2", "RJ12 6P6C, opening at the lower edge", 15.0, (U(4) - 7.05, 0.0, U(4) + 7.05, 19.5),
             [(5, 7, "1"), (5, 8, "2"), (4, 7, "3"), (4, 8, "4"), (3, 7, "5"), (3, 8, "6")], sch="B-J2",
             src="M 14.1 x 19.5 deep x 15 high; contact 1 = the leg at (5,7). CHECK with a meter which leg is contact 1 on your jack"),
        comp("J3", "door, 5.08 2P", 10.0, (U(10) - 5.1, 0.0, U(10) + 5.1, 8.0), [(9, 2, "1"), (11, 2, "2")], sch="B-J3",
             src="A WJ500V-5.08-2P 10.2x8x10"),
        comp("J1", "2x8 box header; T row above, column 12 = row 1 (GND, red ribbon wire)", 11.5,
             (U(12) - 5.0, U(12.5) - 4.45, U(19) + 5.0, U(12.5) + 4.45),
             [(12 + i, 13, f"T{i + 1}") for i in range(8)] + [(12 + i, 12, f"B{i + 1}") for i in range(8)], sch="B-J1",
             src="A box header 30.3 x 8.9; IDC 25 x 6 x 7"),
        # cabin sensor 1-Wire + door input (left of the watchdog)
        res("R9", (10, 9, 1), (13, 9, 0), "100R", sch="B-R9"),
        res("R8", (10, 8, 0), (13, 8, 1), "4k7", sch="B-R8"),
        res("D2", (9, 4, "K"), (9, 8, "A"), "P6KE6.8A", sch="B-D2", h=3.6, d=3.6),
        res("R10", (11, 4, 1), (11, 7, 0), "1k", sch="B-R10"),
        res("R11", (12, 4, 1), (12, 7, 0), "10k", sch="B-R11"),
        comp("C3", "100n", 5.0, (U(13) - 1.0, U(2) - 1.0, U(13) + 1.0, U(3) + 1.0), [(13, 2, 1), (13, 3, 0)], sch="B-C3"),
        # watchdog: 74HC123 one-shot -> IRLZ44N -> BC327 high-side switch in the relay coil supply
        dip16("U2", 14, 2, "B-U2", "74HC123 @3V3"),
        res("R3", (13, 4, 1), (13, 7, 0), "10k", sch="B-R3"),
        comp("C1", "100µF 35V standing, + left", 12.5, (U(15.5) - 3.15, U(7) - 3.15, U(15.5) + 3.15, U(7) + 3.15),
             [(15, 7, "+"), (16, 7, "-")], sch="B-C1", src="A Ø6.3 x 11 radial (AISHI ERS1VM101E12OT)"),
        comp("C2", "100n", 5.0, (U(19) - 1.0, U(6) - 1.0, U(21) + 1.0, U(6) + 1.0), [(19, 6, 1), (21, 6, 0)], sch="B-C2"),
        res("R1", (18, 7, 0), (21, 7, 1), "1k", sch="B-R1"),
        res("R2", (22, 3, 1), (22, 6, 0), "10k", sch="B-R2"),
        res("R12", (23, 2, 1), (23, 5, 0), "10k", sch="B-R12"),
        comp("Q1", "IRLZ44N lying, label up, legs bent down - NO pads under the tab", 4.8,
             (U(23) - 5.1, U(7) + 2.3, U(23) + 5.1, 14 * PITCH), [(22, 7, "G"), (23, 7, "D"), (24, 7, "S")], sch="B-Q1",
             src="D TO-220 10.2 x 15.9 x 4.6"),
        comp("Q2", "BC327 PNP, flat face DOWN", 9.0, (U(26) - 1.0, U(7) - 2.6, U(28) + 1.0, U(7) + 0.6),
             [(26, 7, "C"), (27, 7, "B"), (28, 7, "E")], sch="B-Q2", src="D TO-92, check C-B-E on the print"),
        comp("R13", "10k standing", 11.0, (U(27) - 1.2, U(8) - 1.0, U(28) + 1.2, U(8) + 1.0), [(28, 8, 0), (27, 8, 1)], sch="B-R13",
             src="D 0207 standing, 2.54 mm"),
        comp("R14", "1k standing", 11.0, (U(26) - 1.2, U(9) - 1.0, U(27) + 1.2, U(9) + 1.0), [(27, 9, 0), (26, 9, 1)], sch="B-R14",
             src="D 0207 standing, 2.54 mm"),
        # coil-supply sense divider (rail after the cabin fuse -> GPIO18)
        res("R4", (28, 2, 0), (31, 2, 1), "10k", sch="B-R4"),
        res("R5", (31, 3, 0), (28, 3, 1), "10k", sch="B-R5"),
        res("R6", (28, 4, 0), (31, 4, 1), "10k", sch="B-R6"),
        res("R7", (31, 5, 0), (28, 5, 1), "5k6", sch="B-R7"),
        # relay inputs: GPIO -> 1k -> SA-M3 base input, standing right under the header
    ] + [res(f"RS{i + 1}", (c, 8, 0), (c, 11, 1), "1k", sch=f"B-RS{i + 1}") for i, c in enumerate((15, 17, 18, 19))] + [
    ] + [pad(f"L{i + 1}", 19 + i, 1, n, f"link {i + 1}")  # bottom edge, same order as on A
         for i, n in enumerate(A_LINK)],
    notes=["tray rests on the 3 relay tops (foam pad) + 2 spacers at its right end; RJ12 plug enters from the lower edge",
           "J1: header notch so that the ribbon's red wire (row 1 = GND) sits at column 12; the SA-M3 end has red at its row 1 (next to the big capacitor)",
           "RS1-RS4 stand right under J1 rows 4 / 6 / 7 / 8 (light / L1 left / L2 middle / L3 right relay)",
           "Q1 lies on its metal tab (= drain): keep the holes under it empty and put Kapton tape under the tab",
           "NO TVS diode on the cabin sensor line: its capacitance stops 1-Wire (D2 on the door line is fine)"])

BOARDS = {"M": M, "A": A, "B": B}
for _k, _b in BOARDS.items():
    _b["key"] = _k


# ------------------------------------------------------------------ geometry helpers (used by the model too)
def size(b):
    """Board outline (mm): cols x rows holes, the edges run midway between holes."""
    return b["cols"] * PITCH, b["rows"] * PITCH


def rects(b):
    """Board outline as board-local rectangles (u0, u1, v0, v1): the full board minus its cut corners."""
    W, H = size(b)
    cuts = b.get("cuts", [])
    xs = sorted({0.0, W} | {c[i] for c in cuts for i in (0, 1)})
    ys = sorted({0.0, H} | {c[i] for c in cuts for i in (2, 3)})
    out = []
    for y0, y1 in zip(ys, ys[1:]):
        merged = []
        for x0, x1 in zip(xs, xs[1:]):
            if any(c[0] <= x0 + 1e-9 and x1 <= c[1] + 1e-9 and c[2] <= y0 + 1e-9 and y1 <= c[3] + 1e-9 for c in cuts):
                continue
            if merged and abs(merged[-1][1] - x0) < 1e-9:
                merged[-1] = (merged[-1][0], x1)
            else:
                merged.append((x0, x1))
        out += [(x0, x1, y0, y1) for x0, x1 in merged]
    return out


def on_board(b, u, v, tol=0.0):
    return any(u0 - tol <= u <= u1 + tol and v0 - tol <= v <= v1 + tol for u0, u1, v0, v1 in rects(b))


def hole_ok(b, c, r):
    return 1 <= c <= b["cols"] and 1 <= r <= b["rows"] and on_board(b, U(c), U(r))


# spacer screw positions under each board (absolute x, y) - posts must stay clear of the screw head / countersink
SPACER_AT = {"M": [(92.8, 75.8), (142.0, 86.0), (110.0, 103.4)], "A": [(100.0, 50.0), (130.0, 41.0), (132.0, 32.0)],
             "B": [(87.6, 44.0), (87.6, 61.8)]}
REST_CLEAR = 5.5                  # post centre to spacer screw centre (Ø6.4 countersink / nut + Ø3 post + margin)


def rests(b):
    """Support posts of the tray under free holes at the board's outer corners (the board rests on them;
    the screw pins carry it too). A corner closer than 12 mm to a screw pin needs no post."""
    used = {(cc, rr) for c in b["comps"] for (cc, rr, _k) in c["pins"]}
    out = []
    for (u0, u1, v0, v1) in rects(b):
        for (u, v) in ((u0, v0), (u1, v0), (u0, v1), (u1, v1)):
            inside = sum(on_board(b, u + du, v + dv, tol=0) for du in (-1.5, 1.5) for dv in (-1.5, 1.5))
            if inside != 1:                                    # not a convex outline corner
                continue
            c0 = int(round(u0 / PITCH)) + 1 if u == u0 else int(round(u1 / PITCH))
            r0 = int(round(v0 / PITCH)) + 1 if v == v0 else int(round(v1 / PITCH))
            if any(abs(U(mc) - U(c0)) ** 2 + abs(U(mr) - U(r0)) ** 2 < 12 ** 2 for mc, mr in b.get("mounts", [])):
                continue
            dc, dr = (1 if u == u0 else -1), (1 if v == v0 else -1)
            for k in range(4):                                 # walk diagonally inwards to the first free hole
                c, r = c0 + k * dc, r0 + k * dr
                ax_, ay_ = b["x0"] + U(c), b["y0"] + U(r)
                far = all((ax_ - sx) ** 2 + (ay_ - sy) ** 2 >= REST_CLEAR ** 2 for sx, sy in SPACER_AT.get(b["key"], []))
                if hole_ok(b, c, r) and (c, r) not in used and far:
                    if (c, r) not in out:
                        out.append((c, r))
                    break
    return out


def z_pcb(plate_t):
    """PCB underside per board: plate + spacer + tray + stand-off pins."""
    return {k: plate_t + b["sp"] + b["t"] + b["pin"] for k, b in BOARDS.items()}


def parts(b):
    """(ref, u0, v0, w, h, height, label) per part with a body (pads excluded)."""
    return [(c["ref"], c["body"][0], c["body"][1], c["body"][2] - c["body"][0], c["body"][3] - c["body"][1], c["h"], c["label"])
            for c in b["comps"] if c["kind"] not in ("pad", "solder", "socket")]


EDGE_OK = {"F1", "J2", "J3", "J1", "PS1", "Q1", "U1"}      # may reach / slightly overhang a board edge (checked in 3D)


def check():
    probs = []
    for k, b in BOARDS.items():
        ps = parts(b)
        for i, (r, u, v, w, h, *_x) in enumerate(ps):
            corners = [(u + 0.3, v + 0.3), (u + w - 0.3, v + 0.3), (u + 0.3, v + h - 0.3), (u + w - 0.3, v + h - 0.3)]
            if not all(on_board(b, cu, cv, tol=0.5) for cu, cv in corners) and r not in EDGE_OK:
                probs.append(f"{k}: {r} sticks out of the board")
            for (r2, u2, v2, w2, h2, *_y) in ps[i + 1:]:
                if u < u2 + w2 - 0.05 and u2 < u + w - 0.05 and v < v2 + h2 - 0.05 and v2 < v + h - 0.05:
                    probs.append(f"{k}: {r} overlaps {r2}")
        holes = {}
        for c in b["comps"]:
            if c["kind"] in ("solder", "socket"):   # solder-side part / part plugged into a socket: shares holes
                continue
            for (cc, rr, key) in c["pins"]:
                if not hole_ok(b, cc, rr):
                    probs.append(f"{k}: {c['ref']} pin at ({cc},{rr}) is off the board")
                if (cc, rr) in holes:
                    probs.append(f"{k}: hole ({cc},{rr}) used by {holes[(cc, rr)]} and {c['ref']}")
                holes[(cc, rr)] = c["ref"]
        for (mc, mr) in b.get("mounts", []):
            for dc in (-1, 0, 1):
                for dr in (-1, 0, 1):
                    if (mc + dc, mr + dr) in holes:
                        probs.append(f"{k}: mount ({mc},{mr}) needs hole ({mc + dc},{mr + dr}) free ({holes[(mc + dc, mr + dr)]})")
            for (r, u, v, w, h, hh, *_z) in ps:                # screw head Ø5.5 needs room on the component side
                if hh > 0 and u - 2.75 < U(mc) < u + w + 2.75 and v - 2.75 < U(mr) < v + h + 2.75 and r != "U1":
                    probs.append(f"{k}: mount ({mc},{mr}) screw head hits {r}")
    return probs


def boxes(zp):
    """3D boxes for the model: {name: (x0, x1, y0, y1, z0, z1)}; zp = PCB underside per board key."""
    out = {}
    for k, b in BOARDS.items():
        z = zp[k]
        for i, (u0, u1, v0, v1) in enumerate(rects(b)):
            out[f"board {k} PCB" + (f" {i + 1}" if i else "")] = (b["x0"] + u0, b["x0"] + u1, b["y0"] + v0, b["y0"] + v1,
                                                                  z - 1.0, z + PCB_T)           # -1: solder joints
        for (r, u, v, w, h, hh, _l) in parts(b):
            if hh > 0:
                out[f"board {k} {r}"] = (b["x0"] + u, b["x0"] + u + w, b["y0"] + v, b["y0"] + v + h, z + PCB_T, z + PCB_T + hh)
    return out


def draw(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle
    fig, axs = plt.subplots(1, 3, figsize=(24, 8.5), gridspec_kw=dict(width_ratios=[size(BOARDS[k])[0] + 20 for k in "MAB"]))
    for ax, k in zip(axs, "MAB"):
        b = BOARDS[k]; W, H = size(b)
        for (u0, u1, v0, v1) in rects(b):
            ax.add_patch(Rectangle((u0, v0), u1 - u0, v1 - v0, fc="#f6d6d0" if b.get("mains") else "#f3e3c3", ec="none"))
        for c in range(1, b["cols"] + 1):
            for r in range(1, b["rows"] + 1):
                if hole_ok(b, c, r):
                    ax.plot(U(c), U(r), ".", ms=1.6, color="#9c8460")
        for (r, u, v, w, h, hh, lab) in parts(b):
            col = "#c62828" if k == "M" else "#1565c0" if r.startswith(("U", "Q")) else "#2e7d32"
            ax.add_patch(Rectangle((u, v), w, h, fc=col, alpha=0.22, ec=col, lw=1.1))
            ax.text(u + w / 2, v + h / 2, f"{r}\nh {hh:.1f}", ha="center", va="center", fontsize=6.5)
        for (mc, mr) in b.get("mounts", []):
            ax.add_patch(Circle((U(mc), U(mr)), 2.75, fc="none", ec="k", lw=1.2))
        for (rc, rr) in rests(b):
            ax.add_patch(Circle((U(rc), U(rr)), 1.5, fc="#9e9e9e", ec="k", lw=0.8))
        ax.set_xlim(-4, W + 4); ax.set_ylim(-4, H + 4); ax.set_aspect("equal")
        ax.set_title(f"{b['title']}\n{W:.1f} x {H:.1f} mm ({b['cols']} x {b['rows']} holes)  ·  box x {b['x0']:.1f}..{b['x0'] + W:.1f}, "
                     f"y {b['y0']:.1f}..{b['y0'] + H:.1f}", fontsize=9)
        ax.axis("off")
    fig.suptitle("Sauna controller 7\" – board outlines and part bodies (component side, front view); circles = mounting screws. "
                 "Build sheets: hardware/board-M.png, board-A.png, board-B.png", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=110)


if __name__ == "__main__":
    p = check()
    print("board check:", "\n  ".join(p) if p else "no overlaps, all parts and pins on their boards, mounts free")
    for k, b in BOARDS.items():
        W, H = size(b)
        print(f"  {k}: {W:.1f} x {H:.1f} mm, tallest part {max(x[5] for x in parts(b)):.1f} mm")
    draw(Path(__file__).resolve().parents[1] / "out" / "boards-7.png")
