# Wiring

All tables here describe the finished build. The full circuit is in [hardware/schematic.svg](../hardware/schematic.svg)
(net labels: equal names are connected) and as a pin list in [hardware/netlist.txt](../hardware/netlist.txt).

![Connectors to the old electronics](../hardware/connectors.png)

## ESP32-C6 pins (board A)

| GPIO | Function | GPIO | Function |
|---|---|---|---|
| 0 | ZMPT101B output (L1 voltage) | 18 | coil-supply sense (divider 3 × 10 k + 5.6 k) |
| 2 | CT L1 (left relay) | 19 | watchdog heartbeat → 74HC123 |
| 3 | CT L2 (middle relay) | 20 | light relay |
| 1 | CT L3 (right relay) | 21 | heater relay L1 (left) |
| 6 | door reed (closed = door closed) | 22 | heater relay L2 (middle) |
| 7 | DS1820 cabin sensor (1-Wire) | 23 | heater relay L3 (right) |
| 10 | UART TX → display IO18 | 11 | UART RX ← display IO17 |

Avoided: strapping pins 4/5/8/9/15, USB 12/13, UART0 16/17. UART runs at **115200 Bd** (see the README, lessons).

## SA-M3 header (2 × 8, ribbon)

The old front panel (EDS SA-P4) was connected to the power board with a 16-wire ribbon. Both pins of a row carry the
same signal. Row 1 is the pin next to the SA-M3's big electrolytic capacitor.

| Row | Signal | Board B |
|---|---|---|
| 1 | GND | GND |
| 2 | coil supply **into** the SA-M3 (common of all 4 relay coils) | BC327 collector |
| 3 | unregulated DC **out of** the SA-M3, ~19 V idle, ~17 V with relays on | → RJ12 contact 4 (black) → thermal fuse |
| 4 | light relay input | RS1 1 k ← GPIO20 |
| 5 | – | – |
| 6 | heater relay L1 (left) | RS2 1 k ← GPIO21 |
| 7 | heater relay L2 (middle) | RS3 1 k ← GPIO22 |
| 8 | heater relay L3 (right) | RS4 1 k ← GPIO23 |

The relay inputs are NPN transistor bases behind 4.7 kΩ on the SA-M3: drive them **high** to switch a relay on.
A 3.3 V GPIO through 1 kΩ is enough.

Use a **new** 16-wire cable with an IDC plug at each end and leave the old panel's ribbon alone: the red wire (row 1, GND)
goes to the SA-M3 pins next to the big capacitor and to column 12 of J1 on board B. Ignore the triangles on the IDC plugs.

**Measure the header live before plugging in board B** (ribbon unplugged, power on): row 1 → row 3 ≈ 19 V,
row 1 → row 2 ≈ 1 V. A resistance measurement on an unpowered SA-M3 does not tell rows 2 and 3 apart.

## Cabin sensor (RJ12 6P6C)

The cabin sensor head EDS SA-C1-1 contains a Dallas **DS1820** (1-Wire) and a **128 °C thermal fuse**. The original
sensor head, 6-wire cable and RJ12 plug stay exactly as they were. Wire order in the plug, looking into it:

| Contact | Wire | Signal |
|---|---|---|
| 1 | white | DQ, 1-Wire data (100 Ω → GPIO7, 4.7 kΩ pull-up to 3.3 V) |
| 2 | red | 5 V, DS1820 VDD (board A 5 V via link wire 11) |
| 3 | bare | GND |
| 4 | black | thermal fuse, one end: rail out (SA-M3 row 3) |
| 5 | – | not connected |
| 6 | blue | thermal fuse, other end: rail back → BC327 emitter + sense divider |

Contacts 4 and 6 are the fuse loop; which end gets the rail does not matter. The loop sits in series with **all** relay
coils, so an overheated cabin switches the heater off in hardware, whatever the firmware does. GPIO18 sees the rail
after the fuse, so the firmware knows when the fuse has blown or the plug is out.

