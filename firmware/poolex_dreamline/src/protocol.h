#pragma once

#include <stddef.h>
#include <stdint.h>

static const uint8_t HP_FRAME_LEN = 16;

enum Action : uint8_t { ACTION_COOL = 0, ACTION_HEAT = 1 };
enum OpMode : uint8_t { MODE_COLD_ONLY = 0, MODE_HEAT_ONLY = 1, MODE_BOTH = 2 };

struct ControlState {
  uint8_t raw1;
  uint8_t target_temp;
  uint8_t defrost_auto_enable_time;
  uint8_t defrost_enable_temp;
  uint8_t defrost_disable_temp;
  uint8_t defrost_max_duration;
  uint8_t flags;
  uint8_t raw8;
  uint8_t restart_offset;
  uint8_t compressor_stop_margin;
  uint8_t thermal_protection;
  uint8_t maximum_temp;
  uint8_t stop_when_reached_delay;
  uint8_t raw14;
};

struct StatusState {
  uint8_t water_in;
  uint8_t water_out;
  uint8_t coil;
  uint8_t circuit;
  uint8_t outdoor;
  uint8_t error_code;
  uint8_t fan_timer;
  uint8_t pump_timer;
  uint8_t maximum_temp;
  uint8_t stop_when_reached_delay;
};

struct PumpState {
  bool have_control;
  bool have_status;
  ControlState control;
  StatusState status;
};

uint8_t protocol_checksum(const uint8_t *frame, uint8_t size);

// Accepts a motherboard frame as-is, or a remote frame after bitwise complement.
// On success, `frame` holds the decoded bytes.
bool protocol_normalize(uint8_t *frame, uint8_t size);

bool protocol_decode_control(const uint8_t *frame, ControlState *out);
bool protocol_decode_status(const uint8_t *frame, StatusState *out);

void protocol_encode_control(const ControlState &state, uint8_t *frame);

bool control_is_on(const ControlState &state);
Action control_action(const ControlState &state);
OpMode control_op_mode(const ControlState &state);
bool control_auto_restart(const ControlState &state);
bool control_special(const ControlState &state);

void control_set_on(ControlState &state, bool on);
void control_set_action(ControlState &state, Action action);
void control_set_op_mode(ControlState &state, OpMode mode);
void control_set_auto_restart(ControlState &state, bool enabled);
void control_set_special(ControlState &state, bool enabled);

const char *op_mode_name(OpMode mode);
const char *action_name(Action action);
bool parse_op_mode(const char *name, OpMode *out);
bool parse_action(const char *name, Action *out);
