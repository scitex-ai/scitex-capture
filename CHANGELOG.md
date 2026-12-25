# Changelog

All notable changes to `scitex-capture` are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.6] - 2026-12-25

0.1.5 was tagged but never published.

### Fixed

- Command line: subcommands run again. Every subcommand name was read as the
  screenshot message, so `scitex-capture mcp start` failed and
  `scitex-capture list-windows` took a screenshot. Options may now stand
  before or after the message.
- Command line: a successful screenshot exits 0 (it exited 1) and `--json`
  prints only JSON on standard output.
- MCP server: it starts without `scitex-dev`, which it imported without
  declaring; standard output carries only protocol messages (`mcp start`
  printed a setup text there first); screenshot resources can be read; the
  server reports the package version.
- `mcp` is limited to `>=1.10,<2`: version 2 renamed `Tool.inputSchema`, and
  versions before 1.10 garble the tool results.
- `mcp list-tools` prints the 12 real tools instead of three fixed names.
- Screen capture outside Windows honours `monitor_id` and `all`, and refuses a
  monitor that does not exist. It always captured the first one.
- Failures say why, also with `verbose=False`: no display, no PowerShell,
  unknown monitor. `list-windows`, `show-info` and the matching MCP tools
  report an error where they reported zero windows.
- `stop-monitor` stops a `start-monitor` that runs in another terminal. It
  stopped nothing and said that it had.
- Command line: a command is also found behind joined short options with a
  value, such as `-qo shot.jpg list-windows`.
- `list-python-apis` lists all public functions; it named five. `gif`,
  `make_gif`, `start_monitor` and `stop_monitor` are in `__all__`.
- The help no longer names configuration files, which were never read.
- `create_gif_handler` writes a GIF of given images to `runtime/gifs/` like
  every other GIF, not among the screenshots.

### Changed

- Progress and errors go to standard error through `scitex-logging` (new
  dependency) instead of `print`.
- CI installs one fixed set of extras and stops if that fails.

## [0.1.4] - 2026-05-26

- De-mock entire test suite: replace all unittest.mock/patch with real
  collaborators (hand-rolled worker subclasses, tmp_path fixtures, real
  subprocesses for PIL-absence and failure paths).
- Test quality: enforce AAA markers, descriptive test names, one-assert
  per test across all test files.
- All 252 tests pass with zero mocks.

## [0.1.3] - 2026-05-15

- Initial public release.
- Fix: route every write under `$SCITEX_DIR/capture/runtime/<category>/`.

## [0.1.2]

- Initial CHANGELOG entry — see git log for prior history.
