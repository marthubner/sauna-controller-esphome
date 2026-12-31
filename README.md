# Sauna controller: ESP32 replacement for an old SaunaTop panel (EDS SA-P4)

Replaces the original front panel of a ~20-year-old SaunaTop / Claret sauna control (EDS, Czech) with an ESP32-C6
controller, a 7" touch display and Home Assistant control. The original power board with its relays, the cabin sensor
and all mains wiring stay. The new controller plugs into the old ribbon and the old sensor cable.

Built for one sauna: SAWO SCA-60NS heater (6 kW, 3N~ 400 V) with an EDS SA-M3 power board. Other EDS / SaunaTop
controls may use the same boards, but that is not verified.

![The finished panel on the sauna wall](docs/images/photos/00-final-panel-on-wall.jpg)

## What you get

- Start / stop, target temperature (40–105 °C), session length, four programs and a weekly plan, from the 7" panel at
  the sauna or from Home Assistant
- Cabin light switch, off by itself after a session
- Mains voltage, the three heater phase currents, power and energy
- Independent safety layers: the original 128 °C thermal fuse, a hardware watchdog in the relay coil supply, and firmware
  checks (overheat, sensor fault, no temperature rise, stuck relay, phase loss, 6 h limit, door)
- A start from Home Assistant only with the door closed and after a confirmation on the card that the heater is clear
  (the confirmation counts as the cabin check)
- Room temperature, humidity, ambient light and proximity at the panel

Everything is local: ESPHome native API, no cloud. The UI is in Czech. Entities: [docs/ha-entities.md](docs/ha-entities.md).

## How it works

```
                      16-wire ribbon                 11-wire link            UART 115200 Bd
 EDS SA-M3 relays  <-----------------> board B <----------------> board A <----------------> 7" display (ESP32-S3)
 (kept)                                   ^                      ESP32-C6                         |
 cabin sensor DS1820 + 128 °C fuse ------'  RJ12                 CTs, ZMPT  <-- board M (230 V -> 5 V)
                                                                     |                            |
                                                                     '-------- Home Assistant ----'
```

- **Board M** (mains): fuse, varistor, Mean Well IRM-10-5 for 5 V, fused feed for the ZMPT101B voltage module.
- **Board A**: LaskaKit nanoESP32-C6, inputs for three current transformers and the voltage module.
- **Board B**: drives the SA-M3 relay inputs (4 × 1 kΩ), the watchdog (74HC123 → IRLZ44N → BC327 high-side switch in
  the relay coil supply), the 1-Wire interface for the original DS1820, the door input and the coil-supply sense.
- **Display**: Sunton ESP32-8048S070 in a printed cover with SHT40, VL53L0X and VEML7700. It only shows state and sends
  requests; the controller makes every heating decision and runs on its own if the display or WiFi is gone.

Details: [docs/how-it-works.md](docs/how-it-works.md). Pinouts of the ribbon, the RJ12 plug, the link and the display
cable: [docs/wiring.md](docs/wiring.md).

![System overview](docs/images/system-overview.png)

## Photos

The heater: SAWO SCA-60NS, 6 kW on 3N~ 380–415 V.

![Heater rating plate](docs/images/photos/00-heater-rating-plate.jpg)

The original SaunaTop / Claret panel on the wall:

![Original front panel](docs/images/photos/01-original-panel.jpg)

Inside the box: the EDS SA-M3 power board with its three heater relays, the light relay, the transformer and the mains
terminals. This board stays.

![SA-M3 power board](docs/images/photos/02a-sa-m3-power-board.jpg)

The SA-P4 panel board in the lid, with the ribbon to the SA-M3 and the cabin sensor cable on its RJ12 plug (a serial
sticker is blurred):

![SA-P4 in the lid](docs/images/photos/02-original-sa-p4-and-ribbon.jpg)

The SA-P4 on the bench, showing `Err3` (sensor error) because the cabin sensor is unplugged. The old panel works; it
is kept intact and can be plugged back in.

![SA-P4 showing Err3](docs/images/photos/03-original-sa-p4-err3.jpg)

The cabin sensor head (EDS SA-C1-1): the DS1820 (black TO-92) and the glass-bodied 128 °C thermal fuse. It is reused as is.

![Cabin sensor head](docs/images/photos/10-cabin-sensor.jpg)

Bench test of everything before it went into the box: board M, board A, board B with the RJ12 jack and the ribbon, the
ZMPT101B, the three CTs and the display:

![Bench test](docs/images/photos/04-bench-test.jpg)

The boards on their printed trays over the SA-M3. The three CTs sit hidden behind board A. Photographed before the cover was fitted. Board B in the
photo is the hand-reworked prototype; [hardware/board-B.png](hardware/board-B.png) is a clean layout of the same final
circuit.

![Boards installed](docs/images/photos/05-boards-installed-annotated.jpg)

Close-up: the relay guard over the SA-M3 relays, board M with the IRM-10-5 and the fuse holder, board A:

![Boards close-up](docs/images/photos/06-boards-closeup.jpg)

The printed cover from behind, with the display and the sensor cassette in its chin:

![Display cover](docs/images/photos/07-display-cover-build.jpg)

Finished, heating:

![Panel on the wall](docs/images/photos/08-panel-on-wall.jpg)

![Home screen while heating](docs/images/photos/09-ui-heating.jpg)

The home screen: "Nahřívá se · připraveno asi v 00:50" = heating up, ready at about 00:50. "Vypnout" = switch off.
Teplota = target temperature, Po nahřátí = session length once ready, Světlo = light, Výkon = power.

## Files

