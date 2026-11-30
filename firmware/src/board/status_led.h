#pragma once

#include <cstdint>

class StatusLed {
public:
    StatusLed(uint8_t pin, bool activeLow);

    void begin();
    void set(bool on);
    void blink(uint8_t count);

private:
    uint8_t pin_;
    bool activeLow_;
};
