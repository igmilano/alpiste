# Firmware design

## Layers

```
src/main.cpp            wake cycle: read the button, take a reading, sleep
src/power.*             wake reason, monotonic time, deep sleep
src/board/*             Arduino adapters: ULN2003 coils, SCD41 over I2C,
                        NVS position store, status LED
lib/alpiste_core/       hardware-independent logic, built for the host too
  air_quality           hysteresis decision (Pose::Up / Pose::Down)
  travel                positions, homing plan
  coil_sequence         full-step coil sequence, two coils on
  bird_axis             step counting, homing, coil release after each move
  button_debouncer      one event per press, with debounce
  scd41_protocol        command codes, CRC-8, measurement decoding
  fault                 sensor failure to LED blink code
  bird_controller       ties the above together
  ports.h               interfaces the adapters implement
```

Everything in `lib/alpiste_core` depends only on the C++17 standard library
and the interfaces in `ports.h` (`StepperCoils`, `Clock`, `Co2Sensor`,
`PositionStore`). The `native` PlatformIO environment
compiles it on the host and runs the Unity suites in `test/` against fakes,
including a fake motor that models the printed stop and skipped steps.

## Wake cycle

The board spends almost all of its time in deep sleep. Each wake runs one
short cycle and goes back to sleep:

1. **Power-on** (slide switch, reset): home the bird, raise it, take a
   reading right away.
2. **Timer wake**: restore the bird's position and pose from RTC memory and
   take a reading.
3. **Button wake**: the wake itself counts as one press. If a reading is
   due, take it first, then flip the bird to its other pose, so the reading
   cannot undo the press.

Each cycle ends by blinking the fault code (if any), saving the state to RTC
memory and arming two wake sources: the timer for the next reading and the
button pin going low. Before arming them it waits for the button to stay
released for `PRESS_DEBOUNCE_MS`, so a release bounce cannot wake the board
again. If the button is still held after two seconds (a stuck button), only
the timer is armed, so a stuck button cannot keep the board awake. The awake build polls the button through the same debouncer instead
of sleeping, and drops any press that began while the bird was moving or the
sensor was measuring.

## Button and CO2

A press flips the pose and marks it as set by the button. The next good
reading clears that mark and applies the hysteresis decision from the
current pose, so a reading between the thresholds keeps the pose the button
chose. A failed reading normally raises the bird, but while the mark is set
it leaves the pose alone, so with a missing sensor the button pose stays
until the next press. The mark lives in RTC memory with the rest of the
state and is cleared on power-on.

RTC memory survives deep sleep but not a power cut, which is why every
power-on homes. With `REMEMBER_POSITION_ACROSS_POWER_OFF` set, the position
is also written to NVS after each move and erased before the next one starts.
A cold boot then only needs to drive `position + HOME_BACKOFF_STEPS +
HOMING_MARGIN_STEPS` toward the stop instead of a full revolution, and a
power cut in the middle of a move falls back to the full revolution.

## Positions and homing

Positions are counted in full steps from the home end of the travel, which
sits `HOME_BACKOFF_STEPS` away from the printed stop, and grow away from it.
Every target is clamped to `[0, TRAVEL_STEPS]`, so the bird never turns past
the stop or through a full circle.

Homing drives `STEPS_PER_REVOLUTION` steps toward the stop at the slower
homing speed. Wherever the bird started, the tab reaches the stop within one
revolution, and the remaining steps are skipped by the motor. The firmware
then backs off and calls that position zero.

The last energized coil phase is saved next to the position. Starting the
next move from that same phase means the first step neither jumps nor slips.

## First assembly

1. Build and flash the `esp32c3_dev` environment and open the serial
   monitor.
2. Power on. The bird should turn toward the stop, buzz briefly against it
   and back off. If it turns away from the stop instead, flip
   `AWAY_FROM_STOP_IS_FORWARD`.
3. If the bird is not exactly at the end of its travel after backing off,
   adjust `HOME_BACKOFF_STEPS`.
4. Press the button to drop the bird and again to raise it. If it points
   down when it should be up, flip `UP_AT_HOME_END`.
5. If the far end over- or undershoots, adjust `TRAVEL_STEPS`.
6. Build and flash the release `esp32c3` environment.

## Power notes

- The coils are released after every move. An energized 28BYJ-48 draws
  around 200 mA, by far the largest load in the system.
- The SCD41 stays idle between single-shot measurements. Each measurement
  takes 5 s, during which the ESP32-C3 waits awake.
- Many Super Mini boards have an always-on power LED. Removing it extends
  battery life noticeably.
