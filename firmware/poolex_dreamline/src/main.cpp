#include <Arduino.h>
#include <ArduinoJson.h>
#include <EEPROM.h>
#include <WiFiManager.h>

#include "config.h"
#include "protocol.h"
#include "swi.h"

#if defined(ESP8266)
#include <ESP8266WebServer.h>
#include <ESP8266WiFi.h>
using WebServerType = ESP8266WebServer;
#else
#include <WebServer.h>
#include <WiFi.h>
using WebServerType = WebServer;
#endif

static const char *FIRMWARE_VERSION = "0.2.0";
static const uint32_t LINK_TIMEOUT_MS = 30000;

WebServerType server(HTTP_PORT);
WiFiManager wifi_manager;

PumpState pump = {};
uint32_t last_frame_ms = 0;
bool commands_enabled = false;

bool link_up() {
  return last_frame_ms != 0 && (millis() - last_frame_ms) < LINK_TIMEOUT_MS;
}

bool authorized() {
  if (API_TOKEN[0] == '\0') {
    return true;
  }
  return server.header("X-Api-Key") == API_TOKEN;
}

void send_json(int code, const JsonDocument &doc) {
  String body;
  serializeJson(doc, body);
  server.send(code, "application/json", body);
}

void send_error(int code, const char *message) {
  JsonDocument doc;
  doc["error"] = message;
  send_json(code, doc);
}

void fill_status(JsonDocument &doc) {
  doc["firmware"] = FIRMWARE_VERSION;
  doc["model"] = "dreamline";
  doc["linked"] = link_up();
  doc["settings_ready"] = pump.have_control;
  doc["status_ready"] = pump.have_status;
  doc["commands_enabled"] = commands_enabled;
  doc["last_frame_age_ms"] = last_frame_ms == 0 ? -1 : (int)(millis() - last_frame_ms);

  if (pump.have_control) {
    const ControlState &c = pump.control;
    doc["on"] = control_is_on(c);
    doc["target_temp"] = c.target_temp;
    doc["op_mode"] = op_mode_name(control_op_mode(c));
    doc["action"] = action_name(control_action(c));
    doc["auto_restart"] = control_auto_restart(c);
    doc["special_ctrl"] = control_special(c);
    doc["defrost_auto_enable_time"] = c.defrost_auto_enable_time;
    doc["defrost_enable_temp"] = c.defrost_enable_temp;
    doc["defrost_disable_temp"] = c.defrost_disable_temp;
    doc["defrost_max_duration"] = c.defrost_max_duration;
    doc["restart_offset"] = c.restart_offset;
    doc["compressor_stop_margin"] = c.compressor_stop_margin;
    doc["thermal_protection"] = c.thermal_protection;
    doc["maximum_temp"] = c.maximum_temp;
    doc["stop_when_reached_delay"] = c.stop_when_reached_delay;
  }
  if (pump.have_status) {
    const StatusState &s = pump.status;
    doc["water_in"] = s.water_in;
    doc["water_out"] = s.water_out;
    doc["coil"] = s.coil;
    doc["circuit"] = s.circuit;
    doc["outdoor"] = s.outdoor;
    doc["error_code"] = s.error_code;
    doc["running"] = s.fan_timer > 0;
    doc["fan_timer"] = s.fan_timer;
    doc["pump_timer"] = s.pump_timer;
  }
}

void handle_root() {
  server.send(200, "text/plain",
              "Poolex Dreamline bridge\nGET /api/status\nPOST /api/command\n");
}

void handle_status() {
  if (!authorized()) {
    send_error(401, "unauthorized");
    return;
  }
  JsonDocument doc;
  fill_status(doc);
  send_json(200, doc);
}

bool read_u8(JsonVariantConst value, uint8_t min_v, uint8_t max_v, uint8_t *out) {
  if (value.isNull()) {
    return false;
  }
  int raw = value.as<int>();
  if (raw < min_v || raw > max_v) {
    return false;
  }
  *out = (uint8_t)raw;
  return true;
}