Nothing was changed on the sensor side; board B's jack is wired to match the original plug. Check your own head before
you rely on the colours: the DS1820 pinout (flat face towards you) is GND, DQ, VDD from left to right.

Check with a meter which leg of the jack is contact 1 before soldering it (on board B it must land on hole (5,7)).
The DS1820 runs on 5 V here; whether it would also run on 3.3 V over this cable was not tested.

## Link between board A and board B (11 wires, ~6–8 cm)

| Wire | Net | Wire | Net |
|---|---|---|---|
| 1 | 3V3 | 7 | relay L1 |
| 2 | door | 8 | relay L2 |
| 3 | 1-Wire DQ | 9 | relay L3 |
| 4 | coil-supply sense | 10 | GND |
| 5 | watchdog heartbeat | 11 | 5 V (cabin sensor VDD) |
| 6 | light relay | | |

On board A the pads run up the left edge (wire 1 at the bottom), on board B along the bottom edge (wire 1 on the left).
A strip of ribbon cable keeps them in order.

## Display cable (4 wires, JST-SM inline plug)

| Pin | Board A | Display | |
|---|---|---|---|
| 1 | 5 V | P1 +5V | |
| 2 | GND | P1 GND | |
| 3 | GPIO10 (TX) | P4 IO18 (RX) | controller → display |
| 4 | GPIO11 (RX) | P4 IO17 (TX) | display → controller |

The female (shrouded) half sits on the wall side, because it carries 5 V when the cover is off.
Sensors in the cover: SHT40 (0x44), VL53L0X (0x29) and VEML7700 (0x10) in parallel on the display's **P5 3.3 V** and
P3 IO19 (SDA) / IO20 (SCL). Do not power them from 5 V. Details: [hardware/display-7-wiring.png](../hardware/display-7-wiring.png),
[hardware/display-plug.png](../hardware/display-plug.png).

## Heater phases and CTs

Each heater phase leaves the SA-M3 through its relay. The stiff cores from the wall end in a Wago 221-412. From there a
2.5 mm² silicone pigtail runs through **its own CT only** to the relay's heater terminal. CT L1 belongs to the left
relay, L2 to the middle one, L3 to the right one. The CTs sit after the relays, so they read a true 0 A while idle.

Mount the CTs staggered, not flat side by side: right next to each other they pick up each other's field.

## Board M (230 V)

L1 comes from SA-M3 terminal 15, N from the N bridge. In this box the original neutral bridge was removed: the former
PE bar now serves as the N bridge, and the protective-earth conductors are joined behind the sauna wall instead. Board M fuses L (T 500 mA), clamps it with the varistor and
feeds the IRM-10-5 and, through the same fuse, the ZMPT101B. 5 V and GND go to board A with two soldered wires.
**Everything on board M is at mains potential.** Use insulated wire only, and have an electrician check the mains
connections before the first power-up.

## Board layouts and build order

| Sheet | Content |
|---|---|
| [hardware/assembly.png](../hardware/assembly.png) | where everything sits in the box, all cables, side view of the layers, build order |
| [hardware/board-M.png](../hardware/board-M.png) | board M: parts, wires, bridges, order of work |
| [hardware/board-A.png](../hardware/board-A.png) | board A |
| [hardware/board-B.png](../hardware/board-B.png) | board B |
| [hardware/drill-template-7.pdf](../hardware/drill-template-7.pdf) | holes for the spacers in the old backplate (print at 100 %) |
| [hardware/zmpt-mount.png](../hardware/zmpt-mount.png), [screw-sleeve.png](../hardware/screw-sleeve.png), [door-reed-mount.png](../hardware/door-reed-mount.png) | details |

The board drawings come from `src/hardware/boards.py` (part positions) and `src/hardware/gen_perfboards.py`, which routes
every net of the schematic and checks that each one is connected. The wire routes are generated: board B in this
repository is a clean layout of the final circuit, not a copy of the hand-reworked prototype in the photos.
