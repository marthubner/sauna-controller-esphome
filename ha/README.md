# Home Assistant card

`sauna-card.js` is a plain custom card without dependencies, in Czech, with the same words and colours as the panel.

1. Copy `sauna-card.js` to `/config/www/` and add it as a dashboard resource (`/local/sauna-card.js`, JavaScript module).
2. Add the card:

```yaml
type: custom:sauna-card              # status, start / stop, program, temperature, length, light
---
type: custom:sauna-card
mode: plan                           # weekly plan: 7-day strip + editor for the chosen day
---
type: custom:sauna-card
mode: service                        # connections, thermal fuse, phases, display sensors
```

The entity IDs are fixed at the top of the file (`E`, `SV`). They match the firmware's default names
(`friendly_name: Sauna`), see [../docs/ha-entities.md](../docs/ha-entities.md).

**Starting from the card** asks for a confirmation first (an overlay, the card does not move): that nothing lies on or
near the heater and nobody is shut in the cabin. Confirming presses `button.sauna_kabina_zkontrolovana` (the cabin check)
and then starts. With the door open the start button is disabled.

History charts (temperature, power, phase currents) are left to standard cards, for example `apexcharts-card` with
`switch.sauna_sauna` and `sensor.sauna_teplota_v_saune`.
