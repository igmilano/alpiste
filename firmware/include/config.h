#pragma once

// Every value can be overridden from platformio.ini, for example
//   build_flags = -DHOME_BACKOFF_STEPS=40

// ---------------------------------------------------------------- Pin map
// ESP32-C3 Super Mini. GPIO2, GPIO8 and GPIO9 are strapping pins and
// GPIO18/19 carry USB, so none of them drive external hardware.

#ifndef STEPPER_IN1_PIN
#define STEPPER_IN1_PIN 5
#endif
#ifndef STEPPER_IN2_PIN
#define STEPPER_IN2_PIN 6
#endif
#ifndef STEPPER_IN3_PIN
#define STEPPER_IN3_PIN 7
#endif
#ifndef STEPPER_IN4_PIN
#define STEPPER_IN4_PIN 10
#endif

#ifndef I2C_SDA_PIN
#define I2C_SDA_PIN 20
#endif
#ifndef I2C_SCL_PIN
#define I2C_SCL_PIN 21
#endif

// Only GPIO0..GPIO5 can wake the ESP32-C3 from deep sleep.
#ifndef BUTTON_PIN
#define BUTTON_PIN 3
#endif

#ifndef LED_PIN
#define LED_PIN 8
#endif
#ifndef LED_ACTIVE_LOW
#define LED_ACTIVE_LOW 1
#endif

// ---------------------------------------------------------------- CO2

#ifndef CO2_DROP_AT_PPM
#define CO2_DROP_AT_PPM 1000
#endif
#ifndef CO2_RISE_AT_PPM
#define CO2_RISE_AT_PPM 800
#endif
#ifndef READING_INTERVAL_MINUTES
#define READING_INTERVAL_MINUTES 5
#endif

// ---------------------------------------------------------------- Mechanics

// Step counts are full steps with two coils on, the 28BYJ-48's strongest drive.
#ifndef STEPS_PER_REVOLUTION
#define STEPS_PER_REVOLUTION 2038
#endif
#ifndef TRAVEL_STEPS
#define TRAVEL_STEPS 1019
#endif
#ifndef HOME_BACKOFF_STEPS
#define HOME_BACKOFF_STEPS 160
#endif

// 1 if the bird points up when it rests next to the stop, 0 if it hangs down there.
#ifndef UP_AT_HOME_END
#define UP_AT_HOME_END 1
#endif

// Flip to 1 if homing drives the bird away from the stop instead of into it.
#ifndef AWAY_FROM_STOP_IS_FORWARD
#define AWAY_FROM_STOP_IS_FORWARD 0
#endif

// Slow enough to keep the pull-in torque needed to lift the bird past horizontal.
#ifndef MOVE_STEP_INTERVAL_US
#define MOVE_STEP_INTERVAL_US 6000
#endif
// Slower than a normal move so the motor skips steps quietly against the stop.
#ifndef HOMING_STEP_INTERVAL_US
#define HOMING_STEP_INTERVAL_US 8000
#endif

// When 1, the position is kept in flash and a cold boot only drives as far
// as needed to reach the stop, plus this margin.
#ifndef REMEMBER_POSITION_ACROSS_POWER_OFF
#define REMEMBER_POSITION_ACROSS_POWER_OFF 0
#endif
#ifndef HOMING_MARGIN_STEPS
#define HOMING_MARGIN_STEPS 128
#endif

// ---------------------------------------------------------------- Button

#ifndef PRESS_DEBOUNCE_MS
#define PRESS_DEBOUNCE_MS 30
#endif

// ---------------------------------------------------------------- Sanity checks

static_assert(CO2_RISE_AT_PPM < CO2_DROP_AT_PPM, "CO2_RISE_AT_PPM must be below CO2_DROP_AT_PPM");
static_assert(BUTTON_PIN <= 5, "BUTTON_PIN must be GPIO0..GPIO5 to wake from deep sleep");
static_assert(TRAVEL_STEPS < STEPS_PER_REVOLUTION, "the travel must stay below one revolution");
static_assert(READING_INTERVAL_MINUTES >= 1, "READING_INTERVAL_MINUTES must be at least 1");
