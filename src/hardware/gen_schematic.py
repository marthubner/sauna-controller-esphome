# Sauna controller - schematic, generated from ONE netlist (PARTS below).
#
#   python src/hardware/gen_schematic.py  -> hardware/schematic.svg/.png, hardware/netlist.txt
#
# Net-label style: every pin carries the name of its net (colour = net). Pins with the same label are
# connected. The script checks the netlist (every net has >= 2 pins, no pin left unassigned, firmware
# GPIOs match esphome/sauna-controller.yaml) and stops on an error.
#
# Boards:  M = mains board (fuse, varistor, IRM-10-5)      A = ESP32-C6 + analog front end (CTs, ZMPT)
#          B = relay drive + watchdog + cabin/door inputs    D = display cover    off = existing / external parts
import pathlib
import re
import subprocess
from collections import defaultdict

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[1]                # project root (esphome/ lives there)

# ------------------------------------------------------------------ netlist
# part: ref, board, kind, value, pins [(pin label, net)], x, y (top-left of the symbol), note
# kind: "ic" (box, pins left then right), "two" (2-pin part drawn horizontally), "conn" (box, pins on one side)
# x picks the drawing column (0..4), y only the order inside a board area.
P = []
def part(ref, board, kind, value, pins, x, y, note="", left=None, w=None):
    P.append(dict(ref=ref, board=board, kind=kind, value=value, pins=pins, x=x, y=y, note=note, left=left, w=w))

# Supply names: VRAW = the SA-M3's own unregulated DC rail (~19 V idle, ~17 V with relays on), VRAW_F = the same after the
# 128 °C thermal fuse in the cabin sensor head, COIL_SUP = after the watchdog switch = common of all SA-M3 relay coils.

# ---- off-board: SA-M3 power board (kept), new 16-wire ribbon (IDC both ends, red = row 1 = GND) onto header B-J1
K0 = [("T1", "GND"), ("B1", "GND"), ("T2", "COIL_SUP"), ("B2", "COIL_SUP"), ("T3", "VRAW"), ("B3", "VRAW"),
      ("T4", "COIL_LIGHT"), ("B4", "COIL_LIGHT"), ("T5", "nc"), ("B5", "nc"), ("T6", "COIL_L1"), ("B6", "COIL_L1"),
      ("T7", "COIL_L2"), ("B7", "COIL_L2"), ("T8", "COIL_L3"), ("B8", "COIL_L3")]
part("K0", "off", "conn", "SA-M3 2x8 header (kept board)", K0, 1780, 1210,
     note="rows 4/6/7/8: NPN bases, HIGH = on; 2 = coil common in; 3 = ~19 V out")

part("SENS", "off", "conn", "cabin sensor head (orig.)",
     [("1 red: DS1820 VDD", "5V"), ("2 white: DQ", "DQ_EXT"), ("3 black: fuse", "VRAW"), ("4 bare: GND", "GND"),
      ("5 blue: fuse", "VRAW_F"), ("6 –", "nc")], 40, 1240,
     note="EDS SA-C1-1: Dallas DS1820 + 128 °C fuse in series with ALL coils")
part("DOOR", "off", "conn", "door reed MKA-14103 (NO)", [("a", "DOOR_EXT"), ("b", "GND")], 40, 1480,
     note="closed by the magnet = door closed; a cut cable reads 'open'")

# ---- board B: relay drive + watchdog + cabin / door inputs
part("B-J1", "B", "conn", "2x8 box header (ribbon to SA-M3)", K0, 1500, 1210, left=True,
     note="red ribbon wire (row 1, GND) at column 12 = the RJ12 end")
for _i, (_a, _b, _row) in enumerate((("RELAY_LIGHT", "COIL_LIGHT", 4), ("RELAY_L1", "COIL_L1", 6),
                                      ("RELAY_L2", "COIL_L2", 7), ("RELAY_L3", "COIL_L3", 8))):
    part(f"B-RS{_i + 1}", "B", "two", "1k", [("", _a), ("", _b)], 1080, 1180 + 46 * _i,
         note=f"GPIO -> SA-M3 input row {_row}" + (" (light)" if _i == 0 else f" (heater L{_i})"))
