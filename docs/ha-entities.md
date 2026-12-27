# Home Assistant entities

The names (what HA shows) are in Czech because the sauna is used in Czech; the entity IDs are English. ESPHome derives
IDs from the names, so they were renamed once in HA after the first connection: on a new install, rename them the same
way or adjust the card. Example values are from an idle sauna. Device `sauna-controller` (friendly name "Sauna") with
two sub-devices for the plans, and device `sauna-display-7`.

## Controller

| Entity | Name | Example | Notes |
|---|---|---|---|
| `switch.sauna` | Sauna | off | start / stop. A start from HA is refused unless `binary_sensor.sauna_remote_start_allowed` is on |
| `switch.sauna_light` | Světlo v sauně | off | cabin light; off by itself 15 min after a session |
| `select.sauna_program` | Program | Klasická | Finská, Klasická, Jemná, Bio, Vlastní |
| `number.sauna_target_temperature` | Cílová teplota | 80 | °C at the sensor, 40–105 |
| `number.sauna_session_length` | Délka saunování | 180 | minutes, counted from "ready" |
| `sensor.sauna_temperature` | Teplota v sauně | 23.8 °C | cabin sensor (DS1820) |
| `sensor.sauna_remaining` | Zbývá | 0 | minutes left |
| `sensor.sauna_power` | Výkon | 0 kW | |
| `sensor.sauna_energy_today` / `sensor.sauna_energy_total` | Energie dnes / celkem | 1.09 / 3.03 kWh | |
| `sensor.sauna_voltage_l1` | Napětí L1 | 235.2 V | ZMPT101B, sine fit |
| `sensor.sauna_current_l1` / `_l2` / `_l3` | Proud L1 / L2 / L3 | 0 A | < 0.3 A shows as 0 |
| `binary_sensor.sauna_status` | Stav | on | controller online |
| `binary_sensor.sauna_heating` | Topení | off | elements on right now (thermostat) |
| `binary_sensor.sauna_ready` | Připraveno | off | cabin reached target − 1.5 °C |
| `binary_sensor.sauna_door` | Dveře otevřené | off | door reed |
| `binary_sensor.sauna_remote_start_allowed` | Start z HA povolen | on | door not opened since the panel was last used |
| `binary_sensor.sauna_relay_supply` | Napájení relé (tepelná pojistka) | on | relay coil supply after the 128 °C fuse |
| `binary_sensor.sauna_display_link` | Displej spojení | on | UART link to the display |
| `binary_sensor.sauna_fault` | Porucha | off | any fault |
| `sensor.sauna_fault_description` | Porucha – popis | OK | fault text, see [how-it-works.md](how-it-works.md) |
| `button.sauna_acknowledge_fault` | Potvrdit poruchu | | clears a fault once its cause is gone |
| `button.sauna_cabin_checked` | Kabina zkontrolována | | marks the cabin as checked for a remote start |
| `button.sauna_restart` | Restart | | |
| `sensor.sauna_sessions_today` | Saunování dnes | 0 | sessions today that reached "ready" or ran ≥ 30 min |
| `sensor.sauna_last_heat_up` | Poslední nahřátí | 42 min | start → ready, last session |
| `sensor.sauna_max_temperature_today` | Max. teplota dnes | 81 °C | highest cabin temperature today while on |
| `sensor.sauna_zmpt_adc_min` / `_max` | ZMPT ADC min / max | 1.574 / 1.777 V | diagnostic: raw ADC range of the voltage input |
| `sensor.sauna_wifi_signal` · `sensor.sauna_uptime` · `sensor.sauna_firmware_version` | Wi-Fi signál · Doba běhu · Verze firmwaru | | diagnostic |

### Sub-device "Sauna – týdenní plán"

On / off switches are controls, the ready time and program of each day are under Nastavení. Day names start with a
digit so the HA device page (which sorts by name) shows them in weekday order.

| Entity | Name | Example | Notes |
|---|---|---|---|
| `switch.sauna_weekly_plan` | 0 Celý týden | off | weekly plan on / off |
| `switch.sauna_weekly_plan_mon` … `_sun` | 1 Pondělí … 7 Neděle | off | one day of the plan |
| `time.sauna_weekly_plan_mon_time` … `_sun_time` | 1 Pondělí – připraveno v … | 18:30 | the time the cabin should be ready |
| `select.sauna_weekly_plan_mon_program` … `_sun_program` | 1 Pondělí – program … | Jemná | |

