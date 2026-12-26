# How it works

![System overview](images/system-overview.png)

## The old sauna

The sauna has a SAWO SCA-60NS heater (6 kW, three 2 kW elements on 3N~ 400 V) and a SaunaTop control box by EDS from
around 2003:

- **EDS SA-M3 power board** on the backplate: three heater relays, a light relay, a small transformer with an unregulated
  DC rail (~19 V) and the mains terminals.
- **EDS SA-P4 front panel** in the lid: microcontroller, 7-segment display and buttons, connected to the SA-M3 with a
  16-wire ribbon.
- **Cabin sensor head EDS SA-C1-1** under the cabin ceiling: a Dallas DS1820 temperature sensor and a 128 °C thermal
  fuse, on a 6-wire cable with an RJ12 plug.

This project replaces only the SA-P4, which still works and is kept intact. The power board, its relays, the
sensor head and all mains wiring stay as they were.

## What the new parts do

- **Controller (ESP32-C6, board A + B)** makes every heating decision. It reads the cabin temperature, switches the
  relays on the SA-M3 through the old ribbon, measures voltage and the three phase currents, and runs the safety checks.
  It works without WiFi, Home Assistant or the display. After a reset heating is always off.
- **Display (Sunton 7", own ESP32-S3)** only shows state and sends requests: start, stop, target temperature, duration,
  program, light, weekly plan, relay test. The two talk over a 4-wire UART cable (ESPHome `packet_transport`,
  encrypted, 115200 Bd). If the display dies, the controller keeps running a session and stops it on time.
- **Home Assistant** connects to both over the ESPHome API.

## Relay drive

The SA-M3 relay inputs are NPN transistor bases behind 4.7 kΩ: high = relay on. Each one is driven straight from a GPIO
through 1 kΩ. The three heater relays switch on one second apart to soften the inrush.

The relay coils share one supply pin on the SA-M3 header (row 2). That pin is fed through a chain that has to be intact
for any relay to pull in:

```
SA-M3 rail ~19 V (row 3) -> RJ12 4 (black) -> 128 °C fuse in the cabin -> RJ12 6 (blue) -> BC327 (watchdog) -> row 2 -> all 4 coils
```

## Safety layers

They are independent of each other:

1. **Thermal fuse 128 °C** in the sensor head, in series with all relay coils. Pure hardware.
2. **Hardware watchdog**: the ESP toggles GPIO19 every loop. A 74HC123 one-shot (~0.45 s) keeps an IRLZ44N on, which
   turns on the BC327 high-side switch in the coil supply. If the firmware hangs, resets or detects an overheat or a
   sensor fault, the heartbeat stops and all relays drop within half a second. A 10 kΩ pull-down holds the input low
   while the ESP is in reset.
3. **Firmware** (control loop once per second):

| Check | Reaction | Message on the panel / in HA |
|---|---|---|
| cabin sensor missing or no reading for 30 s | fault, heating off | Čidlo teploty nefunguje |
| cabin ≥ 120 °C | latched fault | Přehřátí |
| below target − 10 °C, heating, and less than +5 °C in 20 min | fault | Teplota neroste |
| heating wanted but no coil supply (fuse blown, plug out) | fault | Tepelná pojistka / napájení relé |
| current on any phase for 15 s while no relay is commanded | fault | Relé nevypnulo |
| heating for 30 s and one phase draws < 2 A | fault | Výpadek fáze nebo topné spirály |
| session time over, or 6 h of heating (EN 60335-2-53) | stop | – |
| door open while heating | pause after 10 s, stop after 10 min | – |

The target is limited to 105 °C at the sensor. Overheat and a stuck relay can only be cleared from Home Assistant, after
someone has looked at the sauna.

## Starting from Home Assistant

A start from the panel or from a plan set on the panel needs nothing else. A start from Home Assistant (a remote start)
needs a cabin check: the controller accepts it only with the door closed and only if nobody has opened the door since
the cabin was last checked. Using the panel counts as a check, and so does `button.sauna_kabina_zkontrolovana`.
The Home Assistant card handles this in one step: its start confirmation ("nothing lies on or near the heater, nobody is
shut in the cabin") presses the cabin-check button and then starts.

## Programs

| Program | Target | Length |
|---|---|---|
| Finská | 90 °C | 2 h |
| Klasická | 80 °C | 3 h |
| Jemná | 65 °C | 3 h |
| Bio | 55 °C | 2 h |

Changing the target or the length by hand turns the program into "Vlastní". The length counts from the moment the cabin
is ready (target − 1.5 °C). The program table and the heat-up estimate live in one file, `esphome/sauna_programs.h`,
shared by the controller and the display.

## Plans

Both plans live in the controller, so they work without the panel. Each one gives a time when the cabin should be
ready; the controller starts early by an estimate: about 1.1 °C per minute from at most 40 °C, plus 5 minutes, at
least 10 minutes. That rate is a guess so far: the sauna has only been run to about 40 °C.

- **Weekly plan**: per weekday on/off, ready time and program.
- **One-off plan** ("Naplánovat" on the panel, or `switch.sauna_jednorazovy_plan` + date and time in HA): one start
  at a date and time. If the controller was off and comes back more than 30 minutes after that time, the plan is
  dropped rather than starting late. A one-off plan set on the panel counts as a cabin check; one turned on from Home
  Assistant starts only if the cabin check still holds at that moment (see above). The light
switches itself off 15 minutes after a session.

## Measuring

- **Voltage**: ZMPT101B on L1, sampled into GPIO0. The module's output is small (~0.06 V RMS), so a plain RMS picked up
  noise and jumped by several volts. The firmware now fits a 50 Hz sine to the samples and uses its amplitude.
  It was calibrated against a Shelly plug meter.
- **Current**: three Talema AC1010 CTs with 100 Ω burdens on a shared 1.65 V bias, RMS by ESPHome `ct_clamp`.
  Readings below 0.3 A are shown as 0.
- **Power and energy**: voltage × the three currents, summed per day and in total.
- **Cabin temperature**: the original DS1820 over 1-Wire, 4.7 kΩ pull-up to 3.3 V, 100 Ω series resistor.
- **Display sensors**: SHT40 room temperature and humidity, VL53L0X wakes the screen when someone steps up, VEML7700 dims
  the backlight. The SHT40 sits inside the cover and reads about 2.2 °C high from the display's own heat; the firmware subtracts that.

## Display

The UI is ESPHome LVGL on the 800 × 480 screen, in Czech: a home screen with the cabin temperature, program and the
start button, a heating view with time left and power, programs, a weekly plan, and a service page with diagnostics,
an event log and a relay test (one relay for 5 s, never while heating). Its settings (look, brightness, night screen-off,
proximity wake, dimming) are also Home Assistant entities, see [ha-entities.md](ha-entities.md). The fonts are Inter with tabular figures
(`esphome/fonts/make_tnum.py`).
