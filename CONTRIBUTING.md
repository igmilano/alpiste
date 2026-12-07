# Contributing

Thanks for your interest in alpiste. Bug reports, ideas and pull requests are
welcome.

## Reporting issues

Use the issue templates. For bugs, include the firmware version or commit,
your hardware (board, sensor, battery wiring) and the serial log if you have
one.

## Development setup

1. Install [PlatformIO Core](https://docs.platformio.org/page/core/installation.html).
2. Clone the repository, build the firmware and run the tests:

   ```sh
   git clone https://github.com/igmilano/alpiste.git
   cd alpiste/firmware
   pio run -e esp32c3
   pio test -e native
   ```

The `esp32c3_dev` environment keeps the board awake so the serial log and
uploads keep working while you iterate.

## Pull requests

- Keep each pull request focused on one change.
- Put logic that does not need hardware in `firmware/lib/alpiste_core` and
  cover it with a test in `firmware/test`.
- Keep pin numbers and tunable values in `firmware/include/config.h`.
- Make sure `pio run -e esp32c3` builds without warnings and
  `pio test -e native` passes. CI runs both.
- Add a line to the `Unreleased` section of `CHANGELOG.md`.

## Code style

- C++17, 4-space indentation, see `.editorconfig`.
- Clear names over comments. Comment only to explain a non-obvious reason.
- English everywhere: code, comments and docs.

## Hardware contributions

Changes to the enclosure in `case/` are licensed under CC BY-SA 4.0, see
`case/LICENSE`. By contributing them you agree to that license.