### Sub-device "Sauna – jednorázový plán"

| Entity | Name | Example | Notes |
|---|---|---|---|
| `switch.sauna_one_off_plan` | Zapnuto | off | one-off plan: ready at the date and time below. Turned on from HA, a time already over becomes the next one; the start then needs the cabin check (like a start from HA). Set on the panel, it counts as checked |
| `datetime.sauna_one_off_plan_time` | Připraveno v | 2026-12-27 19:00 | when the cabin should be ready; the controller starts early enough. Dropped if the controller was off for more than 30 min past it |
| `select.sauna_one_off_plan_program` | Program | Finská | program it starts with |

## Display

| Entity | Example | Notes |
|---|---|---|
| `light.sauna_display_backlight` | on | |
| `sensor.sauna_display_room_temperature` | 25.9 °C | SHT40 inside the cover, −2.2 °C offset for self-heating |
| `sensor.sauna_display_room_humidity` | 58.6 % | |
| `sensor.sauna_display_room_light` | 0 lx | VEML7700 |
| `sensor.sauna_display_proximity` | | VL53L0X |
| `sensor.sauna_display_vl53_restarts` | 0 | diagnostic: VL53L0X restarts after a stuck reading |
| `sensor.sauna_display_wifi_signal` · `_doba_behu` · `_verze_firmwaru` | | diagnostic |
| `button.sauna_display_screen_off` / `_probudit_obrazovku` | | screen off (a tap wakes it) / on |
| `button.sauna_display_restart` | | restarts the panel only; the sauna keeps running |

### Display settings

The same settings as Nastavení on the panel; a change on either side shows on the other within 2 s. The last ones have
no screen on the panel. Defaults are the values the firmware used before they became settings.

| Entity | Default | Notes |
|---|---|---|
| `select.sauna_display_theme` | Světlý | Světlý, Tmavý, Automaticky (dark while the sun is down: sun position computed on the panel from its location in `secrets.yaml`, no HA needed) |
| `switch.sauna_display_auto_brightness` | off | brightness follows the room light |
| `number.sauna_display_brightness` | 100 % | fixed brightness; setting it turns automatic brightness off |
| `switch.sauna_display_night_screen_off` | on | screen off at night (not while the sauna is on or there is a fault) |
| `time.sauna_display_night_from` / `_do` | 0:00 / 8:00 | night window |
| `number.sauna_display_proximity_wake_distance` | 0.5 m | wake when someone is closer; 0 = off |
| `number.sauna_display_dim_delay` | 45 s | idle screen + dimming after this long without a touch |
| `number.sauna_display_dim_brightness` | 35 % | brightness on the idle screen (at most) |
| `number.sauna_display_home_timeout` | 300 s | back to the home page after this long |
| `number.sauna_display_night_blank_delay` | 60 s | at night: screen off again this long after a tap |
| `number.sauna_display_auto_brightness_dark_lux` / `_plne_nad` / `_minimum` | 5 lx / 300 lx / 10 % | automatic brightness: minimum below the first, 100 % above the second |

## House entities the panel reads (water alarm)

| Entity | Used for |
|---|---|
| `sensor.water_leak_rooms` | Template helper: rooms of every leak (moisture) sensor that reports water, comma separated, empty when dry. Picks up new sensors on its own. A newly wet room opens the panel's full-screen water alarm. |
| `switch.uzaver_vody` | Main water valve (on = open). When the house automation shuts it, the alarm says so; with no leak it shows "Voda je uzavřená". |

Template of the helper (Settings → Helpers → Template → Sensor):

```jinja
{% set ns = namespace(r=[]) %}
{% for s in states.binary_sensor | selectattr('attributes.device_class', 'defined')
     | selectattr('attributes.device_class', 'eq', 'moisture') | selectattr('state', 'eq', 'on') %}
  {% set ns.r = ns.r + [(area_name(s.entity_id) or s.name) | replace(' - ', ' ')] %}
{% endfor %}
{{ ns.r | unique | sort | join(', ') }}
```

Both entity IDs are substitutions in `packages/sauna-core.yaml` (`ha_leak_rooms`, `ha_water_valve`).
