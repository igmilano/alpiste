#include "power.h"

#include <Arduino.h>
#include <driver/gpio.h>
#include <esp_sleep.h>
#include <sys/time.h>

namespace {

constexpr uint64_t kMinimumSleepUs = 1000;
constexpr uint32_t kStayAwakePollMs = 10;

}  // namespace

const char* wakeReasonName(WakeReason reason) {
    switch (reason) {
        case WakeReason::PowerOn:
            return "power on";
        case WakeReason::Timer:
            return "timer";
        case WakeReason::Button:
            return "button";
    }
    return "unknown";
}

WakeReason wakeReasonAtBoot() {
    switch (esp_sleep_get_wakeup_cause()) {
        case ESP_SLEEP_WAKEUP_TIMER:
            return WakeReason::Timer;
        case ESP_SLEEP_WAKEUP_GPIO:
            return WakeReason::Button;
        default:
            return WakeReason::PowerOn;
    }
}

uint64_t monotonicMicros() {
    timeval now{};
    gettimeofday(&now, nullptr);
    return static_cast<uint64_t>(now.tv_sec) * 1000000ULL + static_cast<uint64_t>(now.tv_usec);
}

#if defined(ALPISTE_STAY_AWAKE) && ALPISTE_STAY_AWAKE

WakeReason sleepUntil(uint64_t wakeAtUs, uint8_t buttonPin, alpiste::ButtonDebouncer& debouncer) {
    while (monotonicMicros() < wakeAtUs) {
        if (debouncer.update(digitalRead(buttonPin) == LOW, millis())) {
            return WakeReason::Button;
        }
        delay(kStayAwakePollMs);
    }
    return WakeReason::Timer;
}

#else

WakeReason sleepUntil(uint64_t wakeAtUs, uint8_t buttonPin, alpiste::ButtonDebouncer&) {
    const uint64_t now = monotonicMicros();
    const uint64_t sleepUs = wakeAtUs > now + kMinimumSleepUs ? wakeAtUs - now : kMinimumSleepUs;
    esp_sleep_enable_timer_wakeup(sleepUs);
    if (digitalRead(buttonPin) == HIGH) {
        const auto pin = static_cast<gpio_num_t>(buttonPin);
        gpio_pullup_en(pin);
        gpio_pulldown_dis(pin);
        esp_deep_sleep_enable_gpio_wakeup(1ULL << buttonPin, ESP_GPIO_WAKEUP_GPIO_LOW);
    }
    Serial.flush();
    esp_deep_sleep_start();
    return WakeReason::Timer;
}

#endif
