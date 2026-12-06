# alpiste

A battery-powered CO2 monitor with a mechanical display. A small 3D-printed
bird sits on a wall disc. When the indoor CO2 level gets high, the bird drops
down to tell you it is time to open a window. When the air is good again, it
rises back up.

![alpiste render](<render-placeholder>)

> Photo or render coming soon.

## How it works

- A Sensirion SCD41 measures CO2 once every few minutes in single-shot mode.
- An ESP32-C3 decides the bird's pose with hysteresis: it drops at or above
  1000 ppm and rises at or below 800 ppm, so a reading that hovers around a
  threshold does not make it flap.
- A 28BYJ-48 geared stepper turns the bird through 180 degrees. There is no
  endstop sensor: on every power-on the firmware drives the bird into a
  printed stop on purpose, lets the motor skip a few steps, and backs off a
  fixed distance. From then on it counts steps.
- Between readings the board sleeps in deep sleep with the motor coils off.
  A push button wakes it up and flips the bird to its other pose.
- If the sensor is missing or fails, the bird stays up and the onboard LED
  blinks an error code. The firmware keeps retrying on every cycle and never
  reboots on its own.

### Button

The button is a toggle. Each press moves the bird to the other end of its
travel: if it is up, it drops; if it is down, it rises. How long you hold it
does not matter.

- A press made while the bird is moving (or while the sensor is measuring)
  is ignored.
- The pose you set stays until the next scheduled reading, which applies the
  CO2 decision again with the usual hysteresis. A reading between the two
  thresholds keeps the pose you chose.
- If the sensor is missing or failing, the pose you set stays until you press
  again.
- Re-homing happens on every power-on. Flip the slide switch off and on to
  re-home.

### LED error codes

The code repeats on every wake (every reading and every button press) until
a reading succeeds.

| Blinks | Meaning |
| --- | --- |
| 2 | Sensor does not answer on I2C (missing or miswired) |
| 3 | Sensor data failed its CRC check |
| 4 | Sensor never reported data ready |
| 5 | Sensor reported an invalid measurement |

## Bill of materials

| Qty | Part | Notes |
| --- | --- | --- |
| 1 | ESP32-C3 Super Mini | Native USB, onboard LED on GPIO8 |
| 1 | 28BYJ-48 stepper motor, 5 V | About 2038 full steps per output revolution |
| 1 | ULN2003 driver board | Usually sold together with the motor |
| 1 | Sensirion SCD41 breakout | I2C, 3.3 V |
| 1 | LiPo cell 103450, about 2000 mAh | Prefer a cell with a protection circuit |
| 1 | TP4056 charger module | The variant with battery protection is recommended |
| 1 | Slide switch | Cuts power completely |
| 1 | Tactile push button | |
| | Printed parts | See [`case/`](case/) |
| | Wire, screws, heat-set inserts | To taste |

## Wiring

All pins are defined in [`firmware/include/config.h`](firmware/include/config.h).
The strapping pins (GPIO2, GPIO8, GPIO9) and the USB pins (GPIO18, GPIO19)
are left free of external hardware.

| ESP32-C3 pin | Connects to | Why this pin |
| --- | --- | --- |
| GPIO5 | ULN2003 IN1 | Plain GPIO |
| GPIO6 | ULN2003 IN2 | Plain GPIO |
| GPIO7 | ULN2003 IN3 | Plain GPIO |
| GPIO10 | ULN2003 IN4 | Plain GPIO |
| GPIO20 | SCD41 SDA | Any pin works for I2C; these two are otherwise unused |
| GPIO21 | SCD41 SCL | The ROM boot log toggles this pin, which a motor input would turn into a twitch on every wake, while I2C ignores it |
| GPIO3 | Push button to GND | Internal pull-up. Only GPIO0 to GPIO5 can wake the chip from deep sleep |
| GPIO8 | Onboard LED | Already on the board, active low |
| 3V3 | SCD41 VDD | |
| 5V | Switched battery positive | Through the TP4056 output and the slide switch |
| GND | Common ground | Battery, ULN2003, SCD41, button |

Power path:

```
LiPo -> TP4056 (B+/B-) -> OUT+ -> slide switch -> ESP32-C3 5V pin and ULN2003 VCC
                          OUT- ---------------------> GND
```

## Build and flash

