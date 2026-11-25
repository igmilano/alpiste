#pragma once

#include <cstdint>

#include "ports.h"

namespace alpiste {

enum class Fault : uint8_t {
    None,
    SensorNotResponding,
    SensorCrcMismatch,
    SensorTimeout,
    SensorInvalidData,
};

Fault faultFor(SensorStatus status);

// Number of LED blinks that identifies the fault. Starts at 2 so that a
// fault is never confused with a single stray flash.
uint8_t blinkCount(Fault fault);

const char* faultName(Fault fault);

}  // namespace alpiste