part("B-Q2", "B", "ic", "BC327 PNP", [("C", "COIL_SUP"), ("B", "PNP_B"), ("E", "VRAW_F")], 1080, 1400,
     note="high-side switch: rail after the cabin fuse -> SA-M3 relay coils")
part("B-R13", "B", "two", "10k", [("", "VRAW_F"), ("", "PNP_B")], 1080, 1520, note="B-E: BC327 off when nothing drives")
part("B-R14", "B", "two", "1k", [("", "PNP_B"), ("", "WD_DRV")], 1080, 1570, note="base current ~15 mA")
part("B-Q1", "B", "ic", "IRLZ44N", [("G", "WD_GATE"), ("D", "WD_DRV"), ("S", "GND")], 1080, 1620,
     note="pulls the BC327 base down while the heartbeat runs")
part("B-R1", "B", "two", "1k", [("", "WD_Q"), ("", "WD_GATE")], 860, 1570, note="gate")
part("B-R2", "B", "two", "10k", [("", "WD_GATE"), ("", "GND")], 860, 1620, note="gate pull-down: coils off while nothing drives")
part("B-U2", "B", "ic", "74HC123 @3V3",
     [("1 1A", "GND"), ("2 1B", "WD_HB"), ("3 1CLR", "3V3"), ("14 1Cext", "WD_C"),
      ("15 1Rext/C", "WD_RC"), ("13 1Q", "WD_Q"), ("16 VCC", "3V3"), ("8 GND", "GND"),
      ("9 2A", "3V3"), ("10 2B", "GND"), ("11 2CLR", "GND"), ("4,5,6,7,12", "nc")], 580, 1180,
     note="one-shot ~0.45 s, retriggered by every rising edge on 1B (heartbeat 100 ms)")
part("B-R3", "B", "two", "10k", [("", "3V3"), ("", "WD_RC")], 360, 1190, note="Rext")
part("B-C1", "B", "two", "100µF 35V", [("+", "WD_RC"), ("-", "WD_C")], 360, 1240, note="Cext: + to pin 15")
part("B-C2", "B", "two", "100nF", [("", "3V3"), ("", "GND")], 360, 1290, note="at U2 pins 16 / 8")
part("B-R12", "B", "two", "10k", [("", "WD_HB"), ("", "GND")], 360, 1340, note="heartbeat pull-down (ESP in reset / booting)")
part("B-R4", "B", "two", "10k", [("", "VRAW_F"), ("", "SENSE_1")], 860, 1680, note="coil-supply sense divider")
part("B-R5", "B", "two", "10k", [("", "SENSE_1"), ("", "SENSE_2")], 860, 1730)
part("B-R6", "B", "two", "10k", [("", "SENSE_2"), ("", "COIL_SENSE")], 860, 1780)
part("B-R7", "B", "two", "5k6", [("", "COIL_SENSE"), ("", "GND")], 860, 1830,
     note="19 V -> 3.0 V, 21 V (+10 % mains) -> 3.3 V: never more than 5k6")
part("B-J2", "B", "conn", "RJ12 6P6C jack",
     [("1", "5V"), ("2", "DQ_EXT"), ("3", "VRAW"), ("4", "GND"), ("5", "VRAW_F"), ("6", "nc")], 330, 1400, left=True,
     note="original cabin plug (re-pinned, see docs/wiring.md)")
part("B-R8", "B", "two", "4k7", [("", "3V3"), ("", "DQ")], 600, 1470, note="1-Wire pull-up to 3.3 V (sensor runs on 5 V)")
part("B-R9", "B", "two", "100R", [("", "DQ"), ("", "DQ_EXT")], 600, 1520, note="series; NO TVS on this line (capacitance kills 1-Wire)")
part("B-J3", "B", "conn", "door terminal 5.08 2P", [("1", "DOOR_EXT"), ("2", "GND")], 330, 1690, left=True)
part("B-R10", "B", "two", "1k", [("", "DOOR_EXT"), ("", "DOOR")], 600, 1650, note="series")
part("B-R11", "B", "two", "10k", [("", "3V3"), ("", "DOOR")], 600, 1700, note="pull-up (+ internal)")
part("B-C3", "B", "two", "100nF", [("", "DOOR"), ("", "GND")], 600, 1750, note="debounce")
part("B-D2", "B", "two", "P6KE6.8A", [("K", "DOOR_EXT"), ("A", "GND")], 600, 1800, note="TVS, long door cable")
LINK = [("1", "3V3"), ("2", "DOOR"), ("3", "DQ"), ("4", "COIL_SENSE"), ("5", "WD_HB"), ("6", "RELAY_LIGHT"),
        ("7", "RELAY_L1"), ("8", "RELAY_L2"), ("9", "RELAY_L3"), ("10", "GND"), ("11", "5V")]
