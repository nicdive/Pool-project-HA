# Pool Project HA

Récupération de données et actionneurs piscine vers Home Assistant.

## Poolex Dreamline 150

Intégration **`poolex_dreamline`** pour une Dreamline à télécommande filaire 3 fils (bus mono-fil). Home Assistant ne parle pas ce bus tout seul : un ESP32 ou un ESP8266, flashé avec `firmware/poolex_dreamline`, lit les trames et expose une API locale. L’intégration interroge ce pont.

Le protocole vient des projets [CDX-24/PoolexDreamlineController](https://github.com/CDX-24/PoolexDreamlineController) (Dreamline 125) et [ramirez22-fr/PoolexDreamlineController](https://github.com/ramirez22-fr/PoolexDreamlineController) (Dreamline 95). La Dreamline 150 n’a pas encore été mesurée ici. Le premier essai doit rester en lecture seule.

### Ce que le module sait faire

Lecture, dès que le pont reçoit des trames valides :

- marche / arrêt, consigne, mode chauffage seul / froid seul / automatique, action chauffer / refroidir
- températures eau entrée, eau sortie, serpentin, extérieur
- sonde circuit : le projet d’origine l’appelait « air sortie » ; un essai sur Dreamline 95 a vu environ 70 °C en froid, donc le nom d’origine n’est pas confirmé
- pompe en fonctionnement quand le compteur ventilateur est non nul
- code erreur brut, et libellé `PD` pour le code 4 seulement ; les autres codes restent « autre »
- compteurs ventilateur et pompe, sans unité confirmée
- redémarrage auto, contrôle spécial, paramètres de dégivrage, écart de redémarrage, marge d’arrêt compresseur, protection thermique, température maximale, délai d’arrêt
- liaison bus : perdue si aucune trame valide depuis 30 s

Commandes, seulement après activation dans les options de l’intégration :

- climat : arrêt, chauffage, froid, automatique, consigne de 15 à 40 °C
- les mêmes réglages un par un
- une commande reprend l’état réel déjà lu ; elle n’envoie pas des valeurs figées au démarrage du pont
- les octets non décodés de la trame de réglage sont renvoyés tels quels

Hors de portée du protocole connu :

- programmation horaire : l’octet correspondant est renvoyé inchangé, sans commande dédiée
- unité des compteurs ventilateur et pompe
- signification des codes erreur autres que 0 et 4
- le mode automatique existe dans la trame ; un essai publié sur Dreamline 95 n’a pas vu la pompe basculer toute seule

Au premier ajout, les commandes sont coupées. Le pont démarre aussi commandes coupées. Activer **Autoriser les commandes** dans les options seulement si les températures lues sont cohérentes.

### Câblage

D’après le tutoriel Dreamline 95, le câble 3 fils porte **+12 V**, **NET** et **GND**. NET est un bus 5 V, au repos vers 5 V. Identifier les trois fils sur ta machine avant de brancher.

- ESP alimenté en 5 V par un convertisseur buck 12 V → 5 V, pas par un régulateur linéaire
- NET vers un level shifter bidirectionnel 5 V ↔ 3,3 V ; le côté haut du shifter prend le 5 V, jamais le 12 V
- GPIO data : 22 sur l’ESP32 de ce firmware, 12 (D6) sur un Wemos D1 mini ESP8266
- masse commune

Un mauvais niveau sur NET peut endommager l’ESP et la carte de la pompe. Couper la pompe avant le câblage.

### Flash du pont

```bash
cd firmware/poolex_dreamline
pio run -e esp32dev -t upload
```

Pour un Wemos D1 mini : `pio run -e d1_mini -t upload`.

Si `WIFI_SSID` dans `include/config.h` est vide, le pont ouvre le réseau `Dreamline-Setup`. Une fois connecté, `GET http://IP/api/status` doit répondre. `API_TOKEN` peut rester vide sur le réseau local.

### Installation Home Assistant

HACS ne gère qu’une intégration par dépôt. Ce dépôt publie déjà **Pool HTTP Actuators**. Pour Dreamline :

1. Copier `custom_components/poolex_dreamline` dans `/config/custom_components/`
2. Redémarrer Home Assistant
3. **Paramètres → Appareils et services → Ajouter une intégration → Poolex Dreamline**
4. Saisir l’IP du pont

La copie manuelle est le mode d’installation de cette intégration tant qu’elle partage le dépôt avec Pool HTTP Actuators.

## Phase 1 — Actionneurs HTTP (Arduino)

Intégration custom **`pool_http_actuators`** : pilote le petit serveur web Arduino via **HTTP GET** (même principe qu’eedomus).  
La barrette relais Ethernet remplacera ça ensuite ; cette intégration reste utilisable en parallèle si besoin.

### Compatible avec ton sketch

| Action | Requête envoyée |
|--------|-----------------|
| On (`ouvre`) | `GET http://<IP>/ouvre` → `RELAY2 = LOW` |
| Off (`ferme`) | `GET http://<IP>/ferme` → `RELAY2 = HIGH` |

Pas de `/status` côté Arduino → l’état du switch HA est **optimiste**.

### Installation (HACS — recommandé)

Repo GitHub : **`nicdive/Pool-project-HA`**

1. HACS → **Integrations** → ⋮ → **Custom repositories**
2. Repository : `nicdive/Pool-project-HA` — Category : **Integration**
3. Installer **Pool HTTP Actuators**, puis redémarrer Home Assistant
4. **Paramètres → Appareils et services → Ajouter une intégration**  
   → **Pool HTTP Actuators**
5. Saisir l’IP du module (ex. `192.168.24.142` ou celle vue dans eedomus)
6. Ouvrir l’intégration → **Configurer** → **Ajouter un actionneur** :
   - **Nom** : `Cascade Piscine`
   - **Chaîne ON** : `ouvre`
   - **Chaîne OFF** : `ferme`

Installation manuelle possible : copier `custom_components/pool_http_actuators` dans `/config/custom_components/`.

### Versioning

- `manifest.json` → `"version": "0.1.2"`
- Release GitHub tag → même numéro (obligatoire pour que HACS affiche une vraie version, pas un hash de commit)

Affichage : nom d’entité = nom saisi (`Cascade`, …), sans préfixe IP.  
Nouveaux `entity_id` suggérés : `switch.cascade`, etc.  
Les IDs déjà créés (ex. `switch.pool_http_192_168_23_241_cascade`) se renomment dans Paramètres de l’entité.

https://github.com/nicdive/Pool-project-HA/releases

Pour d’autres relais sur le même Arduino (si tu ajoutes des routes), répéter l’ajout avec d’autres chaînes.  
Pour un autre IP, ajouter une 2ᵉ instance de l’intégration.

### Structure

```
custom_components/pool_http_actuators/
  __init__.py
  config_flow.py
  const.py
  http_client.py
  switch.py
  manifest.json
  strings.json
  translations/
```
