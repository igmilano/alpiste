#pragma once

#include <cstdint>
#include <optional>

#include "air_quality.h"

namespace alpiste {

// Positions are full steps measured from the home end of the travel, which
// is HOME_BACKOFF_STEPS away from the printed stop. They grow away from the
// stop and never leave [0, travelSteps], so the bird never turns a full 360.
struct TravelGeometry {
    int32_t travelSteps;
    Pose homeEndPose;
};

struct HomingConfig {
    int32_t fullRevolutionSteps;
    int32_t backoffSteps;
    int32_t knownPositionMarginSteps;
};

struct HomingPlan {
    int32_t stallSteps;
    int32_t backoffSteps;
};

int32_t clampToTravel(int32_t position, const TravelGeometry& geometry);

int32_t positionFor(Pose pose, const TravelGeometry& geometry);

// Without a trusted position the bird may be anywhere in its travel, so it
// takes a full revolution to be sure the tab reaches the stop.
HomingPlan planHoming(const HomingConfig& config, std::optional<int32_t> lastKnownPosition);

}  // namespace alpiste
