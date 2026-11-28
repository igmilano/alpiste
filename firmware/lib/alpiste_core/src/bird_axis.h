#pragma once

#include <cstdint>

#include "ports.h"
#include "travel.h"

namespace alpiste {

struct AxisConfig {
    bool awayFromStopIsForward;
    uint32_t moveStepIntervalUs;
    uint32_t homingStepIntervalUs;
};

// The phase is kept next to the position because the rotor rests on the
// last energized phase. Resuming from any other phase would make the first
// step jump or slip.
struct AxisState {
    int32_t position;
    uint8_t phase;
};

class BirdAxis {
public:
    BirdAxis(StepperCoils& coils, Clock& clock, const AxisConfig& config);

    void home(const HomingPlan& plan);
    void moveTo(int32_t target);

    AxisState state() const { return state_; }
    void restore(const AxisState& state) { state_ = state; }

private:
    void holdCurrentPhase(uint32_t intervalUs);
    void step(int8_t awayFromStop, uint32_t intervalUs);

    StepperCoils& coils_;
    Clock& clock_;
    AxisConfig config_;
    AxisState state_{0, 0};
};

}  // namespace alpiste
