#include <unity.h>

#include "coil_sequence.h"

using alpiste::advancePhase;
using alpiste::coilsFor;
using alpiste::kPhaseCount;

namespace {

int bitCount(uint8_t value) {
    int count = 0;
    for (; value != 0; value >>= 1) {
        count += value & 1;
    }
    return count;
}

}  // namespace

void setUp() {}
void tearDown() {}

void test_every_phase_energizes_two_coils() {
    for (uint8_t phase = 0; phase < kPhaseCount; ++phase) {
        TEST_ASSERT_EQUAL_INT(2, bitCount(coilsFor(phase)));
    }
}

void test_neighbouring_phases_share_one_coil() {
    for (uint8_t phase = 0; phase < kPhaseCount; ++phase) {
        const uint8_t current = coilsFor(phase);
        const uint8_t next = coilsFor(advancePhase(phase, +1));
        TEST_ASSERT_EQUAL_INT(1, bitCount(current & next));
        TEST_ASSERT_EQUAL_INT(2, bitCount(current ^ next));
    }
}

void test_only_four_coils_are_used() {
    for (uint8_t phase = 0; phase < kPhaseCount; ++phase) {
        TEST_ASSERT_EQUAL_HEX8(0, coilsFor(phase) & 0xF0);
    }
}

void test_phase_wraps_both_ways() {
    TEST_ASSERT_EQUAL_UINT8(0, advancePhase(3, +1));
    TEST_ASSERT_EQUAL_UINT8(3, advancePhase(0, -1));
    TEST_ASSERT_EQUAL_UINT8(2, advancePhase(1, +1));
}

void test_out_of_range_phase_is_wrapped() {
    TEST_ASSERT_EQUAL_HEX8(coilsFor(1), coilsFor(5));
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_every_phase_energizes_two_coils);
    RUN_TEST(test_neighbouring_phases_share_one_coil);
    RUN_TEST(test_only_four_coils_are_used);
    RUN_TEST(test_phase_wraps_both_ways);
    RUN_TEST(test_out_of_range_phase_is_wrapped);
    return UNITY_END();
}