part("B-L", "B", "conn", "link to board A (11 wires)", LINK, 330, 1890, left=True, note="short soldered wires, same order on A")

# ---- board A: ESP32-C6 + analog front end
ESP_L = [("5V", "5V"), ("3V3", "3V3"), ("GND", "GND"), ("IO0", "V_ADC"), ("IO1", "CT3_ADC"), ("IO2", "CT1_ADC"),
         ("IO3", "CT2_ADC"), ("IO6", "DOOR"), ("IO7", "DQ")]
ESP_R = [("IO10 TX", "DISP_RX"), ("IO11 RX", "DISP_TX"), ("IO23", "RELAY_L3"), ("IO22", "RELAY_L2"), ("IO21", "RELAY_L1"),
         ("IO20", "RELAY_LIGHT"), ("IO19", "WD_HB"), ("IO18", "COIL_SENSE"), ("GND", "GND")]
part("A-U1", "A", "ic", "LaskaKit nanoESP32-C6", ESP_L + ESP_R, 1080, 330, note="soldered flat on its male headers (low profile)")
part("A-R1", "A", "two", "10k", [("", "3V3"), ("", "VBIAS")], 580, 230, note="bias 1.65 V")
part("A-R2", "A", "two", "10k", [("", "VBIAS"), ("", "GND")], 580, 280)
part("A-C1", "A", "two", "100µF", [("+", "VBIAS"), ("-", "GND")], 580, 330)
for i, y in ((1, 420), (2, 560), (3, 700)):
    pos = ("left", "middle", "right")[i - 1]
    part(f"A-CT{i}", "off", "conn", f"CT L{i} Talema AC1010", [("1", f"CT{i}_A"), ("2", "VBIAS")], 40, y - 20,
         note=f"{pos} CT: heater pigtail L{i} through the hole; 1000:1")
    part(f"A-R{2 + i}", "A", "two", "100R", [("", f"CT{i}_A"), ("", "VBIAS")], 580, y - 10, note=f"burden CT{i}: 8.7 A -> 0.87 V rms")
    part(f"A-R{5 + i}", "A", "two", "1k", [("", f"CT{i}_A"), ("", f"CT{i}_ADC")], 580, y + 40, note="series to ADC")
part("A-J1", "A", "conn", "5 V in from board M", [("+", "5V"), ("-", "GND")], 1500, 230, left=True)
part("A-J2", "A", "conn", "display cable (4 wires)", [("5V", "5V"), ("GND", "GND"), ("TX -> disp IO18", "DISP_RX"),
                                                       ("RX <- disp IO17", "DISP_TX")], 1500, 360, left=True)
part("A-J3", "A", "conn", "ZMPT cable (3 wires)", [("VCC", "3V3"), ("GND", "GND"), ("OUT", "V_OUT")], 1500, 560, left=True)
part("A-R9", "A", "two", "1k", [("", "V_OUT"), ("", "V_ADC")], 580, 860, note="series to ADC")
part("ZMPT", "off", "conn", "ZMPT101B module", [("VCC", "3V3"), ("GND", "GND"), ("OUT", "V_OUT"), ("L", "L1_F"), ("N", "N")],
     1840, 560, note="powered from 3.3 V, trimmer set low (~0.06 V rms); firmware fits a 50 Hz sine")

# ---- display cover (7" panel + sensors), behind a 4-pin JST-SM inline plug
part("PLUG", "D", "conn", "JST-SM 4-pin inline plug", [("1", "5V"), ("2", "GND"), ("3", "DISP_RX"), ("4", "DISP_TX")], 40, 2000,
     note="straight through: board A pads -> display P1 / P4")
