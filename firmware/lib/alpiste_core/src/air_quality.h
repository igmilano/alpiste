#pragma once

#include <cstdint>

namespace alpiste {

enum class Pose : uint8_t { Up, Down };

struct Co2Thresholds {
    uint16_t dropAtPpm;
    uint16_t riseAtPpm;
};

constexpr bool isValid(const Co2Thresholds& thresholds) {
    return thresholds.riseAtPpm < thresholds.dropAtPpm;
}

// Between the two thresholds the bird keeps its current pose, so a reading
// that hovers around one value does not make it flap.
Pose nextPose(Pose current, uint16_t co2Ppm, const Co2Thresholds& thresholds);

Pose oppositePose(Pose pose);

const char* poseName(Pose pose);

}  // namespace alpiste
