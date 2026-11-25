#include <unity.h>

#include "travel.h"

using alpiste::HomingConfig;
using alpiste::Pose;
using alpiste::TravelGeometry;

namespace {

constexpr TravelGeometry kUpAtHome{2038, Pose::Up};
constexpr TravelGeometry kDownAtHome{2038, Pose::Down};
constexpr HomingConfig kHoming{4076, 34, 256};

}  // namespace

void setUp() {}
void tearDown() {}

void test_pose_positions_follow_the_home_end() {
    TEST_ASSERT_EQUAL_INT32(0, alpiste::positionFor(Pose::Up, kUpAtHome));
    TEST_ASSERT_EQUAL_INT32(2038, alpiste::positionFor(Pose::Down, kUpAtHome));
    TEST_ASSERT_EQUAL_INT32(2038, alpiste::positionFor(Pose::Up, kDownAtHome));
    TEST_ASSERT_EQUAL_INT32(0, alpiste::positionFor(Pose::Down, kDownAtHome));
}

void test_clamp_keeps_positions_inside_the_travel() {
    TEST_ASSERT_EQUAL_INT32(0, alpiste::clampToTravel(-5, kUpAtHome));
    TEST_ASSERT_EQUAL_INT32(2038, alpiste::clampToTravel(5000, kUpAtHome));
    TEST_ASSERT_EQUAL_INT32(700, alpiste::clampToTravel(700, kUpAtHome));
}

void test_homing_without_a_known_position_drives_a_full_revolution() {
    const auto plan = alpiste::planHoming(kHoming, std::nullopt);
    TEST_ASSERT_EQUAL_INT32(4076, plan.stallSteps);
    TEST_ASSERT_EQUAL_INT32(34, plan.backoffSteps);
}

void test_homing_from_a_known_position_drives_just_past_the_stop() {
    TEST_ASSERT_EQUAL_INT32(0 + 34 + 256, alpiste::planHoming(kHoming, 0).stallSteps);
    TEST_ASSERT_EQUAL_INT32(2038 + 34 + 256, alpiste::planHoming(kHoming, 2038).stallSteps);
}

void test_homing_never_exceeds_a_full_revolution() {
    TEST_ASSERT_EQUAL_INT32(4076, alpiste::planHoming(kHoming, 4000).stallSteps);
}

void test_homing_ignores_a_negative_known_position() {
    TEST_ASSERT_EQUAL_INT32(4076, alpiste::planHoming(kHoming, -10).stallSteps);
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_pose_positions_follow_the_home_end);
    RUN_TEST(test_clamp_keeps_positions_inside_the_travel);
    RUN_TEST(test_homing_without_a_known_position_drives_a_full_revolution);
    RUN_TEST(test_homing_from_a_known_position_drives_just_past_the_stop);
    RUN_TEST(test_homing_never_exceeds_a_full_revolution);
    RUN_TEST(test_homing_ignores_a_negative_known_position);
    return UNITY_END();
}
