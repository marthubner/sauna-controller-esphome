# Bill of materials

What this build uses. The old SaunaTop power board (EDS SA-M3) with its relays, transformer and fuses stays, and so do the
cabin sensor head (EDS SA-C1-1) and the cabling. Positions on the boards are in `hardware/board-M.png`, `board-A.png` and
`board-B.png`.

## Board M – 230 V to 5 V (mains)

| Part | Qty | Notes |
|---|---|---|
| Mean Well **IRM-10-5** | 1 | 230 V → 5 V / 2 A, feeds the controller and the display. The old panel's transformer is far too weak for a display. |
| Fuse holder 5×20 PCB, Bulgin FX0330 + fuse **T 500 mA** (Littelfuse 0218.500MXP) | 1 + spare | in the L input |
| Varistor **S10K275** | 1 | across the IRM input, after the fuse |
| Perfboard 2.54 mm, double-sided plated | 24 × 15 holes | L-shaped, see the build sheet |
| Wire 0.75 mm² | ~1 m | L / N in, fused L + N to the ZMPT101B |

## Board A – controller

| Part | Qty | Notes |
|---|---|---|
| **LaskaKit nanoESP32-C6** | 1 | on 2 × 15-pin headers |
| **Talema AC1010** current transformer (10 A, 1000:1, hole 9.5 mm) | 3 | one per heater phase, in printed holders |
| 100 Ω burden | 3 | one per CT |
| 1 kΩ ADC series | 4 | 3 × CT, 1 × ZMPT |
| 10 kΩ bias divider (1.65 V) + 100 µF / 35 V electrolytic | 2 + 1 | common bias point for the CTs |
| **ZMPT101B** voltage module | 1 | on 3.3 V, gain trimmer turned so the signal stays well inside the ADC range |
| Perfboard | 23 × 16 holes | |

## Board B – relay side

| Part | Qty | Notes |
|---|---|---|
| 1 kΩ | 7 | RS1–RS4 (GPIO → SA-M3 relay inputs), R1, R10, R14 (standing) |
| **74HC123** + DIP16 socket | 1 | watchdog one-shot, about 0.45 s (10 kΩ + 100 µF) |
| **IRLZ44N** (TO-220, lying, Kapton tape under the tab) | 1 | watchdog driver |
| **BC327** PNP | 1 | high-side switch in the relay coil supply |
| 10 kΩ | 8 | R2–R6, R11, R12, R13 (standing) |
| 5.6 kΩ | 1 | R7, bottom of the coil-supply divider (3 × 10 k + 5.6 k: 19 V → 3.0 V) |
| 4.7 kΩ, 100 Ω | 1 + 1 | 1-Wire pull-up and series resistor |
| 100 µF / 35 V, 2 × 100 nF | 1 + 2 | |
| **P6KE6.8A** TVS | 1 | door line only. **No TVS on the 1-Wire line** (see the README) |
| 2 × 8 box header 2.54 mm + 2 × IDC plug 2 × 8 + 16-wire 1.27 mm flat cable, ~20 cm | 1 + 2 + 1 | new ribbon to the SA-M3 header, the old panel stays as it is |
| RJ12 6P6C PCB jack | 1 | takes the original cabin sensor plug (re-pinned, see `docs/wiring.md`) |
| Screw terminal 5.08 mm 2-pole (WJ500V) | 1 | door reed |
| Perfboard | 34 × 15 holes | L-shaped |

## Display unit

| Part | Qty | Notes |
|---|---|---|
| **Sunton ESP32-8048S070** 7" (800 × 480, ESP32-S3) | 1 | in the printed cover `case/cover-7.stl` |
| **SHT40** breakout | 1 | room temperature / humidity, behind the side vents |
| **VL53L0X** breakout | 1 | proximity, wakes the screen |
| **VEML7700** breakout | 1 | ambient light, dims the backlight |
| JST-SM 4-pin inline plug pair + 4-wire cable ~40 cm | 1 | 5 V, GND, TX, RX to board A (`hardware/display-plug.png`) |
| Heat-set inserts / screws for the display bosses | 4 | |

## Wiring and mechanics

| Part | Qty | Notes |
|---|---|---|
| **Wago 221-412** | 3 | stiff heater cores from the wall → flexible pigtails |
| Silicone wire 2.5 mm² (SiF, 180 °C) + 2.5 mm² ferrules | 3 × ~0.4 m | pigtails Wago → CT → SA-M3 heater terminals |
| Thermal fuse **128 °C 10 A axial** | 1–3 spare | in the sensor head; one-shot |
| M3 hex spacers: 3 × 30 mm, 2 × 25 mm (brass), 3 × M-F 10 mm and 2 × M-F 20 mm (nylon) | 10 | `src/model/7inch/brackets_7.py` prints the list |
| M3 × 8 countersunk ×10, M3 × 6 countersunk ×5, nylon nuts, ST2.9 self-tappers ×4, M3 × 30 pan ×1 | set | where each goes: the build sheets and `hardware/screw-sleeve.png` |
| Filament **PC-FR, ASA-FR or PETG-V0** | – | mains inside the box: flame-retardant only |

## Door sensor (not fitted yet)

| Part | Qty | Notes |
|---|---|---|
| Glass reed switch RMCIP MKA-14103 (SPST-NO, Ø2.3 × 14 mm) | 1 (+ spares, glass breaks) | closed while the magnet is there = door closed; a cut wire reads "open" (safe) |
| NdFeB disc magnet 10 × 5 mm + printed holder `case/door-magnet-holder.stl` | 1 | mounted low on the glass, coolest spot |
| SiHF 2 × 0.5 mm² silicone cable | ~4 m | frame → through the wall → board B |
| High-temperature silicone (RTV) | 1 | potting the reed in the frame, gluing the holder |
