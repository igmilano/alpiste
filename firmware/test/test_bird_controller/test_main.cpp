#include <unity.h>

#include "../support/fakes.h"
#include "bird_controller.h"

using alpiste::AxisConfig;
using alpiste::BirdAxis;
using alpiste::BirdController;
using alpiste::Co2Reading;
using alpiste::ControllerConfig;
using alpiste::Fault;
using alpiste::Pose;
using alpiste::SensorStatus;

namespace {

constexpr int32_t kTravel = 2038;
constexpr int32_t kBackoff = 34;
constexpr AxisConfig kAxisConfig{true, 1500, 2500};

ControllerConfig makeConfig(Pose homeEndPose = Pose::Up, bool rememberPosition = false) {
    return ControllerConfig{
        {1000, 800}, {kTravel, homeEndPose}, {4076, kBackoff, 256}, rememberPosition,
    };
}

Co2Reading ok(uint16_t ppm) {
    return Co2Reading{SensorStatus::Ok, ppm, 21.0f, 40.0f};
}

Co2Reading failed(SensorStatus status) {
    return Co2Reading{status, 0, 0.0f, 0.0f};
}

struct Rig {
    explicit Rig(const ControllerConfig& config, int32_t startRotor = 1200)
        : motor(0), axis(motor, clock, kAxisConfig), controller(axis, store, config) {
        motor.rotor = startRotor;
    }

    int32_t birdPosition() const { return motor.rotor - kBackoff; }

    fakes::Motor motor;
    fakes::Clock clock;
    fakes::PositionStore store;
    BirdAxis axis;
    BirdController controller;
};

}  // namespace

void setUp() {}
void tearDown() {}

void test_cold_start_homes_and_rises() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    TEST_ASSERT_EQUAL(Pose::Up, rig.controller.state().pose);
    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());
    TEST_ASSERT_FALSE(rig.motor.energized);
}

void test_cold_start_rises_when_up_is_the_far_end() {
    Rig rig(makeConfig(Pose::Down));
    rig.controller.startCold();
    TEST_ASSERT_EQUAL_INT32(kTravel, rig.birdPosition());
}

void test_high_co2_drops_and_low_co2_rises() {
    Rig rig(makeConfig());
    rig.controller.startCold();

    rig.controller.handleReading(ok(1200));
    TEST_ASSERT_EQUAL(Pose::Down, rig.controller.state().pose);
    TEST_ASSERT_EQUAL_INT32(kTravel, rig.birdPosition());

    rig.controller.handleReading(ok(900));
    TEST_ASSERT_EQUAL_INT32(kTravel, rig.birdPosition());

    rig.controller.handleReading(ok(750));
    TEST_ASSERT_EQUAL(Pose::Up, rig.controller.state().pose);
    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());
}

void test_bird_never_leaves_its_travel() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    rig.motor.maxRotor = rig.motor.rotor;
    rig.motor.minRotor = rig.motor.rotor;

    rig.controller.handleReading(ok(1500));
    rig.controller.togglePose();
    rig.controller.togglePose();
    rig.controller.togglePose();
    rig.controller.handleReading(ok(500));

    TEST_ASSERT_EQUAL_INT32(kBackoff, rig.motor.minRotor);
    TEST_ASSERT_EQUAL_INT32(kBackoff + kTravel, rig.motor.maxRotor);
}

void test_sensor_failure_raises_the_bird_and_reports_the_fault() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    rig.controller.handleReading(ok(1500));

    rig.controller.handleReading(failed(SensorStatus::NotResponding));

    TEST_ASSERT_EQUAL(Pose::Up, rig.controller.state().pose);
    TEST_ASSERT_EQUAL(Fault::SensorNotResponding, rig.controller.state().fault);
    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());
}

void test_a_good_reading_clears_the_fault() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    rig.controller.handleReading(failed(SensorStatus::Timeout));
    rig.controller.handleReading(ok(600));
    TEST_ASSERT_EQUAL(Fault::None, rig.controller.state().fault);
}

void test_toggle_drops_then_rises() {
    Rig rig(makeConfig());
    rig.controller.startCold();

    rig.controller.togglePose();
    TEST_ASSERT_EQUAL(Pose::Down, rig.controller.state().pose);
    TEST_ASSERT_EQUAL_INT32(kTravel, rig.birdPosition());
    TEST_ASSERT_FALSE(rig.motor.energized);

    rig.controller.togglePose();
    TEST_ASSERT_EQUAL(Pose::Up, rig.controller.state().pose);
    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());
}

void test_toggle_is_relative_to_the_current_pose() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    rig.controller.handleReading(ok(1500));

    rig.controller.togglePose();

    TEST_ASSERT_EQUAL(Pose::Up, rig.controller.state().pose);
    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());
}

void test_each_toggle_is_a_full_travel_in_the_opposite_direction() {
    Rig rig(makeConfig(Pose::Down));
    rig.controller.startCold();
    const int32_t stepsBefore = rig.motor.takenSteps;

    rig.controller.togglePose();
    TEST_ASSERT_EQUAL_INT32(kTravel, rig.motor.takenSteps - stepsBefore);
    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());

    rig.controller.togglePose();
    TEST_ASSERT_EQUAL_INT32(2 * kTravel, rig.motor.takenSteps - stepsBefore);
    TEST_ASSERT_EQUAL_INT32(kTravel, rig.birdPosition());
}

