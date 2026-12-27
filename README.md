# Pool Project HA

Pilotage et supervision de la piscine dans Home Assistant.

## Contenu

| Dossier | Rôle |
|---------|------|
| `custom_components/pool_http_actuators` | Arduino / serveur web HTTP GET (phase actuelle) |
| `custom_components/pool_modbus_relays` | Barrette relais Ethernet Modbus TCP (cible) |
| `esphome/` | Nœud capteurs (pH, ORP, T°, humidité, volet, PAC, bidons) |
| `homeassistant/` | Package d’automatismes + dashboard |
| `docs/BOM.md` | Kit matériel recommandé (fiable, coût contenu) |
| `docs/WIRING.md` | Câblage |
| `docs/INSTALL.md` | Mise en service |

## Démarrage rapide

1. Lire `docs/BOM.md` et `docs/INSTALL.md`.
2. Installer les intégrations custom, redémarrer HA.
3. Tant que l’Arduino est en place : **Pool HTTP Actuators**.
4. Dès que la Waveshare est câblée : **Pool Modbus Relays**.
5. Flasher l’ESPHome capteurs, copier le package HA.

## Principes

- Sondes pH / redox **dédiées** à HA (pas de T sur les régulateurs).
- Ethernet pour le local technique.
- Dosage uniquement si filtration ON, bidon non vide, quotas journaliers.
- Relais 230 V via contacteurs.

Repo HACS : `nicdive/Pool-project-HA`
