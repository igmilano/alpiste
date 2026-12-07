# Roadmap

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

## Version 2

- **Custom PCB.** One board with the ESP32-C3, LiPo charger, stepper
  driver and SCD41, instead of hobby modules joined by wires. Together
  with a smaller geared stepper and a flat battery, it should bring the
  body from Ø130 × 42 mm down to roughly 95 × 95 × 28 mm.
