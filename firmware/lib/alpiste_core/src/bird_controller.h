#pragma once

#include <cstdint>

#include "air_quality.h"
#include "bird_axis.h"
#include "fault.h"
#include "ports.h"
#include "travel.h"

namespace alpiste {

struct ControllerConfig {
    Co2Thresholds thresholds;
    TravelGeometry geometry;
    HomingConfig homing;
    bool rememberPositionAcrossPowerOff;
};

struct BirdState {
    AxisState axis;
    Pose pose;
    Fault fault;
    // Set by the button, cleared by the next good reading. While set, a
    // failed reading leaves the pose alone instead of raising the bird.
    bool poseSetByButton;
};

class BirdController {
public:
    BirdController(BirdAxis& axis, PositionStore& positionStore, const ControllerConfig& config);

    // After power-on nothing is known about the bird, so it homes and rises.
    void startCold();
    void resume(const BirdState& state);

    void handleReading(const Co2Reading& reading);
    void togglePose();

    BirdState state() const { return BirdState{axis_.state(), pose_, fault_, poseSetByButton_}; }

private:
    void home();
    void moveTo(int32_t position);
    void settleInPose();

    BirdAxis& axis_;
    PositionStore& positionStore_;
    ControllerConfig config_;
    Pose pose_ = Pose::Up;
    Fault fault_ = Fault::None;
    bool poseSetByButton_ = false;
};

}  // namespace alpiste
