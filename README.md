# alpiste

A friendly little air quality monitor for your wall. A bird that stands up
while the air is fresh and drops when the room needs opening a window.

[![firmware](https://github.com/igmilano/alpiste/actions/workflows/firmware.yml/badge.svg)](https://github.com/igmilano/alpiste/actions/workflows/firmware.yml)
[![Firmware: MIT](https://img.shields.io/badge/firmware-MIT-blue)](LICENSE)
[![Case: CC BY-SA 4.0](https://img.shields.io/badge/case-CC_BY--SA_4.0-lightgrey)](case/LICENSE)

<p align="center">
  <img src="docs/img/alpiste_up_down.jpg" width="720" alt="Two renders of alpiste on a wall. Left: the bird sits upright on its disc, the air is fresh. Right: the bird hangs upside down below the disc, the air is stale.">
  <br>
  <em>Fresh air, bird up. Over 1000 ppm of CO2, bird down.</em>
</p>

## Why

To keep an eye on the air you breathe without adding another screen to
your day.

- **No app, no wifi, no account.** It works fully offline. Nothing to pair,
  nothing to update, nothing leaves the room.
- **A real CO2 sensor.** The Sensirion SCD41 measures CO2 directly
  (photoacoustic NDIR), not an "eCO2" guess from a VOC sensor.
- **Open and printable.** Firmware with host-side unit tests, a case that
  prints on any FDM printer, for the wall or the desk.

## How it works

Every 5 minutes an ESP32-C3 wakes up, reads CO2 from an SCD41 and goes back
to sleep. Over 1000 ppm, a small stepper turns the bird upside down; once
the air is fresh again, it turns it back up.

Between readings everything sleeps, so a 2000 mAh LiPo lasts about 4
months. Recharge over USB.

If the sensor fails, the bird stays up and the onboard LED blinks a code on
every wake:

| Blinks | Meaning |
| --- | --- |
| 2 | Sensor does not answer on I2C (missing or miswired) |
| 3 | Sensor data failed its CRC check |
| 4 | Sensor never reported data ready |
| 5 | Sensor reported an invalid measurement |

## Gallery

<table>
  <tr>
    <td><img src="docs/img/wall.jpg" alt="alpiste on a warm plaster wall next to a shelf with a succulent, bird down because the air is stale."></td>
    <td><img src="docs/img/desk_stand.jpg" alt="alpiste on its printed desk stand, bird up, on a wooden table."></td>
    <td><img src="docs/img/inside.jpg" alt="The open back of the disc: the stepper motor in the center, the ESP32-C3, SCD41, ULN2003, LiPo and TP4056 packed around it."></td>
  </tr>
  <tr>
    <td align="center"><em>On the wall</em></td>
    <td align="center"><em>Desk stand</em></td>
    <td align="center"><em>Inside the disc</em></td>
  </tr>
</table>

## Wiring

<p align="center">
  <img src="docs/img/wiring.svg" alt="Wiring diagram. LiPo to TP4056 B+ and B-. TP4056 OUT+ through the slide switch to the ESP32-C3 5V pin, OUT- to GND. ESP32-C3 GPIO5, 6, 7 and 10 to ULN2003 IN1 to IN4, 5V and GND to the ULN2003 power pins, the 28BYJ-48 plugged into the ULN2003. 3V3, GND, GPIO20 (SDA) and GPIO21 (SCL) to the SCD41. GPIO3 and GND to the push button.">
</p>

The switch sits after the charger, so the cell still charges with the power
off. Why each pin: [docs/firmware.md](docs/firmware.md#pins).

## Bill of materials

| Qty | Part | Notes |
| --- | --- | --- |
| 1 | ESP32-C3 Super Mini | Native USB, onboard LED on GPIO8 |
| 1 | 28BYJ-48 stepper motor, 5 V | With its ULN2003 driver board |
| 1 | Sensirion SCD41 breakout | I2C, 3.3 V |
| 1 | LiPo cell 103450, about 2000 mAh | Prefer a cell with a protection circuit |
| 1 | TP4056 charger module | The variant with battery protection |
| 1 | SS12D00 slide switch | Cuts power completely |
| 1 | Tactile push button | Flips the bird, for testing |
| | Wire, screws, heat-set inserts | To taste |

## Build it

1. **Print** the parts in [`case/build/stl/`](case/build/stl/): the disc,
   the bird (body, two wings, wing pin), the motor coupler and the button
   cap, plus either the wall plate (`wall_plate.stl`) or the desk stand
   (`stand.stl`).
2. **Remove the power LED** of the Super Mini (desolder the LED or its
   resistor). It is always on and would cut battery life to about 1.5
   months.
3. **Wire** it as in the diagram above.
4. **Flash** with [PlatformIO](https://platformio.org/):

   ```sh
   cd firmware
   pio test -e native               # unit tests on your computer
   pio run -e esp32c3 -t upload     # flash over USB
   ```

On first assembly, flash `esp32c3_dev` and follow the
[tuning steps](docs/firmware.md#first-assembly). Every setting is listed in
[docs/settings.md](docs/settings.md).

## License

The firmware and electronics are released under the [MIT License](LICENSE).
The printable case is adapted from
[BirDIY by jaycapy](https://www.thingiverse.com/thing:7398266) and released
under [CC BY-SA 4.0](case/LICENSE).
