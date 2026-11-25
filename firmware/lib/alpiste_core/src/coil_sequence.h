#pragma once

#include <cstdint>

namespace alpiste {

constexpr uint8_t kPhaseCount = 4;

// Bit n of the result drives coil input IN(n+1) of the ULN2003.
uint8_t coilsFor(uint8_t phase);

uint8_t advancePhase(uint8_t phase, int8_t direction);

}  // namespace alpiste
