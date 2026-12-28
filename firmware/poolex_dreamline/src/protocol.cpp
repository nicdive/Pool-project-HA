#include "protocol.h"

#include <string.h>

uint8_t protocol_checksum(const uint8_t *frame, uint8_t size) {
  unsigned int total = 0;
  for (uint8_t i = 1; i < size - 1; i++) {
    total += frame[i];
  }
  return (uint8_t)(total % 256);
}

bool protocol_normalize(uint8_t *frame, uint8_t size) {
  if (size != HP_FRAME_LEN) {
    return false;
  }
  if (protocol_checksum(frame, size) == frame[size - 1]) {
    return frame[0] == 0xD2 || frame[0] == 0xDD || frame[0] == 0xCC;
  }

  uint8_t inverted[HP_FRAME_LEN];
  for (uint8_t i = 0; i < size; i++) {
    inverted[i] = (uint8_t)(~frame[i]);
  }
  if (protocol_checksum(inverted, size) != inverted[size - 1]) {
    return false;
  }
  if (inverted[0] != 0xD2 && inverted[0] != 0xDD && inverted[0] != 0xCC) {
    return false;
  }
  memcpy(frame, inverted, size);
  return true;
}

bool protocol_decode_control(const uint8_t *frame, ControlState *out) {
  if (frame[0] != 0xD2 && frame[0] != 0xCC) {
    return false;
  }
  out->raw1 = frame[1];
  out->target_temp = frame[2];
  out->defrost_auto_enable_time = frame[3];
  out->defrost_enable_temp = frame[4];
  out->defrost_disable_temp = frame[5];
  out->defrost_max_duration = (uint8_t)(frame[6] / 20);
  out->flags = frame[7];
  out->raw8 = frame[8];
  out->restart_offset = frame[9];
  out->compressor_stop_margin = frame[10];
  out->thermal_protection = frame[11];
  out->maximum_temp = frame[12];
  out->stop_when_reached_delay = frame[13];
  out->raw14 = frame[14];
  return true;
}

bool protocol_decode_status(const uint8_t *frame, StatusState *out) {
  if (frame[0] != 0xDD) {
    return false;
  }
  out->water_in = frame[1];
  out->water_out = frame[2];
  out->coil = frame[3];
  out->circuit = frame[4];
  out->outdoor = frame[5];
  out->error_code = frame[7];
  out->fan_timer = frame[10];
  out->pump_timer = frame[11];
  out->maximum_temp = frame[12];
  out->stop_when_reached_delay = frame[13];
  return true;
}

void protocol_encode_control(const ControlState &state, uint8_t *frame) {
  frame[0] = 0xCC;
  frame[1] = state.raw1;
  frame[2] = state.target_temp;
  frame[3] = state.defrost_auto_enable_time;
  frame[4] = state.defrost_enable_temp;
  frame[5] = state.defrost_disable_temp;
  frame[6] = (uint8_t)(state.defrost_max_duration * 20);
  frame[7] = state.flags;
  frame[8] = state.raw8;
  frame[9] = state.restart_offset;
  frame[10] = state.compressor_stop_margin;
  frame[11] = state.thermal_protection;
  frame[12] = state.maximum_temp;
  frame[13] = state.stop_when_reached_delay;
  frame[14] = state.raw14;
  frame[15] = protocol_checksum(frame, HP_FRAME_LEN);
}

bool control_is_on(const ControlState &state) { return (state.flags & 0x40) != 0; }

Action control_action(const ControlState &state) {
  return (state.flags & 0x20) ? ACTION_HEAT : ACTION_COOL;
}

OpMode control_op_mode(const ControlState &state) {
  return (OpMode)((state.flags & 0x06) >> 1);
}

bool control_auto_restart(const ControlState &state) { return (state.flags & 0x08) != 0; }

bool control_special(const ControlState &state) { return (state.flags & 0x80) != 0; }

static void set_flag(ControlState &state, uint8_t mask, bool enabled) {
  if (enabled) {
    state.flags = (uint8_t)(state.flags | mask);
  } else {
    state.flags = (uint8_t)(state.flags & (uint8_t)~mask);
  }
}

void control_set_on(ControlState &state, bool on) { set_flag(state, 0x40, on); }

void control_set_action(ControlState &state, Action action) {
  set_flag(state, 0x20, action == ACTION_HEAT);
}

void control_set_op_mode(ControlState &state, OpMode mode) {
  state.flags = (uint8_t)((state.flags & (uint8_t)~0x06) | (((uint8_t)mode & 0x03) << 1));
}

void control_set_auto_restart(ControlState &state, bool enabled) { set_flag(state, 0x08, enabled); }

void control_set_special(ControlState &state, bool enabled) { set_flag(state, 0x80, enabled); }

const char *op_mode_name(OpMode mode) {
  switch (mode) {
    case MODE_COLD_ONLY:
      return "cold_only";
    case MODE_HEAT_ONLY:
      return "heat_only";
    case MODE_BOTH:
      return "both";
    default:
      return "unknown";
  }
}

const char *action_name(Action action) {
  return action == ACTION_HEAT ? "heat" : "cool";
}

bool parse_op_mode(const char *name, OpMode *out) {
  if (strcmp(name, "cold_only") == 0) {
    *out = MODE_COLD_ONLY;
    return true;
  }
  if (strcmp(name, "heat_only") == 0) {
    *out = MODE_HEAT_ONLY;
    return true;
  }
  if (strcmp(name, "both") == 0) {
    *out = MODE_BOTH;
    return true;
  }
  return false;
}

bool parse_action(const char *name, Action *out) {
  if (strcmp(name, "heat") == 0) {
    *out = ACTION_HEAT;
    return true;
  }
  if (strcmp(name, "cool") == 0) {
    *out = ACTION_COOL;
    return true;
  }
  return false;
}
