# Câblage

## Architecture

```
Sondes pH + ORP dédiées ─┐
DS18B20 eau / extérieur ─┼─► ESP32-POE-ISO (ESPHome) ─ Ethernet ─► Home Assistant
SHT45 local ─────────────┤
XKC bidons, volet, PAC ──┘         (ou entrées de la barrette)

Barrette Waveshare 8 relais ─ Modbus TCP :502 ─► intégration Pool Modbus Relays
        │
   contacteurs ─ cascade, lumière, pompes Cl/pH, PAC
```

L’Arduino HTTP (`ouvre` / `ferme`) peut rester en parallèle le temps de la migration (`pool_http_actuators`).

## ESP32-POE-ISO

| Signal | Broche | Notes |
|--------|--------|--------|
| I2C SDA | GPIO13 | ADS1115 + SHT45 |
| I2C SCL | GPIO16 | |
| 1-Wire | GPIO14 | 4,7 kΩ vers 3,3 V |
| Bidon chlore | GPIO32 | XKC via level-shifter, pulldown |
| Bidon pH | GPIO33 | idem |
| Volet | GPIO4 | contact sec, pull-up, inversé |
| PAC marche | GPIO2 | contact sec, pull-up, inversé |
| Ethernet | interne | ne pas recâbler 12/17/18/19/21–23/25–27 |

Alimenter les interfaces DFRobot en **3,3 V** pour que la sortie analogique reste ≤ 3,3 V (entrée ADS1115). Masse commune côté ESP / ADS / SHT / DS18.

Les sondes pH et ORP restent isolées côté eau. Ne pas relier la masse des régulateurs existants à l’ESP.

## ADS1115

- A0 ← sortie analogique pH  
- A1 ← sortie analogique ORP  
- A2 / A3 libres (pression filtre plus tard)

## Barrette relais

Relais = contacts secs. Pour 230 V (PAC, projecteur, pompes) : bobine de contacteur commandée par le relais, puissance sur le contacteur, protection amont.

Entrées Waveshare : contacts secs uniquement (pas de 230 V sur DI).

## Calibration pH / ORP

1. Lire `Pool pH voltage` / `Pool ORP voltage` dans HA.  
2. Tampon pH 7 → noter V7, tampon pH 4 → calculer la pente.  
3. Reporter `v7` et `slope` dans `esphome/pool-sensors.yaml`, reflasher.  
4. ORP : solution étalon, ajuster `offset_mv`.

Les valeurs `1.50` / `0.18` / `2500` du YAML sont des **points de départ**, pas une calibration usine.
