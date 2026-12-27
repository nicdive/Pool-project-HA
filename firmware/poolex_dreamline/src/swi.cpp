#include "swi.h"

namespace swi {
namespace {

const uint16_t HIGH_1_TIME = 1000;
const uint16_t HIGH_0_TIME = 3000;
const uint16_t HIGH_START_FRAME = 5000;
const uint16_t DURATION_MARGIN = 600;
const uint16_t MAX_SILENCE = 12000;
const uint16_t EDGE_BUFFER_SIZE = 300;
const uint8_t SEND_COUNT = 1;

enum ReceiveState { START_FRAME, IN_FRAME };

struct Edge {
  unsigned long delta;
  uint8_t level;
};

uint8_t pin_ = 12;
volatile unsigned long trigger_time_ = 0;
volatile uint8_t trigger_level_ = LOW;
volatile Edge edges_[EDGE_BUFFER_SIZE];
volatile uint16_t edge_head_ = 0;
volatile uint16_t edge_tail_ = 0;

ReceiveState receive_state_ = START_FRAME;
uint8_t read_frame_[MAX_FRAME_SIZE];
uint8_t frame_count_ = 0;
bool frame_ready_ = false;
bool transmitting_ = false;

bool start_byte_ = true;
uint8_t new_byte_ = 0;
uint8_t bit_count_ = 0;

unsigned long delta_us(unsigned long start, unsigned long end) {
  return (end >= start) ? (end - start) : (0xFFFFFFFFUL - start + end);
}

#if defined(ESP8266)
void IRAM_ATTR on_edge() {
#else
void IRAM_ATTR on_edge() {
#endif
  unsigned long now = micros();
  unsigned long delta = delta_us(trigger_time_, now);
  uint8_t ended = trigger_level_;
  trigger_time_ = now;
  trigger_level_ = digitalRead(pin_);

  uint16_t next = (uint16_t)((edge_head_ + 1) % EDGE_BUFFER_SIZE);
  if (next == edge_tail_) {
    edge_tail_ = (uint16_t)((edge_tail_ + 1) % EDGE_BUFFER_SIZE);
  }
  edges_[edge_head_].delta = delta;
  edges_[edge_head_].level = ended;
  edge_head_ = next;
}

void listen() {
  pinMode(pin_, INPUT);
  trigger_level_ = digitalRead(pin_);
  trigger_time_ = micros();
  attachInterrupt(digitalPinToInterrupt(pin_), on_edge, CHANGE);
}

void drive_line(bool high, uint16_t ms) {
  digitalWrite(pin_, high ? HIGH : LOW);
  delayMicroseconds((uint32_t)ms * 1000);
}

uint8_t reverse_bits(uint8_t value) {
  value = (uint8_t)(((value >> 1) & 0x55) | ((value << 1) & 0xAA));
  value = (uint8_t)(((value >> 2) & 0x33) | ((value << 2) & 0xCC));
  value = (uint8_t)(((value >> 4) & 0x0F) | ((value << 4) & 0xF0));
  return value;
}

int read_bit(unsigned long delta) {
  if (delta > (HIGH_1_TIME - DURATION_MARGIN) && delta < (HIGH_1_TIME + DURATION_MARGIN)) {
    return 1;
  }
  if (delta > (HIGH_0_TIME - DURATION_MARGIN) && delta < (HIGH_0_TIME + DURATION_MARGIN)) {
    return 0;
  }
  return -1;
}

void reset_receive() {
  receive_state_ = START_FRAME;
  start_byte_ = true;
  new_byte_ = 0;
  bit_count_ = 0;
}

void process_edge(unsigned long delta, uint8_t level) {
  if (receive_state_ == START_FRAME) {
    if (level == HIGH && delta > (HIGH_START_FRAME - DURATION_MARGIN) &&
        delta < (HIGH_START_FRAME + DURATION_MARGIN)) {
      frame_count_ = 0;
      receive_state_ = IN_FRAME;
      start_byte_ = true;
      new_byte_ = 0;
      bit_count_ = 0;
    }
    return;
  }

  if (level != HIGH) {
    return;
  }
  if (start_byte_) {
    new_byte_ = 0;
    bit_count_ = 0;
    start_byte_ = false;
  }
  int bit = read_bit(delta);
  if (bit < 0) {
    reset_receive();
    return;
  }
  new_byte_ = (uint8_t)(new_byte_ | (bit << bit_count_));
  bit_count_++;
  if (bit_count_ == 8) {
    start_byte_ = true;
    if (frame_count_ < MAX_FRAME_SIZE) {
      read_frame_[frame_count_++] = new_byte_;
    } else {
      reset_receive();
    }
  }
}

bool line_silent() {
  noInterrupts();
  unsigned long delta = delta_us(trigger_time_, micros());
  interrupts();
  return delta > MAX_SILENCE;
}

}  // namespace

void setup(uint8_t pin) {
  pin_ = pin;
  edge_head_ = 0;
  edge_tail_ = 0;
  frame_ready_ = false;
  transmitting_ = false;
  reset_receive();
  listen();
}

void loop() {
  if (transmitting_ || frame_ready_) {
    return;
  }

  while (edge_tail_ != edge_head_) {
    unsigned long delta = edges_[edge_tail_].delta;
    uint8_t level = edges_[edge_tail_].level;
    edge_tail_ = (uint16_t)((edge_tail_ + 1) % EDGE_BUFFER_SIZE);
    process_edge(delta, level);
  }

  if (receive_state_ == IN_FRAME && line_silent() && frame_count_ == 16) {
    frame_ready_ = true;
    receive_state_ = START_FRAME;
  } else if (receive_state_ == IN_FRAME && line_silent()) {
    reset_receive();
  }
}

bool frame_available() { return frame_ready_; }
uint8_t frame_size() { return frame_count_; }
const uint8_t *frame_data() { return read_frame_; }

void consume_frame() {
  frame_ready_ = false;
  frame_count_ = 0;
}

bool transmitting() { return transmitting_; }

bool send_frame(const uint8_t *frame, uint8_t size) {
  if (transmitting_ || size == 0 || size > 16) {
    return false;
  }
  transmitting_ = true;
  detachInterrupt(digitalPinToInterrupt(pin_));
  pinMode(pin_, OUTPUT);

  uint8_t encoded[16];
  for (uint8_t i = 0; i < size; i++) {
    encoded[i] = reverse_bits(frame[i]);
  }

  for (uint8_t n = 0; n < SEND_COUNT; n++) {
    drive_line(false, 9);
    drive_line(true, 5);
    for (uint8_t i = 0; i < size; i++) {
      uint8_t value = encoded[i];
      for (uint8_t bit = 0; bit < 8; bit++) {
        bool one = (value << bit) & 0x80;
        drive_line(false, 1);
        drive_line(true, one ? 3 : 1);
      }
    }
    drive_line(false, 1);
    for (uint8_t slice = 0; slice < 4; slice++) {
      drive_line(true, 500);
      yield();
#if defined(ESP8266)
      ESP.wdtFeed();
#endif
    }
  }

  edge_head_ = 0;
  edge_tail_ = 0;
  frame_ready_ = false;
  reset_receive();
  listen();
  transmitting_ = false;
  return true;
}

}  // namespace swi
