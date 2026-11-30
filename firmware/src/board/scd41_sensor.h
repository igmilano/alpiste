#pragma once

#include <Wire.h>

#include "ports.h"
#include "scd41_protocol.h"

class Scd41Sensor : public alpiste::Co2Sensor {
public:
    Scd41Sensor(TwoWire& wire, alpiste::Clock& clock);

    // Leaves the sensor idle and ready for single-shot measurements.
    void begin(uint8_t sdaPin, uint8_t sclPin, bool afterPowerOn);

    alpiste::Co2Reading measure() override;

private:
    bool sendCommand(alpiste::scd41::Command command);
    bool readFrame(uint8_t* frame, size_t length);
    alpiste::Co2Reading failure(alpiste::SensorStatus status) const;

    TwoWire& wire_;
    alpiste::Clock& clock_;
};
