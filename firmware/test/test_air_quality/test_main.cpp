#include <unity.h>

#include "air_quality.h"

using alpiste::Co2Thresholds;
using alpiste::nextPose;
using alpiste::Pose;

namespace {

constexpr Co2Thresholds kThresholds{1000, 800};

}  // namespace

void setUp() {}
void tearDown() {}

void test_drops_at_the_drop_threshold() {
    TEST_ASSERT_EQUAL(Pose::Down, nextPose(Pose::Up, 1000, kThresholds));
    TEST_ASSERT_EQUAL(Pose::Down, nextPose(Pose::Up, 2500, kThresholds));
}

void test_stays_up_just_below_the_drop_threshold() {
    TEST_ASSERT_EQUAL(Pose::Up, nextPose(Pose::Up, 999, kThresholds));
}

void test_rises_at_the_rise_threshold() {
    TEST_ASSERT_EQUAL(Pose::Up, nextPose(Pose::Down, 800, kThresholds));
    TEST_ASSERT_EQUAL(Pose::Up, nextPose(Pose::Down, 400, kThresholds));
}

void test_stays_down_just_above_the_rise_threshold() {
    TEST_ASSERT_EQUAL(Pose::Down, nextPose(Pose::Down, 801, kThresholds));
}

void test_keeps_the_current_pose_inside_the_band() {
    TEST_ASSERT_EQUAL(Pose::Up, nextPose(Pose::Up, 900, kThresholds));
    TEST_ASSERT_EQUAL(Pose::Down, nextPose(Pose::Down, 900, kThresholds));
}

void test_a_rising_then_falling_trace_switches_once_each_way() {
    const uint16_t trace[] = {600, 850, 990, 1000, 950, 820, 801, 800, 900};
    const Pose expected[] = {Pose::Up,   Pose::Up,   Pose::Up,   Pose::Down, Pose::Down,
                             Pose::Down, Pose::Down, Pose::Up,   Pose::Up};
    Pose pose = Pose::Up;
    for (size_t i = 0; i < sizeof(trace) / sizeof(trace[0]); ++i) {
        pose = nextPose(pose, trace[i], kThresholds);
        TEST_ASSERT_EQUAL_MESSAGE(expected[i], pose, "unexpected pose in trace");
    }
}

void test_thresholds_must_leave_a_gap() {
    TEST_ASSERT_TRUE(alpiste::isValid(kThresholds));
    TEST_ASSERT_FALSE(alpiste::isValid(Co2Thresholds{800, 800}));
    TEST_ASSERT_FALSE(alpiste::isValid(Co2Thresholds{800, 1000}));
}

void test_opposite_pose_flips_both_ways() {
    TEST_ASSERT_EQUAL(Pose::Down, alpiste::oppositePose(Pose::Up));
    TEST_ASSERT_EQUAL(Pose::Up, alpiste::oppositePose(Pose::Down));
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_drops_at_the_drop_threshold);
    RUN_TEST(test_stays_up_just_below_the_drop_threshold);
    RUN_TEST(test_rises_at_the_rise_threshold);
    RUN_TEST(test_stays_down_just_above_the_rise_threshold);
    RUN_TEST(test_keeps_the_current_pose_inside_the_band);
    RUN_TEST(test_a_rising_then_falling_trace_switches_once_each_way);
    RUN_TEST(test_thresholds_must_leave_a_gap);
    RUN_TEST(test_opposite_pose_flips_both_ways);
    return UNITY_END();
}
