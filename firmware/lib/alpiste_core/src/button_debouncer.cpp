#include "button_debouncer.h"

namespace alpiste {

ButtonDebouncer::ButtonDebouncer(uint32_t debounceMs) : debounceMs_(debounceMs) {}

bool ButtonDebouncer::update(bool pressed, uint32_t nowMs) {
    switch (state_) {
        case State::Released:
            if (pressed) {
                state_ = State::PressSettling;
                settleStartMs_ = nowMs;
            }
            return false;
        case State::PressSettling:
            if (!pressed) {
                state_ = State::Released;
                return false;
            }
            if (nowMs - settleStartMs_ < debounceMs_) {
                return false;
            }
            state_ = State::Held;
            return true;
        case State::Held:
            if (!pressed) {
                state_ = State::ReleaseSettling;
                settleStartMs_ = nowMs;
            }
            return false;
        case State::ReleaseSettling:
            if (pressed) {
                state_ = State::Held;
            } else if (nowMs - settleStartMs_ >= debounceMs_) {
                state_ = State::Released;
            }
            return false;
    }
    return false;
}

void ButtonDebouncer::requireRelease() {
    state_ = State::Held;
}

}  // namespace alpiste
