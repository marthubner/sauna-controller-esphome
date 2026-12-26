"""Block diagram of the whole system.

    python src/hardware/gen_overview.py  -> docs/images/system-overview.svg (+ .png via headless Edge)
"""
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "images" / "system-overview.svg"
W, H = 1500, 900
o = []


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def box(x, y, w, h, title, lines, fill, stroke, dash=False):
    d = ' stroke-dasharray="7 5"' if dash else ""
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"{d}/>')
    o.append(f'<text x="{x + 14}" y="{y + 26}" font-size="17" font-weight="700" fill="#212121">{esc(title)}</text>')
    for i, t in enumerate(lines):
        o.append(f'<text x="{x + 14}" y="{y + 50 + i * 20}" font-size="13.5" fill="#37474f">{esc(t)}</text>')


def arrow(pts, col, label="", lx=None, ly=None, w=2.5, both=False, anchor="start"):
    p = " ".join(f"{x},{y}" for x, y in pts)
    ms = ' marker-start="url(#a' + col[1:] + ')"' if both else ""
    o.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" marker-end="url(#a{col[1:]})"{ms}/>')
    if label:
        o.append(f'<text x="{lx}" y="{ly}" font-size="13" fill="{col}" font-weight="600" text-anchor="{anchor}">{esc(label)}</text>')


COLS = ["#c62828", "#6a1b9a", "#1565c0", "#2e7d32", "#ef6c00", "#00838f", "#5d4037", "#455a64"]
defs = "".join(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
               f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in COLS)

o.append(f'<text x="30" y="42" font-size="24" font-weight="700">Sauna controller – system overview</text>')
o.append(f'<text x="30" y="68" font-size="14" fill="#555">Old SaunaTop control box: the front panel (EDS SA-P4) is replaced, '
         f'the power board (EDS SA-M3) with its relays, the cabin sensor and the cabling stay.</text>')

# mains side (existing)
box(30, 100, 280, 120, "Mains 3N~ 400 V", ["house breaker, heater supply", "L1 + N also feed board M"], "#ffebee", "#c62828")
box(30, 270, 280, 150, "EDS SA-M3 power board", ["(kept) 3 heater relays L1-L3", "+ light relay", "own transformer: ~19 V DC",
                                                  "inputs = NPN bases, HIGH = on"], "#eceff1", "#455a64", dash=True)
box(30, 480, 280, 100, "SAWO SCA-60NS heater", ["6 kW, 3 x 2 kW elements", "each phase through its own CT"], "#fff3e0", "#ef6c00", dash=True)
box(30, 630, 280, 140, "Cabin", ["sensor head EDS SA-C1-1:", "DS1820 + 128 °C thermal fuse", "6-wire cable, RJ12 (re-pinned)",
                                  "door reed (new), cabin light"], "#f3e5f5", "#6a1b9a", dash=True)

# new boards
X = 560
box(X, 100, 320, 120, "Board M – 230 V side", ["fuse + varistor", "Mean Well IRM-10-5 -> 5 V", "fused L + N for the ZMPT101B"], "#ffcdd2", "#c62828")
box(X, 270, 320, 200, "Board A – controller", ["LaskaKit nanoESP32-C6, ESPHome", "3 x CT inputs (burden + 1.65 V bias)", "ZMPT101B input (sine fit)",
                                               "UART to the display, 115200 Bd", "11-wire link to board B"], "#e3f2fd", "#1565c0")
box(X, 530, 320, 220, "Board B – relay side", ["4 x 1 kΩ -> SA-M3 relay inputs", "watchdog 74HC123 -> IRLZ44N -> BC327",
                                               "  switches the coil supply: no", "  heartbeat from the ESP = all off", "coil-supply sense (after the fuse)",
                                               "1-Wire for the DS1820", "door input (1 k / 10 k / TVS)"], "#e8f5e9", "#2e7d32")
box(X, 790, 320, 80, "ZMPT101B + 3 CTs", ["mains voltage (isolated module)", "phase currents L1 / L2 / L3"], "#e0f7fa", "#00838f")

# display + HA
R = 1010
box(R, 100, 460, 230, "7\" display  (Sunton ESP32-8048S070)", ["own ESP32-S3, ESPHome + LVGL touch UI", "start / stop, temperature, duration,",
                                                                "light, weekly plan, service page", "sensors in the printed cover:",
                                                                "  SHT40 room temperature / humidity", "  VL53L0X proximity (wakes the screen)",
                                                                "  VEML7700 light (backlight dimming)"], "#ede7f6", "#5e35b1")
box(R, 400, 460, 170, "Home Assistant", ["both ESPs over the ESPHome API (WiFi, local)", "sauna card: status, start with confirmation,",
                                          "light, schedule, energy, history", "HA start only with the door closed and",
                                          "\"start from HA\" allowed on the panel"], "#e8eaf6", "#3949ab")
box(R, 630, 460, 170, "Safety layers", ["1  128 °C cabin fuse in series with all relay coils", "2  watchdog cuts the coils if the ESP hangs",
                                         "3  firmware: max 105 °C target, 120 °C overheat,", "    sensor fault, no temperature rise, 6 h limit,",
                                         "    door, stuck relay / phase loss (from the CTs)"], "#fffde7", "#f9a825")

# connections (labels sit in the free gaps)
def lab(x, y, lines, col, anchor="start"):
    for i, t in enumerate(lines):
        o.append(f'<text x="{x}" y="{y + i * 16}" font-size="13" fill="{col}" font-weight="600" text-anchor="{anchor}">{esc(t)}</text>')

arrow([(310, 140), (X, 140)], "#c62828"); lab(325, 130, ["L1 + N"], "#c62828")
arrow([(170, 220), (170, 270)], "#c62828"); lab(180, 250, ["3 phases"], "#c62828")
arrow([(170, 420), (170, 480)], "#ef6c00"); lab(180, 455, ["through the CTs"], "#ef6c00")
arrow([(720, 220), (720, 270)], "#c62828"); lab(730, 250, ["5 V"], "#c62828")
arrow([(880, 160), (940, 160), (940, 830), (880, 830)], "#c62828"); lab(948, 820, ["L + N"], "#c62828")
arrow([(X, 830), (500, 830), (500, 420), (X, 420)], "#00838f"); lab(492, 800, ["analog", "signals"], "#00838f", "end")
arrow([(720, 470), (720, 530)], "#1565c0", both=True); lab(730, 505, ["11-wire link"], "#1565c0")
arrow([(X, 600), (420, 600), (420, 345), (310, 345)], "#2e7d32", both=True); lab(330, 440, ["16-wire ribbon:", "relay inputs,", "~19 V rail,", "coil supply"], "#2e7d32")
arrow([(X, 700), (310, 700)], "#6a1b9a", both=True); lab(330, 660, ["RJ12: DS1820,", "fuse loop"], "#6a1b9a")
arrow([(310, 755), (470, 755), (470, 730), (X, 730)], "#6a1b9a"); lab(330, 790, ["door reed"], "#6a1b9a")
arrow([(880, 300), (R, 300)], "#5e35b1", both=True); lab(888, 290, ["UART + 5 V"], "#5e35b1")
arrow([(1240, 330), (1240, 400)], "#3949ab", both=True); lab(1250, 370, ["WiFi"], "#3949ab")
arrow([(880, 440), (R, 440)], "#3949ab", both=True); lab(888, 430, ["WiFi"], "#3949ab")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI, Arial">'
       f'<defs>{defs}</defs><rect width="{W}" height="{H}" fill="#fff"/>' + "".join(o) +
       f'<text x="30" y="{H - 10}" font-size="12" fill="#777">Dashed = existing parts of the old sauna. Generated by src/hardware/gen_overview.py</text></svg>')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(svg, encoding="utf-8")
edge = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
if edge.exists():
    png = OUT.with_suffix(".png")
    subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={W},{H}", f"--screenshot={png}", OUT.resolve().as_uri()], capture_output=True, timeout=60)
print(OUT)
