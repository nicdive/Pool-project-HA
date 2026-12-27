# Liste matériel — kit recommandé

Objectif : **fiable, coût contenu, assez rapide pour une piscine**.  
Un seul kit. Les options « encore moins cher » (sonde labo, ESP Wi‑Fi, ADC interne) dérivent ou lâchent dans un local humide.

HA n’a pas besoin de tes sondes actuelles : **garde-les sur les régulateurs**. Achète un second jeu pour HA, monté sur le même by-pass.

## Kit à commander

| Qté | Référence | Prix indicatif | Pourquoi ce choix |
|-----|-----------|----------------|-------------------|
| 1 | **Waveshare Modbus POE ETH Relay (B)** 8 relais + 8 entrées | 55–70 € | Ethernet, Modbus TCP, état réel, PoE, rail DIN. ~60 € pour remplacer l’Arduino Uno. |
| 1 | Injecteur / switch **PoE 802.3af** (si tu n’en as pas) | 15–30 € | Une seule prise RJ45 pour la barrette |
| 1 | **Olimex ESP32-POE-ISO** | 25–35 € | Ethernet + PoE + isolation. Environ 15 € de plus qu’un WT32, sans alim ni programmateur USB à part. |
| 1 | **DFRobot SEN0169-V2** | 70–90 € | pH **industriel 7/24**. La sonde labo SEN0161 n’est pas faite pour rester dans l’eau. |
| 1 | **DFRobot SEN0165** (ou SEN0464) | 50–90 € | ORP analogique, suffisant en piscine privée |
| 1 | **ADS1115** (DFRobot DFR0553 ou module 16 bits) | 8–15 € | Mesure stable. L’ADC interne ESP32 est trop bruité pour le pH. |
| 1 | Porte-sondes by-pass 50 mm, 2–3 logements | 20–40 € | pH + ORP (+ T°) |
| 1 | Tampons **pH 4,01 + 7,01** et étalon ORP **225 mV** | 15–25 € | Calibration |
| 2 | **DS18B20** inox | 8–15 € | T° eau + T° extérieure |
| 1 | Résistance **4,7 kΩ** | < 1 € | Pull-up 1-Wire |
| 1 | **SHT45** breakout | 10–15 € | Humidité / T° local |
| 2 | **XKC-Y25-V** | 8–15 € | Niveau bidons, collé contre la paroi |
| 1 | Level-shifter 4 canaux 5 V / 3,3 V | 3–6 € | Protège l’ESP32 |
| 1 | Contact reed / fin de course | 5–10 € | Volet |
| 1 | Contact sec PAC **ou** pince ampèremétrique | 0–25 € | PAC en marche. Si ta PAC est déjà dans HA (Pentair…), 0 € |
| 5 | Contacteurs 230 V | 40–80 € | PAC, lumière, pompes : le relais 10 A commande la bobine |
| 1 | Coffret IP65 + alim 5 V rail DIN + Cat6 | 40–70 € | Local technique |

**Total kit : environ 350–500 €** hors équipements déjà en place.

## Ce qu’on ne prend pas

| Écarté | Raison |
|--------|--------|
| Atlas Scientific / kit Wi‑Fi piscine | Très bon, trop cher pour le gain en piscine privée (kit ~575 $) |
| Sonde pH labo SEN0161 | Pas prévue pour immersion continue |
| WT32-ETH01 comme choix principal | Moins cher à l’achat, moins pratique (pas de PoE, pas d’USB, peu de GPIO) |
| ESP32 Wi‑Fi seul | Moins stable dans le local |
| Relais Wi‑Fi | Même limite |
| T BNC sur les sondes des régulateurs | Fausse les deux mesures |

## Déjà en place — ne pas racheter

Régulateurs pH/chlore et leurs sondes, pompes doseuses, cascade, PAC, éclairage, volet, Home Assistant.

## Performance utile

Une piscine n’a pas besoin de millisecondes. Avec ce kit :

- relais : lecture d’état toutes les **5 s**, commande immédiate
- pH / ORP : moyenne glissante, publication ~**10 s**
- températures : **30–60 s**

C’est assez pour doser, alerter, et suivre les courbes dans HA.
