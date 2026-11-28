#pragma once

#include <cstdint>

namespace alpiste {

// Turns the raw button level into one event per press. A press counts once
// the button has been held for debounceMs, and the next one only after it
// has been released for debounceMs, so contact bounce never doubles a press.
class ButtonDebouncer {
public:
    explicit ButtonDebouncer(uint32_t debounceMs);

    // True exactly once per press.
    bool update(bool pressed, uint32_t nowMs);

    // Ignores the current hold, if any: the next press needs a release first.
    void requireRelease();

private:
    enum class State : uint8_t { Released, PressSettling, Held, ReleaseSettling };

    uint32_t debounceMs_;
    State state_ = State::Held;
    uint32_t settleStartMs_ = 0;
};

}  // namespace alpiste
