#include "travel.h"

#include <algorithm>

namespace alpiste {

int32_t clampToTravel(int32_t position, const TravelGeometry& geometry) {
    return std::clamp<int32_t>(position, 0, geometry.travelSteps);
}

int32_t positionFor(Pose pose, const TravelGeometry& geometry) {
    return pose == geometry.homeEndPose ? 0 : geometry.travelSteps;
}

HomingPlan planHoming(const HomingConfig& config, std::optional<int32_t> lastKnownPosition) {
    int32_t stallSteps = config.fullRevolutionSteps;
    if (lastKnownPosition.has_value() && *lastKnownPosition >= 0) {
        const int32_t shortcut =
            *lastKnownPosition + config.backoffSteps + config.knownPositionMarginSteps;
        stallSteps = std::min(stallSteps, shortcut);
    }
    return HomingPlan{stallSteps, config.backoffSteps};
}

}  // namespace alpiste
