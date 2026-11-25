#include "coil_sequence.h"

namespace alpiste {

namespace {

// Two coils are energized in every phase, which gives the most holding and
// pull-in torque the 28BYJ-48 can deliver when lifting the bird.
constexpr uint8_t kCoilPatterns[kPhaseCount] = {
    0b0011, 0b0110, 0b1100, 0b1001,
};

}  // namespace

uint8_t coilsFor(uint8_t phase) {
    return kCoilPatterns[phase % kPhaseCount];
}

uint8_t advancePhase(uint8_t phase, int8_t direction) {
    const int next = static_cast<int>(phase % kPhaseCount) + direction;
    return static_cast<uint8_t>((next + kPhaseCount) % kPhaseCount);
}

}  // namespace alpiste
