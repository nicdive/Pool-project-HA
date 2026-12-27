# Liste matériel — projet piscine HA

Références à commander. Les prix sont indicatifs (TTC, marché FR/EU, hors frais de port).  
Ne **pas** partager les sondes pH/redox déjà branchées sur tes régulateurs : HA a besoin de **ses propres** sondes sur le même by-pass.

## 1. Actionneurs (remplace l’Arduino Uno)

| Qté | Référence | Rôle | Où chercher |
|-----|-----------|------|-------------|
| 1 | **Waveshare Modbus POE ETH Relay (B)** 8 canaux | Relais Ethernet + 8 entrées, Modbus TCP port 502 | waveshare.com, Amazon, Gotronic |
| 1 | Switch PoE ou injecteur PoE 802.3af | Alim de la barrette si tu n’as pas de switch PoE | boutique réseau |
| 5 | Contacteurs / relais de puissance 230 V | PAC, éclairage, pompes si le contact 10 A de la carte ne suffit pas | matériel électrique |
| — | Ta barrette actuelle | À garder **seulement** si elle parle déjà Modbus TCP (port 502). Sinon, la Waveshare ci-dessus. | — |

Affectation relais prévue :

1. Cascade  
2. Éclairage piscine  
3. Pompe chlore  
4. Pompe pH  
5. Alim PAC  
6–8. réserve (filtration, by-pass, etc.)

Affectation entrées (contacts secs) :

1. Volet ouvert  
2. PAC en marche  
3. Bidon chlore OK (si tu ne passes pas par l’ESP)  
4. Bidon pH OK  

## 2. Capteurs (remplace l’Arduino Mega / XPL)

### Contrôleur (choisir **une** carte)

| Qté | Référence | Pourquoi |
|-----|-----------|----------|
| 1 | **Olimex ESP32-POE-ISO** | Recommandé : Ethernet + PoE + isolation galvanique, assez de GPIO | olimex.com, Mouser |
| 1 | *ou* **WT32-ETH01** | Moins cher, Ethernet, moins de broches | AliExpress, Amazon |

YAML : `esphome/pool-sensors.yaml` (Olimex) ou `esphome/pool-sensors-wt32.yaml`.

### Chimie eau (sondes **dédiées HA**)

| Qté | Référence | Rôle |
|-----|-----------|------|
| 1 | **DFRobot Gravity Analog Industrial pH Meter V2 — SEN0169-V2** | Interface pH isolée, sortie 0–3 V |
| 1 | Sonde pH BNC piscine (compatibles SEN0169, câble ≥ 3 m) | Mesure pH |
| 1 | **DFRobot Gravity Analog ORP Meter — SEN0165** *ou* **SEN0464 ORP Pro** | Interface redox |
| 1 | Sonde ORP BNC piscine | Mesure redox |
| 1 | **DFRobot Gravity ADS1115 — DFR0553** *ou* module ADS1115 16 bits | Convertisseur, bien plus stable que l’ADC ESP32 |
| 1 | Chambre / porte-sondes by-pass 50 mm (2 ou 3 logements) | Montage pH + ORP (+ T°) |
| 1 | Solutions tampon **pH 4,01** et **pH 7,01** | Calibration |
| 1 | Solution étalon ORP **225 mV** ou **468 mV** | Calibration redox |

### Températures / humidité

| Qté | Référence | Rôle |
|-----|-----------|------|
| 1 | **DS18B20** inox étanche + doigt de gant 1/2" | Température eau |
| 1 | **DS18B20** + boîtier abri Stevenson | Température extérieure |
| 1 | Résistance **4,7 kΩ** | Pull-up 1-Wire |
| 1 | **Sensirion SHT45** (breakout Adafruit, DFRobot ou équivalent I2C 0x44) | Humidité + T° local technique |

### Niveaux bidons (contre la paroi)

| Qté | Référence | Rôle |
|-----|-----------|------|
| 2 | **XKC-Y25-V** (sortie niveau 5 V, **pas** NPN/RS485) | Bidon chlore + bidon pH, sans contact liquide |
| 1 | Convertisseur de niveau **4 canaux 5 V ↔ 3,3 V** | Protéger l’ESP32 |

### États tout-ou-rien

| Qté | Référence | Rôle |
|-----|-----------|------|
| 1 | Contact reed / fin de course **contact sec** | Volet ouvert |
| 1 | Contact sec « marche » sur la PAC, **ou** pince ampèremétrique | État PAC |

Si ta PAC a déjà Modbus / une intégration HA (Pentair, etc.), utilise-la et ignore le contact.

## 3. Coffret / alim / câble

| Qté | Référence |
|-----|-----------|
| 1 | Coffret IP65 pour l’ESP et les interfaces pH/ORP |
| 1 | Alim rail DIN **5 V** (XKC + interfaces) et **3,3 V** si besoin |
| 1 | Câble Ethernet Cat6 local → baie HA |
| — | Borniers, presse-étoupes, fusibles 230 V côté puissance |

## 4. Déjà en place (ne pas racheter)

- Régulateurs pH et chlore + **leurs** sondes (on ne les met pas en T)
- Pompes doseuses, vanne cascade, PAC, éclairage, volet
- Home Assistant
- Arduino actuel : conservé le temps de migrer, puis déposé

## 5. Budget d’ordre de grandeur

| Poste | Fourchette |
|-------|------------|
| Barrette Waveshare PoE 8 relais | 50–90 € |
| Olimex ESP32-POE-ISO | 30–45 € |
| Interfaces pH + ORP + sondes + ADS1115 | 120–220 € |
| T°, humidité, niveaux, contacts | 40–80 € |
| Coffret, alim, câblage, contacteurs | 50–150 € |
| **Total hors PAC / volet / pompes** | **environ 300–600 €** |

## 6. Ce que je ne recommande pas

- Recoller un T BNC sur les sondes des régulateurs  
- Mesurer pH/ORP avec l’ADC interne de l’ESP32 seul  
- Relais Wi‑Fi pour les pompes doseuses dans le local humide  
- Commander PAC / éclairage 230 V directement sans contacteur si le courant dépasse le calibre du relais  
