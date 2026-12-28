// Host test for the Dreamline frame codec. Build:
// g++ -std=c++17 -I firmware/poolex_dreamline/src tests/test_dreamline_protocol.cpp firmware/poolex_dreamline/src/protocol.cpp -o /tmp/test_dreamline_protocol

#include "protocol.h"

#include <stdio.h>
#include <string.h>

static int failures = 0;

static void expect(bool cond, const char *message) {
  if (!cond) {
    fprintf(stderr, "FAIL: %s\n", message);
    failures++;
  }
}

static void fill_checksum(uint8_t *frame) {
  frame[15] = protocol_checksum(frame, HP_FRAME_LEN);
}

int main() {
  uint8_t control[HP_FRAME_LEN] = {0};
  control[0] = 0xD2;
  control[1] = 0x0C;
  control[2] = 28;
  control[3] = 40;
  control[4] = 7;
  control[5] = 13;
  control[6] = 160;
  control[7] = 0x40 | 0x20 | 0x08 | (1 << 1);  // on, heat, auto restart, heat only
  control[8] = 0x1D;
  control[9] = 2;
  control[10] = 0;
  control[11] = 118;
  control[12] = 40;
  control[13] = 15;
  control[14] = 0;
  fill_checksum(control);

  expect(protocol_normalize(control, HP_FRAME_LEN), "plain control frame");
  ControlState decoded;
  expect(protocol_decode_control(control, &decoded), "decode control");
  expect(decoded.target_temp == 28, "target");
  expect(decoded.defrost_max_duration == 8, "defrost duration");
  expect(control_is_on(decoded), "on");
  expect(control_action(decoded) == ACTION_HEAT, "heat action");
  expect(control_op_mode(decoded) == MODE_HEAT_ONLY, "heat only");
  expect(control_auto_restart(decoded), "auto restart");
  expect(!control_special(decoded), "special off");

  control_set_on(decoded, false);
  control_set_op_mode(decoded, MODE_COLD_ONLY);
  control_set_action(decoded, ACTION_COOL);
  control_set_special(decoded, true);
  uint8_t encoded[HP_FRAME_LEN];
  protocol_encode_control(decoded, encoded);
  expect(encoded[0] == 0xCC, "command header");
  expect(encoded[1] == 0x0C, "preserved byte 1");
  expect(encoded[8] == 0x1D, "preserved byte 8");
  expect(protocol_checksum(encoded, HP_FRAME_LEN) == encoded[15], "command checksum");
  expect((encoded[7] & 0x40) == 0, "encoded off");
  expect((encoded[7] & 0x20) == 0, "encoded cool");
  expect(((encoded[7] & 0x06) >> 1) == MODE_COLD_ONLY, "encoded cold only");
  expect((encoded[7] & 0x80) != 0, "encoded special");

  uint8_t remote[HP_FRAME_LEN];
  memcpy(remote, encoded, HP_FRAME_LEN);
  for (uint8_t i = 0; i < HP_FRAME_LEN; i++) {
    remote[i] = (uint8_t)(~remote[i]);
  }
  expect(protocol_normalize(remote, HP_FRAME_LEN), "complemented remote frame");
  expect(remote[0] == 0xCC, "remote header restored");
  expect(remote[2] == 28, "remote target restored");

  uint8_t status[HP_FRAME_LEN] = {0};
  status[0] = 0xDD;
  status[1] = 26;
  status[2] = 27;
  status[3] = 11;
  status[4] = 42;
  status[5] = 18;
  status[7] = 4;
  status[10] = 3;
  status[11] = 5;
  fill_checksum(status);
  expect(protocol_normalize(status, HP_FRAME_LEN), "status frame");
  StatusState measured;
  expect(protocol_decode_status(status, &measured), "decode status");
  expect(measured.water_in == 26, "water in");
  expect(measured.circuit == 42, "circuit");
  expect(measured.error_code == 4, "error");
  expect(measured.fan_timer == 3, "fan");

  uint8_t bad[HP_FRAME_LEN];
  memcpy(bad, status, HP_FRAME_LEN);
  bad[15] ^= 0xFF;
  expect(!protocol_normalize(bad, HP_FRAME_LEN), "reject bad checksum");

  if (failures) {
    fprintf(stderr, "%d checks failed\n", failures);
    return 1;
  }
  printf("protocol checks passed\n");
  return 0;
}