| Path | Content |
|---|---|
| [docs/how-it-works.md](docs/how-it-works.md) | the old system, safety layers, programs, measuring |
| [docs/wiring.md](docs/wiring.md) | GPIOs, ribbon, RJ12 plug, link, display cable, CTs, board M |
| [docs/ha-entities.md](docs/ha-entities.md) | Home Assistant entities |
| [BOM.md](BOM.md) | parts |
| [hardware/schematic.svg](hardware/schematic.svg) | complete schematic (net labels), [netlist.txt](hardware/netlist.txt) as a pin list |
| [hardware/connectors.png](hardware/connectors.png) | RJ12 and ribbon pinout |
| [hardware/board-M.png](hardware/board-M.png), [board-A.png](hardware/board-A.png), [board-B.png](hardware/board-B.png) | perfboard build sheets: parts, wires, bridges, order of work |
| [hardware/assembly.png](hardware/assembly.png) | everything in the box, all cables, build order |
| [hardware/drill-template-7.pdf](hardware/drill-template-7.pdf) | spacer holes in the old backplate, print at 100 % |
| [case/](case) | STL: display cover, sensor cassette, trays M / A / B / ZMPT, CT holders, screw sleeve, door magnet holder |
| [esphome/](esphome) | firmware: `sauna-controller.yaml` and `sauna-display-7.yaml` (+ `packages/`, `fonts/`, `*.h`) |
| [ha/](ha) | Home Assistant card |
| [src/](src) | Python generators for everything in `hardware/` and `case/` |

## Build and flash

1. Read [docs/wiring.md](docs/wiring.md). With the ribbon unplugged and the box powered, measure the SA-M3 header:
   row 1 → row 3 ≈ 19 V, row 1 → row 2 ≈ 1 V. Then switch off.
2. Print the trays, cover and holders (PC-FR, ASA-FR or PETG-V0: there is mains in the box), drill the backplate with
   the template, solder the boards from the build sheets. Check every board with a meter before power.
3. Check the cabin sensor's wire colours against the RJ12 table in the wiring doc. Make a new 16-wire ribbon with an IDC
   plug at each end.
4. Copy `esphome/secrets.yaml.example` to `secrets.yaml` and fill it in (including the panel's location for the
   automatic light/dark theme). Flash `sauna-controller.yaml` to the ESP32-C6 and `sauna-display-7.yaml` to the display
   over USB; later updates go over WiFi. In `packages/sauna-core.yaml`, replace the house-specific entity IDs (weather,
   the water-leak text sensor and the main water valve, see `docs/ha-entities.md`) with yours or delete them.
5. Bench test without mains: 5 V into board A, the display connects, the watchdog gate on board B reads ~3 V.
6. Install, then have an electrician check the mains side. First power-up with the heater breaker off: the panel's
   service page clicks each relay for 5 s. Then heat and calibrate voltage and current against a meter
   (`ct_clamp` factors and the ZMPT factor in `sauna-controller.yaml`).

`src/` regenerates the drawings: `python src/hardware/gen_schematic.py`, `boards.py`, `gen_perfboards.py`,
`gen_buildsheet.py M A B`, `gen_assembly.py`, `gen_connectors.py`, `gen_overview.py`; the 3D parts are in `src/model/`
(see its README). Python 3 with matplotlib, Pillow, trimesh and manifold3d; the SVG to PNG step uses headless Edge.

## Lessons learned

- **No TVS diode on the 1-Wire line.** A P6KE6.8A on the long sensor cable added so much capacitance that the DS1820
  vanished. The bus is only searched at boot, so after a fix the controller needs a restart.
- **Check RJ12 contact numbering with a meter.** Jack, plug and datasheet drawings are easy to read mirror-inverted.
- **The SA-M3 "12 V" rail is ~19 V unregulated** (~17 V loaded). Size dividers for 21 V.
- **The SA-M3 relay inputs are NPN bases** (high = on). The first design sank them with a ULN2003, which cannot work.
- **Measure the SA-M3 header live.** Ohm readings on the unpowered board did not show which pin is supply in and which
  is supply out.
- **9600 Bd was too slow** for the display link: a 350-byte packet blocked the loop long enough for the watchdog to drop
  the relays. 115200 Bd fixed it.
- **The watchdog input needs a pull-down,** or it floats while the ESP is in reset.
- **Stagger the CTs.** Side by side they read each other's field.
- **ZMPT101B on 3.3 V gives a tiny signal.** Plain RMS jumped by volts; a sine fit is steady.
- **CTs after the relays** read a true 0 A at idle, which makes the stuck-relay check reliable.

## Limits

- Tested on one sauna only.
- The door reed is not fitted yet, so the door pause and the HA start gate are not tested with a real door. An open
  door terminal reads as "door open". The door magnet holder STL fails the print check (two
  bodies, needs support) and is untested.
- The SHT40 in the cover reads about 2.2 °C high from the display's own heat; the firmware subtracts 2.2 °C (checked
  against a Tado in the same room). During a session it still reads about 1 °C high; that was measured only with the
  sauna at 40–47 °C, not at full temperature.
- The display's diagnostics page labels the coil supply "12 V"; it is the ~19 V rail.
- The DS1820 is powered with 5 V. 3.3 V was not tried.
- The firmware still contains some house-specific Home Assistant entity IDs (see step 4 above).

## Safety

This touches a 400 V, 6 kW heater. Board M and the SA-M3 are at mains potential. Switch off the sauna's breaker before
opening the box, use only flame-retardant filament, keep insulated wire on the mains board, and have a qualified
electrician check the installation before the first power-up. The original thermal fuse must stay in the relay coil
supply; never bridge it. You do this at your own risk.

This is an independent hobby project. It is not affiliated with or endorsed by EDS (Electronic Design and Service),
SaunaTop, SAWO or any other manufacturer named here. Product names are trademarks of their owners.