part("DISP", "D", "ic", '7" Sunton ESP32-8048S070 (ESP32-S3)',
     [("P1 +5V", "5V"), ("P1 GND", "GND"), ("P4 IO18 RX", "DISP_RX"), ("P4 IO17 TX", "DISP_TX"),
      ("P5 3.3V", "D_3V3"), ("P5 GND", "GND"), ("P3 IO19 SDA", "SDA"), ("P3 IO20 SCL", "SCL")], 580, 2000,
     note="UART 115200 Bd, ESPHome packet_transport (encrypted); I2C shared with the GT911 touch")
for _j, (_r, _v, _n) in enumerate((("SHT40", "SHT40 (0x44)", "room temperature / humidity"),
                                    ("VL53", "VL53L0X (0x29)", "proximity: wakes the screen"),
                                    ("VEML", "VEML7700 (0x10)", "ambient light: auto brightness / dark mode"))):
    part(_r, "D", "conn", _v, [("VCC", "D_3V3"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL")], 1500, 2000 + _j * 160,
         left=True, note=_n)

# ---- board M: mains
part("SA-L1", "off", "conn", "SA-M3 terminal 15 (L1 in)", [("L1", "L1")], 40, 90)
part("SA-N", "off", "conn", "N bridge (former PE bar)", [("N", "N")], 40, 160)
part("M-J1", "M", "conn", "mains in: solder pads", [("L", "L1"), ("N", "N")], 330, 90)
part("M-F1", "M", "two", "T500mA", [("", "L1"), ("", "L1_F")], 580, 80, note="5x20 slow, Bulgin FX0330 holder")
part("M-RV1", "M", "two", "S10K275", [("", "L1_F"), ("", "N")], 580, 130, note="varistor after the fuse")
part("M-PS1", "M", "ic", "Mean Well IRM-10-5", [("AC L", "L1_F"), ("AC N", "N"), ("+Vo", "5V"), ("-Vo", "GND")], 1080, 60)
part("M-J2", "M", "conn", "ZMPT feed: solder pads", [("L", "L1_F"), ("N", "N")], 1500, 60, left=True)
part("M-J3", "M", "conn", "5 V out: solder pads", [("+", "5V"), ("-", "GND")], 1500, 140, left=True)

# ------------------------------------------------------------------ checks
pins_of = defaultdict(list)
for p in P:
    for lab, net in p["pins"]:
        if net == "":
            raise SystemExit(f"{p['ref']} pin {lab}: no net")
        if net != "nc":
            pins_of[net].append(f"{p['ref']}.{lab or '?'}")
errors = []
for net, pins in pins_of.items():
    if len(set(p.split('.')[0] for p in pins)) < 2:
        errors.append(f"net {net} has only {pins}")
# firmware cross-check
yaml = (ROOT / "esphome" / "sauna-controller.yaml").read_text(encoding="utf-8")
fw = {"GPIO0": "V_ADC", "GPIO1": "CT3_ADC", "GPIO2": "CT1_ADC", "GPIO3": "CT2_ADC", "GPIO6": "DOOR", "GPIO7": "DQ",
      "GPIO10": "DISP_RX", "GPIO11": "DISP_TX", "GPIO21": "RELAY_L1", "GPIO22": "RELAY_L2", "GPIO23": "RELAY_L3",
      "GPIO20": "RELAY_LIGHT", "GPIO19": "WD_HB", "GPIO18": "COIL_SENSE"}
esp = {lab.split()[0].replace("IO", "GPIO"): net for lab, net in ESP_L + ESP_R}
for g, net in fw.items():
    if g not in yaml:
        errors.append(f"{g} not used in the firmware")
    if esp.get(g) != net:
        errors.append(f"ESP {g}: schematic {esp.get(g)} vs expected {net}")
if errors:
    raise SystemExit("NETLIST ERRORS:\n  " + "\n  ".join(errors))

# ------------------------------------------------------------------ drawing (auto layout: 5 columns per board)
out = []
def add(s): out.append(s)
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def text(x, y, s, size=13, col="#222", anchor="start", bold=False, italic=False):
    add(f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{col}" text-anchor="{anchor}"'
        f'{" font-weight=\"bold\"" if bold else ""}{" font-style=\"italic\"" if italic else ""}>{esc(s)}</text>')

NETC = {"GND": "#111", "3V3": "#d62828", "D_3V3": "#d62828", "5V": "#d81b60", "VRAW": "#ef6c00", "VRAW_F": "#f57c00",
        "SDA": "#6a1b9a", "SCL": "#8e24aa", "L1": "#8e24aa", "L1_F": "#8e24aa", "N": "#1565c0", "VBIAS": "#00897b", "nc": "#aaa"}
def netcol(n):
    if n in NETC: return NETC[n]
    if n.startswith(("COIL_", "K0_")): return "#ef6c00"
    if n.startswith("RELAY"): return "#2e7d32"
    if n.startswith(("CT", "V_")): return "#00838f"
    if n.startswith("WD"): return "#5e35b1"
    if n.startswith("DISP"): return "#6d4c41"
    if n.startswith(("DQ", "DOOR")): return "#1b5e20"
    return "#37474f"

COLX = [40, 470, 960, 1420, 1830]          # column x (left edge of the symbol)
PIN = 22
def col_of(x): return 0 if x < 300 else 1 if x < 800 else 2 if x < 1300 else 3 if x < 1700 else 4
def area_of(p): return p["board"] if p["board"] != "off" else ("M" if p["y"] < 200 else "A" if p["y"] < 1100 else "B" if p["y"] < 1950 else "D")
def height(p):
    if p["kind"] == "two":
        return 34 + (16 if p["note"] else 0)
    pins = p["pins"]
    n = (len(pins) + 1) // 2 if p["kind"] == "ic" and len(pins) > 4 else 2 if p["kind"] == "ic" else len(pins)
    return 26 + n * PIN + 16 + (16 if p["note"] else 0) + 14

def label(x, y, net, side):
    col = netcol(net); wl = len(net) * 7.2 + 8
    x0 = x - wl if side == "L" else x
    add(f'<rect x="{x0:.0f}" y="{y - 9}" width="{wl:.0f}" height="18" rx="9" fill="{col}" fill-opacity="0.13" stroke="{col}" stroke-width="1.5"/>')
    text(x0 + wl / 2, y + 4, net, 11, col, "middle", bold=True)

def draw(p, x, y):
    if p["kind"] == "two":
        (la, na), (lb, nb) = p["pins"]
        cx = x + 160; yy = y + 18
        add(f'<rect x="{cx - 32}" y="{yy - 9}" width="64" height="18" rx="3" fill="#fff" stroke="#333" stroke-width="1.8"/>')
        add(f'<line x1="{cx - 32}" y1="{yy}" x2="{cx - 58}" y2="{yy}" stroke="{netcol(na)}" stroke-width="2.5"/>')
        add(f'<line x1="{cx + 32}" y1="{yy}" x2="{cx + 58}" y2="{yy}" stroke="{netcol(nb)}" stroke-width="2.5"/>')
        if la: text(cx - 38, yy - 12, la, 10, "#333", "middle")
        if lb: text(cx + 38, yy - 12, lb, 10, "#333", "middle")
        label(cx - 60, yy, na, "L"); label(cx + 60, yy, nb, "R")
        text(cx, yy + 4, p["value"], 10, "#111", "middle", bold=True)
        text(cx, yy - 13, p["ref"], 10, "#555", "middle")
        if p["note"]: text(cx, yy + 25, p["note"], 10, "#666", "middle", italic=True)
        return
    pins = p["pins"]
    if p["kind"] == "ic" and len(pins) > 4:
        half = (len(pins) + 1) // 2; lp, rp = pins[:half], pins[half:]
    elif p["kind"] == "ic":
        lp, rp = pins[:2], pins[2:]
    else:
        lp, rp = (pins, []) if p["left"] else ([], pins)
    n = max(len(lp), len(rp)); bw = p["w"] or (200 if p["kind"] == "ic" else 190)
    by = y + 20; bh = n * PIN + 12
    if p["kind"] == "conn" and not p["left"]: x = x + 0
    if p["kind"] == "conn" and p["left"]: x = x + 110
    if p["kind"] == "ic": x = x + 110
    add(f'<rect x="{x}" y="{by}" width="{bw}" height="{bh}" rx="5" fill="#fff" stroke="#333" stroke-width="2"/>')
    text(x + bw / 2, by - 7, f'{p["ref"]}  {p["value"]}', 12, "#111", "middle", bold=True)
    for side, lst, xx in (("L", lp, x), ("R", rp, x + bw)):
        for i, (lab, net) in enumerate(lst):
            yy = by + 16 + i * PIN; col = netcol(net); dx = -30 if side == "L" else 30
            add(f'<line x1="{xx}" y1="{yy}" x2="{xx + dx}" y2="{yy}" stroke="{col}" stroke-width="2.5"/>')
            if lab: text(xx + (6 if side == "L" else -6), yy + 4, lab, 11, "#333", "start" if side == "L" else "end")
            label(xx + dx - 2 if side == "L" else xx + dx + 2, yy, net, side)
    if p["note"]:
        text(x, by + bh + 15, p["note"], 10, "#666", italic=True)

BOARD = {"M": ("MAINS BOARD  M  (230 V – keep ≥ 6 mm from LV)", "#fdecea", "#c62828"),
         "A": ("BOARD  A  –  ESP32-C6 + analog front end (CT burdens, bias, ZMPT)", "#e8f5e9", "#2e7d32"),
         "B": ("BOARD  B  –  relay drive, hardware watchdog (high-side coil supply switch), cabin sensor + door inputs", "#e3f2fd", "#1565c0"),
         "D": ("DISPLAY COVER  –  7\" panel and its sensors (behind the inline plug)", "#f3e5f5", "#6a1b9a")}
W = 2320


def render():
    out.clear()
    y0 = 20
    for bk in ("M", "A", "B", "D"):
        items = [p for p in P if area_of(p) == bk]
        cols = defaultdict(list)
        for p in items: cols[col_of(p["x"])].append(p)
        hmax = max(sum(height(p) + 10 for p in c) for c in cols.values())
        t, fill, st = BOARD[bk]
        add(f'<rect x="20" y="{y0}" width="2260" height="{hmax + 50}" rx="10" fill="{fill}" stroke="{st}" stroke-width="2" stroke-dasharray="8 5"/>')
        text(32, y0 + 24, t, 16, st, bold=True)
        for ci, c in cols.items():
            yy = y0 + 40
            for p in sorted(c, key=lambda q: q["y"]):
                draw(p, COLX[ci], yy)
                yy += height(p) + 10
        y0 += hmax + 70
    H = y0 + 30
    text(20, H - 12, "Generated by src/hardware/gen_schematic.py – net-label style: equal labels are connected. GPIOs checked against "
                     "esphome/sauna-controller.yaml. Parts outside the dashed boxes are existing / external. Mains: breaker OFF, electrician to check.", 12, "#555")
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI, Arial">' \
          f'<rect width="{W}" height="{H}" fill="#fff"/>' + "".join(out) + "</svg>"
    f = BUILD / "schematic.svg"
    f.write_text(svg, encoding="utf-8")
    edge = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if edge.exists():
        png = f.with_suffix(".png")
        subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--window-size={W},{H}", f"--screenshot={png}", f.resolve().as_uri()], capture_output=True, timeout=60)
        print(png, png.stat().st_size if png.exists() else "not written")


BUILD = HERE.parents[1] / "hardware"; BUILD.mkdir(exist_ok=True)
render()

# ------------------------------------------------------------------ netlist.txt (soldering checklist)
lines = ["Sauna controller netlist (generated by gen_schematic.py) - one line per net, every pin on it.", ""]
for net in sorted(pins_of):
    lines.append(f"{net:12s} {', '.join(pins_of[net])}")
lines += ["", "Parts per board:"]
for b in ("M", "A", "B", "D", "off"):
    lines.append(f"  [{b}] " + ", ".join(f"{p['ref']} {p['value']}" for p in P if p["board"] == b))
(BUILD / "netlist.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

print(f"netlist ok: {len(P)} parts, {len(pins_of)} nets")
