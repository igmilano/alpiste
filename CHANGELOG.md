# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- The bird rises again at 950 ppm instead of 800 ppm.

### Removed

- The roadmap in `docs/roadmap.md`.

## [0.1.0] - 2026-12-07

### Added

- Firmware for the ESP32-C3 Super Mini: SCD41 single-shot readings, CO2
  hysteresis, 28BYJ-48 stepper control with homing against a printed stop,
  deep sleep between readings and button wake.
- Button toggle: each press moves the bird to its other pose. The next
  scheduled reading applies the CO2 decision again; with a failing sensor
  the button pose stays until the next press.
- LED blink codes for sensor failures.
- Optional position memory across power-off.
- Host-side unit tests for the hardware-independent logic.
- CI workflow that builds the firmware and runs the tests.
- Enclosure adapted from BirDIY by jaycapy, released under CC BY-SA 4.0.
  The base meshes the case scripts start from ship in `case/meshes/`.
- Illustrated wiring diagram in `docs/img/wiring.svg`.
- Renders of the wall and desk versions in the README.

### Changed

- Shorter README. Settings and build environments moved to
  `docs/settings.md`, the roadmap to `docs/roadmap.md`, pin notes and the
  project layout to `docs/firmware.md`.

[Unreleased]: https://github.com/igmilano/alpiste/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/igmilano/alpiste/releases/tag/v0.1.0
