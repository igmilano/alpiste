#include "status_led.h"

#include <Arduino.h>

namespace {

constexpr uint32_t kBlinkOnMs = 150;
constexpr uint32_t kBlinkOffMs = 350;

}  // namespace

StatusLed::StatusLed(uint8_t pin, bool activeLow) : pin_(pin), activeLow_(activeLow) {}

void StatusLed::begin() {
    pinMode(pin_, OUTPUT);
    set(false);
}

void StatusLed::set(bool on) {
    digitalWrite(pin_, on != activeLow_ ? HIGH : LOW);
}

void StatusLed::blink(uint8_t count) {
    for (uint8_t i = 0; i < count; ++i) {
        set(true);
        delay(kBlinkOnMs);
        set(false);
        delay(kBlinkOffMs);
    }
}
