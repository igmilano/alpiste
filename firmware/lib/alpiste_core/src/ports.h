#pragma once

#include <cstdint>
#include <optional>

namespace alpiste {

class StepperCoils {
public:
    virtual ~StepperCoils() = default;
    virtual void energize(uint8_t coilMask) = 0;
    virtual void release() = 0;
};

class Clock {
public:
    virtual ~Clock() = default;
    virtual void delayMicros(uint32_t micros) = 0;
    virtual void delayMillis(uint32_t millis) = 0;
};

enum class SensorStatus : uint8_t { Ok, NotResponding, CrcMismatch, Timeout, InvalidData };

struct Co2Reading {
    SensorStatus status;
    uint16_t co2Ppm;
    float temperatureC;
    float humidityPercent;
};

class Co2Sensor {
public:
    virtual ~Co2Sensor() = default;
    virtual Co2Reading measure() = 0;
};

// Survives power-off. An absent value means the bird may have moved since
// the last save, for example because power was cut in the middle of a move.
class PositionStore {
public:
    virtual ~PositionStore() = default;
    virtual std::optional<int32_t> load() = 0;
    virtual void save(int32_t position) = 0;
    virtual void invalidate() = 0;
};

}  // namespace alpiste