void handle_command() {
  if (!authorized()) {
    send_error(401, "unauthorized");
    return;
  }
  JsonDocument body;
  if (deserializeJson(body, server.arg("plain"))) {
    send_error(400, "invalid_json");
    return;
  }

  if (!body["commands_enabled"].isNull()) {
    commands_enabled = body["commands_enabled"].as<bool>();
    EEPROM.write(0, commands_enabled ? 1 : 0);
    EEPROM.commit();
  }

  bool wants_write = false;
  const char *keys[] = {"on",
                        "target_temp",
                        "op_mode",
                        "action",
                        "auto_restart",
                        "special_ctrl",
                        "defrost_auto_enable_time",
                        "defrost_enable_temp",
                        "defrost_disable_temp",
                        "defrost_max_duration",
                        "restart_offset",
                        "compressor_stop_margin",
                        "thermal_protection",
                        "maximum_temp",
                        "stop_when_reached_delay",
                        "hvac_mode"};
  for (const char *key : keys) {
    if (!body[key].isNull()) {
      wants_write = true;
      break;
    }
  }

  if (!wants_write) {
    JsonDocument doc;
    fill_status(doc);
    send_json(200, doc);
    return;
  }

  if (!commands_enabled) {
    send_error(403, "commands_disabled");
    return;
  }
  if (!pump.have_control) {
    send_error(409, "settings_not_ready");
    return;
  }

  ControlState next = pump.control;

  if (!body["hvac_mode"].isNull()) {
    const char *mode = body["hvac_mode"];
    if (strcmp(mode, "off") == 0) {
      control_set_on(next, false);
    } else if (strcmp(mode, "heat") == 0) {
      control_set_on(next, true);
      control_set_op_mode(next, MODE_HEAT_ONLY);
      control_set_action(next, ACTION_HEAT);
    } else if (strcmp(mode, "cool") == 0) {
      control_set_on(next, true);
      control_set_op_mode(next, MODE_COLD_ONLY);
      control_set_action(next, ACTION_COOL);
    } else if (strcmp(mode, "heat_cool") == 0) {
      control_set_on(next, true);
      control_set_op_mode(next, MODE_BOTH);
    } else {
      send_error(400, "invalid_hvac_mode");
      return;
    }
  }

  if (!body["on"].isNull()) {
    control_set_on(next, body["on"].as<bool>());
  }
  if (!body["target_temp"].isNull()) {
    uint8_t value = 0;
    if (!read_u8(body["target_temp"], 15, 40, &value)) {
      send_error(400, "invalid_target_temp");
      return;
    }
    next.target_temp = value;
  }
  if (!body["op_mode"].isNull()) {
    OpMode mode;
    if (!parse_op_mode(body["op_mode"], &mode)) {
      send_error(400, "invalid_op_mode");
      return;
    }
    control_set_op_mode(next, mode);
  }
  if (!body["action"].isNull()) {
    Action action;
    if (!parse_action(body["action"], &action)) {
      send_error(400, "invalid_action");
      return;
    }
    control_set_action(next, action);
  }
  if (!body["auto_restart"].isNull()) {
    control_set_auto_restart(next, body["auto_restart"].as<bool>());
  }
  if (!body["special_ctrl"].isNull()) {
    control_set_special(next, body["special_ctrl"].as<bool>());
  }

  struct Field {
    const char *key;
    uint8_t min_v;
    uint8_t max_v;
    uint8_t ControlState::*member;
  };
  const Field fields[] = {
      {"defrost_auto_enable_time", 30, 90, &ControlState::defrost_auto_enable_time},
      {"defrost_enable_temp", 1, 30, &ControlState::defrost_enable_temp},
      {"defrost_disable_temp", 2, 30, &ControlState::defrost_disable_temp},
      {"defrost_max_duration", 0, 15, &ControlState::defrost_max_duration},
      {"restart_offset", 2, 10, &ControlState::restart_offset},
      {"compressor_stop_margin", 0, 3, &ControlState::compressor_stop_margin},
      {"thermal_protection", 90, 120, &ControlState::thermal_protection},
      {"maximum_temp", 40, 65, &ControlState::maximum_temp},
      {"stop_when_reached_delay", 3, 20, &ControlState::stop_when_reached_delay},
  };
  for (const Field &field : fields) {
    if (body[field.key].isNull()) {
      continue;
    }
    uint8_t value = 0;
    if (!read_u8(body[field.key], field.min_v, field.max_v, &value)) {
      send_error(400, "invalid_setting");
      return;
    }
    next.*(field.member) = value;
  }

  uint8_t frame[HP_FRAME_LEN];
  protocol_encode_control(next, frame);
  if (!swi::send_frame(frame, HP_FRAME_LEN)) {
    send_error(503, "bus_busy");
    return;
  }

  // Keep the requested settings visible until the pump echoes them.
  pump.control = next;

  JsonDocument doc;
  fill_status(doc);
  doc["accepted"] = true;
  send_json(200, doc);
}

void handle_bus() {
  if (!swi::frame_available()) {
    return;
  }
  uint8_t size = swi::frame_size();
  uint8_t frame[16];
  if (size == HP_FRAME_LEN) {
    memcpy(frame, swi::frame_data(), HP_FRAME_LEN);
  }
  swi::consume_frame();
  if (size != HP_FRAME_LEN || !protocol_normalize(frame, size)) {
    return;
  }

  if (frame[0] == 0xD2 || frame[0] == 0xCC) {
    ControlState control;
    if (protocol_decode_control(frame, &control)) {
      pump.control = control;
      pump.have_control = true;
      last_frame_ms = millis();
    }
  } else if (frame[0] == 0xDD) {
    StatusState status;
    if (protocol_decode_status(frame, &status)) {
      pump.status = status;
      pump.have_status = true;
      last_frame_ms = millis();
    }
  }
}

void setup() {
  Serial.begin(115200);
  EEPROM.begin(8);
  commands_enabled = EEPROM.read(0) == 1;

  wifi_manager.setConfigPortalTimeout(180);
  if (WIFI_SSID[0] != '\0') {
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    uint32_t start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) {
      delay(200);
    }
  }
  if (WiFi.status() != WL_CONNECTED) {
    wifi_manager.autoConnect("Dreamline-Setup");
  }

#if defined(ESP8266)
  server.collectHeaders("X-Api-Key");
#else
  const char *headers[] = {"X-Api-Key"};
  server.collectHeaders(headers, 1);
#endif
  server.on("/", HTTP_GET, handle_root);
  server.on("/api/status", HTTP_GET, handle_status);
  server.on("/api/command", HTTP_POST, handle_command);
  server.begin();

  swi::setup(SWI_PIN);
}

void loop() {
  swi::loop();
  handle_bus();
  server.handleClient();
}
