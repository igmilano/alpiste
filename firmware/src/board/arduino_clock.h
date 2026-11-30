#pragma once

#include <Arduino.h>

#include "ports.h"

class ArduinoClock : public alpiste::Clock {
public:
    void delayMicros(uint32_t micros) override { delayMicroseconds(micros); }
    void delayMillis(uint32_t millis) override { delay(millis); }
};
