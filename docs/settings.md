# Settings and build environments

## Build environments

| Environment | Purpose |
| --- | --- |
| `esp32c3` | Release firmware with deep sleep |
| `esp32c3_dev` | Stays awake between readings, so the USB serial port and uploads keep working |
| `native` | Host-side unit tests (Unity) |

```sh
cd firmware
pio run -e esp32c3                 # build
pio run -e esp32c3 -t upload       # flash over USB
pio device monitor                 # serial log
pio test -e native                 # unit tests on your computer
```

While the release firmware sleeps, the USB port disappears. To flash it
again, hold the BOOT button, tap RESET, release BOOT, then upload.

## Settings

Every setting lives in [`firmware/include/config.h`](../firmware/include/config.h)
and can also be overridden from `platformio.ini` without touching the code:

```ini
[env:esp32c3]
build_flags =
    ${env.build_flags}
    -DARDUINO_USB_MODE=1
    -DARDUINO_USB_CDC_ON_BOOT=1
    -DHOME_BACKOFF_STEPS=40
    -DUP_AT_HOME_END=0
```

| Setting | Default | Meaning |
| --- | --- | --- |
| `CO2_DROP_AT_PPM` | 1000 | Drop at or above this level |
| `CO2_RISE_AT_PPM` | 950 | Rise at or below this level |
| `READING_INTERVAL_MINUTES` | 5 | Time between readings |
| `HOME_BACKOFF_STEPS` | 160 | Steps to back off from the stop after homing |
| `TRAVEL_STEPS` | 1019 | Steps from one end of the travel to the other (180 degrees) |
| `UP_AT_HOME_END` | 1 | 1 if the bird points up when it rests by the stop |
| `AWAY_FROM_STOP_IS_FORWARD` | 0 | Flip if homing turns away from the stop |
| `MOVE_STEP_INTERVAL_US` | 6000 | Time per step during normal moves |
| `HOMING_STEP_INTERVAL_US` | 8000 | Time per step while homing |
| `REMEMBER_POSITION_ACROSS_POWER_OFF` | 0 | Keep the position in flash to shorten homing after power-on |
| `PRESS_DEBOUNCE_MS` | 30 | How long the button level must be stable to count |

The pin map lives in the same file. See [Pins](firmware.md#pins) for why
each pin was chosen, and [First assembly](firmware.md#first-assembly) for
the order in which to tune the mechanical settings.
