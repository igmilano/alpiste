#include "bird_axis.h"

#include "coil_sequence.h"

namespace alpiste {

BirdAxis::BirdAxis(StepperCoils& coils, Clock& clock, const AxisConfig& config)
    : coils_(coils), clock_(clock), config_(config) {}

void BirdAxis::home(const HomingPlan& plan) {
    holdCurrentPhase(config_.homingStepIntervalUs);
    for (int32_t i = 0; i < plan.stallSteps; ++i) {
        step(-1, config_.homingStepIntervalUs);
    }
    state_.position = -plan.backoffSteps;
    while (state_.position < 0) {
        step(+1, config_.homingStepIntervalUs);
    }
    coils_.release();
}

void BirdAxis::moveTo(int32_t target) {
    if (target == state_.position) {
        return;
    }
    holdCurrentPhase(config_.moveStepIntervalUs);
    while (state_.position != target) {
        step(target > state_.position ? +1 : -1, config_.moveStepIntervalUs);
    }
    coils_.release();
}

void BirdAxis::holdCurrentPhase(uint32_t intervalUs) {
    coils_.energize(coilsFor(state_.phase));
    clock_.delayMicros(intervalUs);
}

void BirdAxis::step(int8_t awayFromStop, uint32_t intervalUs) {
    const int8_t phaseDirection = config_.awayFromStopIsForward ? awayFromStop : -awayFromStop;
    state_.phase = advancePhase(state_.phase, phaseDirection);
    state_.position += awayFromStop;
    coils_.energize(coilsFor(state_.phase));
    clock_.delayMicros(intervalUs);
}

}  // namespace alpiste
