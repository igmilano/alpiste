#include "air_quality.h"

namespace alpiste {

Pose nextPose(Pose current, uint16_t co2Ppm, const Co2Thresholds& thresholds) {
    if (co2Ppm >= thresholds.dropAtPpm) {
        return Pose::Down;
    }
    if (co2Ppm <= thresholds.riseAtPpm) {
        return Pose::Up;
    }
    return current;
}

Pose oppositePose(Pose pose) {
    return pose == Pose::Up ? Pose::Down : Pose::Up;
}

const char* poseName(Pose pose) {
    return pose == Pose::Up ? "up" : "down";
}

}  // namespace alpiste
