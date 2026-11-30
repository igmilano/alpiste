#include <Arduino.h>
#include <Wire.h>
#include <esp_attr.h>

#include "bird_axis.h"
#include "bird_controller.h"
#include "board/arduino_clock.h"
#include "board/nvs_position_store.h"
#include "board/scd41_sensor.h"
#include "board/status_led.h"
#include "board/uln2003_coils.h"
#include "button_debouncer.h"
#include "config.h"
#include "power.h"

namespace {

using alpiste::BirdAxis;
using alpiste::BirdController;
using alpiste::BirdState;
using alpiste::Co2Reading;
using alpiste::Pose;
using alpiste::SensorStatus;

constexpr uint32_t kRetainedMagic = 0xB12D5EED;
constexpr uint64_t kReadingIntervalUs = READING_INTERVAL_MINUTES * 60ULL * 1000000ULL;
constexpr uint32_t kReleaseBeforeSleepMs = 2000;
constexpr uint32_t kButtonPollMs = 5;
constexpr uint32_t kSerialWaitMs = 2000;

constexpr alpiste::AxisConfig kAxisConfig{
    AWAY_FROM_STOP_IS_FORWARD != 0,
    MOVE_STEP_INTERVAL_US,
    HOMING_STEP_INTERVAL_US,
};

constexpr alpiste::ControllerConfig kControllerConfig{
    alpiste::Co2Thresholds{CO2_DROP_AT_PPM, CO2_RISE_AT_PPM},
    alpiste::TravelGeometry{TRAVEL_STEPS, UP_AT_HOME_END ? Pose::Up : Pose::Down},
    alpiste::HomingConfig{STEPS_PER_REVOLUTION, HOME_BACKOFF_STEPS, HOMING_MARGIN_STEPS},
    REMEMBER_POSITION_ACROSS_POWER_OFF != 0,
};

struct RetainedState {
    uint32_t magic;
    BirdState bird;
    uint64_t nextReadingAtUs;
};

RTC_DATA_ATTR RetainedState retained;

ArduinoClock systemClock;
Uln2003Coils coils({STEPPER_IN1_PIN, STEPPER_IN2_PIN, STEPPER_IN3_PIN, STEPPER_IN4_PIN});
StatusLed led(LED_PIN, LED_ACTIVE_LOW != 0);
Scd41Sensor sensor(Wire, systemClock);
NvsPositionStore positionStore;
BirdAxis axis(coils, systemClock, kAxisConfig);
BirdController controller(axis, positionStore, kControllerConfig);
alpiste::ButtonDebouncer debouncer(PRESS_DEBOUNCE_MS);

bool buttonPressed() {
    return digitalRead(BUTTON_PIN) == LOW;
}

void logBird(const char* cause) {
    const BirdState state = controller.state();
    Serial.printf("[alpiste] %s: bird %s at step %ld\n", cause, alpiste::poseName(state.pose),
                  static_cast<long>(state.axis.position));
}

void takeReading() {
    retained.nextReadingAtUs = monotonicMicros() + kReadingIntervalUs;
    const Co2Reading reading = sensor.measure();
    if (reading.status == SensorStatus::Ok) {
        Serial.printf("[alpiste] co2 %u ppm, %.1f C, %.0f %%RH\n", reading.co2Ppm, reading.temperatureC,
                      reading.humidityPercent);
    }
    controller.handleReading(reading);
    const alpiste::Fault fault = controller.state().fault;
    if (fault != alpiste::Fault::None) {
        Serial.printf("[alpiste] reading failed: %s\n", alpiste::faultName(fault));
    }
    logBird("reading");
}

void handleWake(WakeReason reason) {
    Serial.printf("[alpiste] wake: %s\n", wakeReasonName(reason));
    // A due reading goes first so its CO2 decision cannot undo the button's flip.
    if (reason != WakeReason::Button || monotonicMicros() >= retained.nextReadingAtUs) {
        takeReading();
    }
    if (reason == WakeReason::Button) {
        controller.togglePose();
        logBird("button");
    }
    retained.magic = kRetainedMagic;
    retained.bird = controller.state();
    led.blink(alpiste::blinkCount(retained.bird.fault));
    // Presses made while the bird was moving or the sensor was measuring are dropped.
    debouncer.requireRelease();
}

// Arming the GPIO wakeup during a release bounce would wake the board right back up.
void waitForButtonRelease() {
    const uint32_t start = millis();
    uint32_t releasedSince = start;
    while (millis() - start < kReleaseBeforeSleepMs) {
        const uint32_t now = millis();
        if (buttonPressed()) {
            releasedSince = now;
        } else if (now - releasedSince >= PRESS_DEBOUNCE_MS) {
            return;
        }
        delay(kButtonPollMs);
    }
}

}  // namespace

void setup() {
    Serial.begin(115200);
#if defined(ALPISTE_STAY_AWAKE) && ALPISTE_STAY_AWAKE
    while (!Serial && millis() < kSerialWaitMs) {
        delay(10);
    }
#endif
    pinMode(BUTTON_PIN, INPUT_PULLUP);
    led.begin();
    coils.begin();

    WakeReason reason = wakeReasonAtBoot();
    if (reason != WakeReason::PowerOn && retained.magic != kRetainedMagic) {
        reason = WakeReason::PowerOn;
    }

    sensor.begin(I2C_SDA_PIN, I2C_SCL_PIN, reason == WakeReason::PowerOn);
    if (reason == WakeReason::PowerOn) {
        Serial.println("[alpiste] homing");
        controller.startCold();
    } else {
        controller.resume(retained.bird);
    }
    handleWake(reason);
}

void loop() {
    waitForButtonRelease();
    handleWake(sleepUntil(retained.nextReadingAtUs, BUTTON_PIN, debouncer));
}