void test_next_reading_reapplies_the_co2_decision() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    rig.controller.togglePose();

    rig.controller.handleReading(ok(600));

    TEST_ASSERT_EQUAL(Pose::Up, rig.controller.state().pose);
    TEST_ASSERT_FALSE(rig.controller.state().poseSetByButton);
    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());
}

void test_reading_inside_the_band_keeps_the_pose_the_button_set() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    rig.controller.togglePose();

    rig.controller.handleReading(ok(900));

    TEST_ASSERT_EQUAL(Pose::Down, rig.controller.state().pose);
}

void test_failed_reading_keeps_the_pose_the_button_set() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    rig.controller.togglePose();

    rig.controller.handleReading(failed(SensorStatus::NotResponding));
    rig.controller.handleReading(failed(SensorStatus::NotResponding));

    TEST_ASSERT_EQUAL(Pose::Down, rig.controller.state().pose);
    TEST_ASSERT_EQUAL(Fault::SensorNotResponding, rig.controller.state().fault);
    TEST_ASSERT_EQUAL_INT32(kTravel, rig.birdPosition());

    rig.controller.togglePose();
    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());
}

void test_cold_start_forgets_the_button_pose() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    rig.controller.togglePose();

    rig.controller.startCold();
    rig.controller.handleReading(failed(SensorStatus::Timeout));

    TEST_ASSERT_EQUAL(Pose::Up, rig.controller.state().pose);
    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());
}

void test_resume_continues_from_the_retained_state() {
    Rig first(makeConfig());
    first.controller.startCold();
    first.controller.handleReading(ok(1500));
    const auto retained = first.controller.state();

    BirdAxis axis(first.motor, first.clock, kAxisConfig);
    BirdController resumed(axis, first.store, makeConfig());
    resumed.resume(retained);
    resumed.handleReading(ok(700));

    TEST_ASSERT_EQUAL_INT32(0, first.birdPosition());
}

void test_resume_keeps_the_pose_the_button_set() {
    Rig first(makeConfig());
    first.controller.startCold();
    first.controller.togglePose();
    const auto retained = first.controller.state();

    BirdAxis axis(first.motor, first.clock, kAxisConfig);
    BirdController resumed(axis, first.store, makeConfig());
    resumed.resume(retained);
    resumed.handleReading(failed(SensorStatus::NotResponding));

    TEST_ASSERT_EQUAL(Pose::Down, resumed.state().pose);
    TEST_ASSERT_EQUAL_INT32(kTravel, first.birdPosition());
}

void test_remembered_position_is_invalid_while_moving_and_saved_after() {
    Rig rig(makeConfig(Pose::Up, true));
    rig.controller.startCold();
    TEST_ASSERT_TRUE(rig.store.stored.has_value());
    TEST_ASSERT_EQUAL_INT32(0, *rig.store.stored);

    const int invalidationsBefore = rig.store.invalidations;
    rig.controller.handleReading(ok(1500));

    TEST_ASSERT_EQUAL_INT(invalidationsBefore + 1, rig.store.invalidations);
    TEST_ASSERT_EQUAL_INT32(kTravel, *rig.store.stored);
}

void test_remembered_position_shortens_homing() {
    Rig rig(makeConfig(Pose::Up, true), kBackoff + kTravel);
    rig.store.stored = kTravel;

    rig.controller.startCold();

    TEST_ASSERT_EQUAL_INT32(0, rig.birdPosition());
    TEST_ASSERT_EQUAL_INT32(256, rig.motor.skippedSteps);
}

void test_store_is_untouched_when_remembering_is_off() {
    Rig rig(makeConfig());
    rig.controller.startCold();
    rig.controller.handleReading(ok(1500));
    TEST_ASSERT_EQUAL_INT(0, rig.store.saves);
    TEST_ASSERT_EQUAL_INT(0, rig.store.invalidations);
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_cold_start_homes_and_rises);
    RUN_TEST(test_cold_start_rises_when_up_is_the_far_end);
    RUN_TEST(test_high_co2_drops_and_low_co2_rises);
    RUN_TEST(test_bird_never_leaves_its_travel);
    RUN_TEST(test_sensor_failure_raises_the_bird_and_reports_the_fault);
    RUN_TEST(test_a_good_reading_clears_the_fault);
    RUN_TEST(test_toggle_drops_then_rises);
    RUN_TEST(test_toggle_is_relative_to_the_current_pose);
    RUN_TEST(test_each_toggle_is_a_full_travel_in_the_opposite_direction);
    RUN_TEST(test_next_reading_reapplies_the_co2_decision);
    RUN_TEST(test_reading_inside_the_band_keeps_the_pose_the_button_set);
    RUN_TEST(test_failed_reading_keeps_the_pose_the_button_set);
    RUN_TEST(test_cold_start_forgets_the_button_pose);
    RUN_TEST(test_resume_continues_from_the_retained_state);
    RUN_TEST(test_resume_keeps_the_pose_the_button_set);
    RUN_TEST(test_remembered_position_is_invalid_while_moving_and_saved_after);
    RUN_TEST(test_remembered_position_shortens_homing);
    RUN_TEST(test_store_is_untouched_when_remembering_is_off);
    return UNITY_END();
}
