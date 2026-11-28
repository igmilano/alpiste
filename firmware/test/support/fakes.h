#pragma once

#include <cstdint>
#include <optional>
#include <vector>

#include "coil_sequence.h"
#include "ports.h"

namespace fakes {

// Tracks where the rotor would be by watching which coil pattern the
// coils receive, and models a hard stop the rotor cannot pass.
class Motor : public alpiste::StepperCoils {
public:
    enum class StopSide : uint8_t { Below, Above };

    explicit Motor(std::optional<int32_t> stopAt = std::nullopt, StopSide stopSide = StopSide::Below)
        : stopAt_(stopAt), stopSide_(stopSide) {}

    void energize(uint8_t coilMask) override {
        energized = coilMask != 0;
        const int8_t delta = phaseDelta(coilMask);
        if (delta == 0) {
            return;
        }
        const int32_t next = rotor + delta;
        if (blockedByStop(next)) {
            ++skippedSteps;
            lastMask_ = coilMask;
            return;
        }
        rotor = next;
        ++takenSteps;
        maxRotor = rotor > maxRotor ? rotor : maxRotor;
        minRotor = rotor < minRotor ? rotor : minRotor;
        lastMask_ = coilMask;
    }

    void release() override {
        energized = false;
        ++releases;
    }

    int32_t rotor = 0;
    int32_t maxRotor = 0;
    int32_t minRotor = 0;
    int32_t takenSteps = 0;
    int32_t skippedSteps = 0;
    int releases = 0;
    bool energized = false;

private:
    bool blockedByStop(int32_t next) const {
        if (!stopAt_.has_value()) {
            return false;
        }
        return stopSide_ == StopSide::Below ? next < *stopAt_ : next > *stopAt_;
    }

    int8_t phaseDelta(uint8_t coilMask) {
        if (lastMask_ == 0) {
            lastMask_ = coilMask;
            return 0;
        }
        for (uint8_t phase = 0; phase < alpiste::kPhaseCount; ++phase) {
            if (alpiste::coilsFor(phase) != lastMask_) {
                continue;
            }
            if (alpiste::coilsFor(alpiste::advancePhase(phase, +1)) == coilMask) {
                return +1;
            }
            if (alpiste::coilsFor(alpiste::advancePhase(phase, -1)) == coilMask) {
                return -1;
            }
        }
        return 0;
    }

    std::optional<int32_t> stopAt_;
    StopSide stopSide_;
    uint8_t lastMask_ = 0;
};

class Clock : public alpiste::Clock {
public:
    void delayMicros(uint32_t micros) override { elapsedUs += micros; }
    void delayMillis(uint32_t millis) override {
        elapsedUs += static_cast<uint64_t>(millis) * 1000;
        pauses.push_back(millis);
    }

    uint64_t elapsedUs = 0;
    std::vector<uint32_t> pauses;
};

class PositionStore : public alpiste::PositionStore {
public:
    std::optional<int32_t> load() override { return stored; }
    void save(int32_t position) override {
        stored = position;
        ++saves;
    }
    void invalidate() override {
        stored.reset();
        ++invalidations;
    }

    std::optional<int32_t> stored;
    int saves = 0;
    int invalidations = 0;
};

}  // namespace fakes
