#include <unity.h>

#include "button_debouncer.h"

using alpiste::ButtonDebouncer;

namespace {

constexpr uint32_t kDebounceMs = 30;

ButtonDebouncer releasedDebouncer() {
    ButtonDebouncer debouncer(kDebounceMs);
    debouncer.update(false, 0);
    debouncer.update(false, kDebounceMs);
    return debouncer;
}

int countPresses(ButtonDebouncer& debouncer, const bool* levels, size_t count, uint32_t stepMs) {
    int presses = 0;
    for (size_t i = 0; i < count; ++i) {
        presses += debouncer.update(levels[i], 1000 + static_cast<uint32_t>(i) * stepMs) ? 1 : 0;
    }
    return presses;
}

}  // namespace

void setUp() {}
void tearDown() {}

void test_press_counts_once_held_for_the_debounce_time() {
    ButtonDebouncer debouncer = releasedDebouncer();
    TEST_ASSERT_FALSE(debouncer.update(true, 100));
    TEST_ASSERT_FALSE(debouncer.update(true, 129));
    TEST_ASSERT_TRUE(debouncer.update(true, 130));
}

void test_holding_the_button_counts_as_a_single_press() {
    ButtonDebouncer debouncer = releasedDebouncer();
    debouncer.update(true, 100);
    TEST_ASSERT_TRUE(debouncer.update(true, 130));
    for (uint32_t t = 140; t < 10000; t += 10) {
        TEST_ASSERT_FALSE(debouncer.update(true, t));
    }
}

void test_a_glitch_shorter_than_debounce_is_ignored() {
    ButtonDebouncer debouncer = releasedDebouncer();
    TEST_ASSERT_FALSE(debouncer.update(true, 100));
    TEST_ASSERT_FALSE(debouncer.update(false, 110));
    TEST_ASSERT_FALSE(debouncer.update(true, 120));
    TEST_ASSERT_FALSE(debouncer.update(true, 149));
    TEST_ASSERT_TRUE(debouncer.update(true, 150));
}

void test_bounce_on_release_does_not_double_the_press() {
    ButtonDebouncer debouncer = releasedDebouncer();
    const bool levels[] = {true, true, true, true, true, false, true, false, true, false, false, false, false};
    TEST_ASSERT_EQUAL_INT(1, countPresses(debouncer, levels, sizeof(levels), 10));
}

void test_two_separate_presses_count_twice() {
    ButtonDebouncer debouncer = releasedDebouncer();
    const bool levels[] = {true, true, true, true, false, false, false, false, true, true, true, true};
    TEST_ASSERT_EQUAL_INT(2, countPresses(debouncer, levels, sizeof(levels), 10));
}

void test_a_button_held_at_startup_needs_a_release_first() {
    ButtonDebouncer debouncer(kDebounceMs);
    TEST_ASSERT_FALSE(debouncer.update(true, 0));
    TEST_ASSERT_FALSE(debouncer.update(true, 500));
    debouncer.update(false, 600);
    debouncer.update(false, 630);
    debouncer.update(true, 700);
    TEST_ASSERT_TRUE(debouncer.update(true, 730));
}

void test_require_release_drops_a_hold_that_started_earlier() {
    ButtonDebouncer debouncer = releasedDebouncer();
    debouncer.update(true, 100);
    debouncer.requireRelease();
    TEST_ASSERT_FALSE(debouncer.update(true, 200));
    TEST_ASSERT_FALSE(debouncer.update(true, 5000));
    debouncer.update(false, 5100);
    debouncer.update(false, 5130);
    debouncer.update(true, 5200);
    TEST_ASSERT_TRUE(debouncer.update(true, 5230));
}

void test_debounce_survives_millis_wraparound() {
    ButtonDebouncer debouncer = releasedDebouncer();
    debouncer.update(false, UINT32_MAX - 100);
    debouncer.update(true, UINT32_MAX - 10);
    TEST_ASSERT_TRUE(debouncer.update(true, 20));
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_press_counts_once_held_for_the_debounce_time);
    RUN_TEST(test_holding_the_button_counts_as_a_single_press);
    RUN_TEST(test_a_glitch_shorter_than_debounce_is_ignored);
    RUN_TEST(test_bounce_on_release_does_not_double_the_press);
    RUN_TEST(test_two_separate_presses_count_twice);
    RUN_TEST(test_a_button_held_at_startup_needs_a_release_first);
    RUN_TEST(test_require_release_drops_a_hold_that_started_earlier);
    RUN_TEST(test_debounce_survives_millis_wraparound);
    return UNITY_END();
}
