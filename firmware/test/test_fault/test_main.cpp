#include <unity.h>

#include "fault.h"

using alpiste::Fault;
using alpiste::SensorStatus;

void setUp() {}
void tearDown() {}

void test_ok_reading_has_no_fault_and_no_blinks() {
    TEST_ASSERT_EQUAL(Fault::None, alpiste::faultFor(SensorStatus::Ok));
    TEST_ASSERT_EQUAL_UINT8(0, alpiste::blinkCount(Fault::None));
}

void test_each_sensor_failure_has_its_own_blink_count() {
    const SensorStatus failures[] = {SensorStatus::NotResponding, SensorStatus::CrcMismatch,
                                     SensorStatus::Timeout, SensorStatus::InvalidData};
    uint8_t seen[8] = {};
    for (SensorStatus status : failures) {
        const uint8_t blinks = alpiste::blinkCount(alpiste::faultFor(status));
        TEST_ASSERT_TRUE(blinks >= 2 && blinks < 8);
        TEST_ASSERT_EQUAL_UINT8(0, seen[blinks]);
        seen[blinks] = 1;
    }
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_ok_reading_has_no_fault_and_no_blinks);
    RUN_TEST(test_each_sensor_failure_has_its_own_blink_count);
    return UNITY_END();
}
