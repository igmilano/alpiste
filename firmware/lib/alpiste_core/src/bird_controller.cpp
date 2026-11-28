#include "bird_controller.h"

namespace alpiste {

BirdController::BirdController(BirdAxis& axis, PositionStore& positionStore, const ControllerConfig& config)
    : axis_(axis), positionStore_(positionStore), config_(config) {}

void BirdController::startCold() {
    pose_ = Pose::Up;
    fault_ = Fault::None;
    poseSetByButton_ = false;
    home();
    settleInPose();
}

void BirdController::resume(const BirdState& state) {
    axis_.restore(state.axis);
    pose_ = state.pose;
    fault_ = state.fault;
    poseSetByButton_ = state.poseSetByButton;
}

void BirdController::handleReading(const Co2Reading& reading) {
    fault_ = faultFor(reading.status);
    if (fault_ == Fault::None) {
        pose_ = nextPose(pose_, reading.co2Ppm, config_.thresholds);
        poseSetByButton_ = false;
    } else if (!poseSetByButton_) {
        pose_ = Pose::Up;
    }
    settleInPose();
}

void BirdController::togglePose() {
    pose_ = oppositePose(pose_);
    poseSetByButton_ = true;
    settleInPose();
}

void BirdController::home() {
    std::optional<int32_t> lastKnown;
    if (config_.rememberPositionAcrossPowerOff) {
        lastKnown = positionStore_.load();
        positionStore_.invalidate();
    }
    axis_.home(planHoming(config_.homing, lastKnown));
    if (config_.rememberPositionAcrossPowerOff) {
        positionStore_.save(axis_.state().position);
    }
}

void BirdController::moveTo(int32_t position) {
    const int32_t target = clampToTravel(position, config_.geometry);
    if (target == axis_.state().position) {
        return;
    }
    if (config_.rememberPositionAcrossPowerOff) {
        positionStore_.invalidate();
    }
    axis_.moveTo(target);
    if (config_.rememberPositionAcrossPowerOff) {
        positionStore_.save(target);
    }
}

void BirdController::settleInPose() {
    moveTo(positionFor(pose_, config_.geometry));
}

}  // namespace alpiste
