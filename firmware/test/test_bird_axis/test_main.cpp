#include <unity.h>

#include "../support/fakes.h"
#include "bird_axis.h"

using alpiste::AxisConfig;
using alpiste::BirdAxis;
using alpiste::HomingPlan;

namespace {

constexpr AxisConfig kForward{true, 1500, 2500};
constexpr AxisConfig kReversed{false, 1500, 2500};

}  // namespace

void setUp() {}
void tearDown() {}

void test_move_steps_to_the_target_and_releases_the_coils() {
    fakes::Motor motor;
    fakes::Clock clock;
    BirdAxis axis(motor, clock, kForward);

    axis.moveTo(2038);

    TEST_ASSERT_EQUAL_INT32(2038, axis.state().position);
    TEST_ASSERT_EQUAL_INT32(2038, motor.rotor);
    TEST_ASSERT_FALSE(motor.energized);
    TEST_ASSERT_EQUAL_INT(1, motor.releases);
}

void test_move_back_reverses_direction() {
    fakes::Motor motor;
    fakes::Clock clock;
    BirdAxis axis(motor, clock, kForward);

    axis.moveTo(2038);
    axis.moveTo(0);

    TEST_ASSERT_EQUAL_INT32(0, motor.rotor);
    TEST_ASSERT_EQUAL_INT32(2038, motor.maxRotor);
    TEST_ASSERT_EQUAL_INT32(0, motor.minRotor);
}

void test_reversed_wiring_turns_the_other_way() {
    fakes::Motor motor;
    fakes::Clock clock;
    BirdAxis axis(motor, clock, kReversed);

    axis.moveTo(500);

    TEST_ASSERT_EQUAL_INT32(500, axis.state().position);
    TEST_ASSERT_EQUAL_INT32(-500, motor.rotor);
}

void test_move_to_the_current_position_leaves_the_coils_alone() {
    fakes::Motor motor;
    fakes::Clock clock;
    BirdAxis axis(motor, clock, kForward);

    axis.moveTo(0);

    TEST_ASSERT_EQUAL_INT(0, motor.releases);
    TEST_ASSERT_EQUAL_UINT64(0, clock.elapsedUs);
}

void test_move_uses_the_move_step_interval() {
    fakes::Motor motor;
    fakes::Clock clock;
    BirdAxis axis(motor, clock, kForward);

    axis.moveTo(100);

    TEST_ASSERT_EQUAL_UINT64((100 + 1) * 1500ULL, clock.elapsedUs);
}

void test_homing_stalls_against_the_stop_then_backs_off() {
    fakes::Motor motor(0);
    motor.rotor = 1500;
    fakes::Clock clock;
    BirdAxis axis(motor, clock, kForward);

    axis.home(HomingPlan{4076, 34});

    TEST_ASSERT_EQUAL_INT32(0, axis.state().position);
    TEST_ASSERT_EQUAL_INT32(34, motor.rotor);
    TEST_ASSERT_EQUAL_INT32(4076 - 1500, motor.skippedSteps);
    TEST_ASSERT_FALSE(motor.energized);
}

void test_reversed_wiring_homes_and_backs_off_the_other_way() {
    fakes::Motor motor(0, fakes::Motor::StopSide::Above);
    motor.rotor = -1500;
    fakes::Clock clock;
    BirdAxis axis(motor, clock, kReversed);

    axis.home(HomingPlan{4076, 34});

    TEST_ASSERT_EQUAL_INT32(0, axis.state().position);
    TEST_ASSERT_EQUAL_INT32(-34, motor.rotor);
    TEST_ASSERT_EQUAL_INT32(4076 - 1500, motor.skippedSteps);
    TEST_ASSERT_EQUAL_INT32(0, motor.maxRotor);
    TEST_ASSERT_FALSE(motor.energized);

    axis.moveTo(2038);
    TEST_ASSERT_EQUAL_INT32(-34 - 2038, motor.rotor);
    axis.moveTo(0);
    TEST_ASSERT_EQUAL_INT32(-34, motor.rotor);
}

void test_homing_works_from_an_unknown_position() {
    fakes::Motor motor(0);
    motor.rotor = 2038;
    fakes::Clock clock;
    BirdAxis axis(motor, clock, kForward);
    axis.restore({777, 3});

    axis.home(HomingPlan{4076, 34});
    axis.moveTo(2038);

    TEST_ASSERT_EQUAL_INT32(34 + 2038, motor.rotor);
}

void test_restored_state_continues_without_losing_a_step() {
    fakes::Motor motor;
    fakes::Clock clock;
    BirdAxis beforeSleep(motor, clock, kForward);
    beforeSleep.moveTo(1001);

    BirdAxis afterSleep(motor, clock, kForward);
    afterSleep.restore(beforeSleep.state());
    afterSleep.moveTo(0);

    TEST_ASSERT_EQUAL_INT32(0, motor.rotor);
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_move_steps_to_the_target_and_releases_the_coils);
    RUN_TEST(test_move_back_reverses_direction);
    RUN_TEST(test_reversed_wiring_turns_the_other_way);
    RUN_TEST(test_move_to_the_current_position_leaves_the_coils_alone);
    RUN_TEST(test_move_uses_the_move_step_interval);
    RUN_TEST(test_homing_stalls_against_the_stop_then_backs_off);
    RUN_TEST(test_reversed_wiring_homes_and_backs_off_the_other_way);
    RUN_TEST(test_homing_works_from_an_unknown_position);
    RUN_TEST(test_restored_state_continues_without_losing_a_step);
    return UNITY_END();
}
