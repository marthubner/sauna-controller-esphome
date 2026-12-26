# Home Assistant entities

The names are in Czech because the sauna is used in Czech; the entity IDs follow from them. Example values are from an
idle sauna. Device `sauna-controller` (friendly name "Sauna") and device `sauna-display-7`.

## Controller

| Entity | Name | Example | Notes |
|---|---|---|---|
| `switch.sauna_sauna` | Sauna | off | start / stop. A start from HA is refused unless `binary_sensor.sauna_start_z_ha_povolen` is on |
| `switch.sauna_svetlo_v_saune` | Světlo v sauně | off | cabin light; off by itself 15 min after a session |
| `select.sauna_program` | Program | Klasická | Finská, Klasická, Jemná, Bio, Vlastní |
| `number.sauna_cilova_teplota` | Cílová teplota | 80 | °C at the sensor, 40–105 |
| `number.sauna_delka_saunovani` | Délka saunování | 180 | minutes, counted from "ready" |
| `sensor.sauna_teplota_v_saune` | Teplota v sauně | 23.8 °C | cabin sensor (DS1820) |
| `sensor.sauna_zbyva` | Zbývá | 0 | minutes left |
| `sensor.sauna_vykon` | Výkon | 0 kW | |
| `sensor.sauna_energie_dnes` / `_celkem` | Energie dnes / celkem | 1.09 / 3.03 kWh | |
| `sensor.sauna_napeti_l1` | Napětí L1 | 235.2 V | ZMPT101B, sine fit |
| `sensor.sauna_proud_l1` / `_l2` / `_l3` | Proud L1 / L2 / L3 | 0 A | < 0.3 A shows as 0 |
| `binary_sensor.sauna_stav` | Stav | on | controller online |
| `binary_sensor.sauna_topeni` | Topení | off | elements on right now (thermostat) |
| `binary_sensor.sauna_pripraveno` | Připraveno | off | cabin reached target − 1.5 °C |
| `binary_sensor.sauna_dvere_otevrene` | Dveře otevřené | off | door reed |
| `binary_sensor.sauna_start_z_ha_povolen` | Start z HA povolen | on | door not opened since the panel was last used |
| `binary_sensor.sauna_napajeni_rele_tepelna_pojistka` | Napájení relé (tepelná pojistka) | on | relay coil supply after the 128 °C fuse |
| `binary_sensor.sauna_displej_spojeni` | Displej spojení | on | UART link to the display |
| `binary_sensor.sauna_porucha` | Porucha | off | any fault |
| `sensor.sauna_porucha_popis` | Porucha – popis | OK | fault text, see [how-it-works.md](how-it-works.md) |
| `button.sauna_potvrdit_poruchu` | Potvrdit poruchu | | clears a fault once its cause is gone |
| `button.sauna_kabina_zkontrolovana` | Kabina zkontrolována | | marks the cabin as checked for a remote start |
| `button.sauna_restart` | Restart | | |
| `switch.sauna_tydenni_plan` | Týdenní plán | off | weekly plan on / off |
| `switch.sauna_plan_po` … `_ne` | Plán Po … Ne | off | one day of the plan |
| `select.sauna_plan_po_program` … | Plán Po – program | Jemná | |
| `time.sauna_plan_po_pripraveno_v` … | Plán Po – připraveno v | 18:30 | the time the cabin should be ready |
| `sensor.sauna_zmpt_adc_min` / `_max` | ZMPT ADC min / max | 1.574 / 1.777 V | diagnostic: raw ADC range of the voltage input |

## Display

| Entity | Example | Notes |
|---|---|---|
| `light.sauna_display_7_display_backlight` | on | |
| `sensor.sauna_display_7_room_temperature` | 25.9 °C | SHT40 inside the cover, −2.2 °C offset for self-heating |
| `sensor.sauna_display_7_room_humidity` | 58.6 % | |
| `sensor.sauna_display_7_room_light` | 0 lx | VEML7700 |
| `sensor.sauna_display_7_panel_proximity` | | VL53L0X |