The firmware uses [PlatformIO](https://platformio.org/) with the
arduino-esp32 framework.

```sh
cd firmware
pio run -e esp32c3                 # build
pio run -e esp32c3 -t upload       # flash over USB
pio device monitor                 # serial log
pio test -e native                 # unit tests on your computer
```

Environments:

| Environment | Purpose |
| --- | --- |
| `esp32c3` | Release firmware with deep sleep |
| `esp32c3_dev` | Stays awake between readings, so the USB serial port and uploads keep working |
| `native` | Host-side unit tests (Unity) |

While the release firmware sleeps, the USB port disappears. To flash it
again, hold the BOOT button, tap RESET, release BOOT, then upload.

## Configuration

Every setting lives in [`firmware/include/config.h`](firmware/include/config.h)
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
| `CO2_RISE_AT_PPM` | 800 | Rise at or below this level |
| `READING_INTERVAL_MINUTES` | 5 | Time between readings |
| `HOME_BACKOFF_STEPS` | 17 | Steps to back off from the stop after homing |
| `TRAVEL_STEPS` | 1019 | Steps from one end of the travel to the other (180 degrees) |
| `UP_AT_HOME_END` | 1 | 1 if the bird points up when it rests by the stop |
| `AWAY_FROM_STOP_IS_FORWARD` | 0 | Flip if homing turns away from the stop |
| `MOVE_STEP_INTERVAL_US` | 6000 | Time per step during normal moves |
| `HOMING_STEP_INTERVAL_US` | 8000 | Time per step while homing |
| `REMEMBER_POSITION_ACROSS_POWER_OFF` | 0 | Keep the position in flash to shorten homing after power-on |
| `PRESS_DEBOUNCE_MS` | 30 | How long the button level must be stable to count |

See [`docs/firmware.md`](docs/firmware.md) for the first-assembly tuning
procedure and the firmware design.

## Project layout

```
alpiste/
├── firmware/            PlatformIO project
│   ├── include/         config.h: pin map and settings
│   ├── lib/alpiste_core Hardware-independent logic, unit-tested on the host
│   ├── src/             Entry point, sleep handling, hardware adapters
│   └── test/            Unity test suites for the native environment
├── case/                Blender scripts that model the enclosure, and their outputs
│   └── meshes/          Base meshes the scripts start from, adapted from BirDIY
├── tools/               Helper scripts for the case
├── docs/                Firmware design notes
└── .github/             CI workflow and issue templates
```

## Roadmap

- **Adaptive reading interval.** Read every 10 minutes while the air is
  good and every 2 minutes while it is bad, instead of a fixed 5 minutes.
  It saves battery in the common case and reacts faster when it matters.
- **Narrower hysteresis.** Rise at or below 950 ppm instead of 800 ppm, so
  the bird comes back up sooner in rooms that hover around 900 ppm.
- **Remove the Super Mini power LED.** It is wired straight to 3.3 V, so
  firmware cannot turn it off, and at about 1 mA it is the largest drain
  while the board sleeps. Desolder the LED or its resistor; on a 2000 mAh
  cell this alone takes battery life from about 1.5 to about 4 months.
- **Low-battery warning.** Wire a 1 MΩ + 1 MΩ divider from the cell to
  GPIO4 (ADC1) with 100 nF to GND, which leaks about 2 µA. Below about
  3.3 V the good-air pose becomes horizontal instead of up, a pose that
  only means "charge me". Bad air still drops the bird, so it keeps
  working as a CO2 monitor. The onboard LED is hidden inside the case, so
  the bird itself has to carry the warning.

### Version 2

- **Custom PCB.** One board with the ESP32-C3, LiPo charger, stepper
  driver and SCD41, instead of hobby modules joined by wires. Together
  with a smaller geared stepper and a flat battery, it should bring the
  body from Ø130 × 42 mm down to roughly 95 × 95 × 28 mm.

## License

alpiste has two licenses, one for the software and one for the printable
hardware:

- **Firmware and electronics** (everything outside `case/`) are original
  work, released under the [MIT License](LICENSE).
- **Printable hardware** in [`case/`](case/), including the base meshes in
  [`case/meshes/`](case/meshes/), is adapted from
  [BirDIY by jaycapy](https://www.thingiverse.com/thing:7398266), which is
  licensed under Creative Commons Attribution-ShareAlike. As required by
  that license, the alpiste enclosure is released under
  [CC BY-SA 4.0](case/LICENSE). If you share or modify the enclosure, you
  must give credit and release your version under the same license.

## Credits

- alpiste is the author's own version of
  [BirDIY by jaycapy](https://www.thingiverse.com/thing:7398266). The
  printable parts are adapted from that design and released under
  CC BY-SA 4.0. Changes from BirDIY: a thinner front, an interior
  redesigned for the alpiste electronics, a mechanical stop, a dovetail
  wall mount, a desk stand and a wing pin.
- The firmware and electronics are original work, released under the MIT
  License.
