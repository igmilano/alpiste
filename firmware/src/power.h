#pragma once

#include <cstdint>

#include "button_debouncer.h"

enum class WakeReason : uint8_t { PowerOn, Timer, Button };

const char* wakeReasonName(WakeReason reason);

WakeReason wakeReasonAtBoot();

// Keeps counting through deep sleep, unlike millis().
uint64_t monotonicMicros();

// Deep sleeps until wakeAtUs or until the button pulls its pin low, and
// never returns. A button that is already held only gets the timer, so it
// cannot keep the board awake. Built with ALPISTE_STAY_AWAKE it polls
// instead, keeping USB alive, and returns on the timer or on a debounced press.
WakeReason sleepUntil(uint64_t wakeAtUs, uint8_t buttonPin, alpiste::ButtonDebouncer& debouncer);
