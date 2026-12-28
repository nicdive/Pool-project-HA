#pragma once

// Wi-Fi. Leave both empty to open the setup portal "Dreamline-Setup".
// If the portal is used, these values are ignored after the first save.
#ifndef WIFI_SSID
#define WIFI_SSID ""
#endif
#ifndef WIFI_PASSWORD
#define WIFI_PASSWORD ""
#endif

// Optional shared secret. Empty means the local API has no key.
// Home Assistant must send the same value in the X-Api-Key header.
#ifndef API_TOKEN
#define API_TOKEN ""
#endif

#ifndef HTTP_PORT
#define HTTP_PORT 80
#endif

// Data pin toward the level shifter (3.3 V side).
// ESP32 D1 mini builds used GPIO22 on a Dreamline 95.
// ESP8266 Wemos D1 mini: GPIO12 is D6.
#ifndef SWI_PIN
#if defined(ESP32)
#define SWI_PIN 22
#else
#define SWI_PIN 12
#endif
#endif
