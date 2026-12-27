# Installation

## 1. Home Assistant — intégrations custom

Copier **les deux** dossiers :

```
custom_components/pool_http_actuators
custom_components/pool_modbus_relays
```

vers `/config/custom_components/`, puis redémarrer.

HACS (dépôt custom `nicdive/Pool-project-HA`, catégorie Integration) installe le dépôt. Si une seule intégration apparaît, copier quand même le second dossier à la main.

### Phase actuelle (Arduino HTTP)

Intégration **Pool HTTP Actuators** → IP de l’Arduino → ajouter Cascade (`ouvre` / `ferme`), etc.

### Phase cible (barrette Ethernet)

1. Donner une IP fixe à la Waveshare (souvent `192.168.1.200` en sortie d’usine).  
2. Mode relais **Normal** (pas Toggle / Linkage).  
3. Intégration **Pool Modbus Relays** : IP, port `502`, unit `1`, 8 relais, 8 entrées.  
4. Vérifier les noms : Cascade, Éclairage piscine, Pompe chlore, Pompe pH, Alim PAC.

## 2. ESPHome

1. Installer l’add-on ESPHome.  
2. Copier `esphome/pool-sensors.yaml` et `secrets.yaml` (depuis `secrets.yaml.example`).  
3. Premier flash USB, ensuite OTA.  
4. Au premier boot, noter les adresses DS18B20 dans les logs et les figer dans le YAML.  
5. HA découvre **Pool sensors**.

## 3. Package et dashboard

```yaml
# configuration.yaml
homeassistant:
  packages: !include_dir_named packages
```

Copier `homeassistant/packages/pool.yaml` → `/config/packages/pool.yaml`.

Adapter `sensor.pompe_filtration_rpm` à l’entité réelle de ta pompe (Pentair, etc.).  
En attendant, **Forcer filtration OK** permet de tester le dosage à la main — à laisser **off** en usage normal.

Créer un dashboard et coller `homeassistant/dashboards/pool.yaml`.

## 4. Mise en service dosage

1. Calibration pH / ORP faite, mesures stables 24 h.  
2. Dosage auto **off**.  
3. Tester chaque relais à la main.  
4. Vérifier bidons, volet, PAC, filtration.  
5. Alors seulement, activer **Dosage auto piscine**.

Les automatismes coupent les pompes si la filtration s’arrête, si un bidon est vide, ou si le dosage auto est coupé.
