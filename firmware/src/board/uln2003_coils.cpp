#include "uln2003_coils.h"

#include <Arduino.h>

Uln2003Coils::Uln2003Coils(const std::array<uint8_t, 4>& inputPins) : pins_(inputPins) {}

void Uln2003Coils::begin() {
    for (uint8_t pin : pins_) {
        pinMode(pin, OUTPUT);
    }
    release();
}

void Uln2003Coils::energize(uint8_t coilMask) {
    for (size_t i = 0; i < pins_.size(); ++i) {
        digitalWrite(pins_[i], (coilMask >> i) & 1 ? HIGH : LOW);
    }
}

void Uln2003Coils::release() {
    energize(0);
}
