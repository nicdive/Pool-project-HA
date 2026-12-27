#pragma once

#include <Arduino.h>

namespace swi {

static const uint8_t MAX_FRAME_SIZE = 20;

void setup(uint8_t pin);
void loop();
bool frame_available();
uint8_t frame_size();
const uint8_t *frame_data();
void consume_frame();
bool send_frame(const uint8_t *frame, uint8_t size);
bool transmitting();

}  // namespace swi
