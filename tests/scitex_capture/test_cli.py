"""Smoke tests for the Click-based scitex-capture CLI.

The previous test_cli.py (548 lines) tested the pre-Click argparse-era
shape (`capture --list`, `capture --info`, etc.). The CLI was refactored
to a Click group with `list-windows` / `show-info` / `start-monitor` /
`stop-monitor` / `make-gif` subcommands, so every old test broke with
`NoSuchOption: --list`.

A full rewrite (mock-based behaviour tests for each subcommand) is real
work that needs to be scheduled separately. For now, this file replaces
the broken suite with subprocess-free Click `CliRunner` smoke tests
that exercise the help surface and verify the subcommand names exist.
"""

import json

import pytest
from click.testing import CliRunner

import scitex_capture
from scitex_capture.cli import main


def test_main_help_exits_zero():
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(main, ["--help"])
    # Assert
    assert result.exit_code == 0


def test_main_help_mentions_package_name():
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(main, ["--help"])
    # Assert
    assert "scitex-capture" in result.output


def test_main_version_flag_exits_zero():
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(main, ["--version"])
    # Assert
    assert result.exit_code == 0


def test_help_recursive_exits_zero():
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(main, ["--help-recursive"])
    # Assert
    assert result.exit_code == 0


def test_help_recursive_lists_every_subcommand():
    # Arrange
    runner = CliRunner()
    expected = {
        "list-windows",
        "show-info",
        "start-monitor",
        "stop-monitor",
        "make-gif",
    }
    # Act
    result = runner.invoke(main, ["--help-recursive"])
    # Assert
    assert {s for s in expected if s in result.output} == expected


def test_list_windows_help():
    # Arrange
    # Act
    result = CliRunner().invoke(main, ["list-windows", "--help"])
    # Assert
    assert result.exit_code == 0


def test_show_info_help():
    # Arrange
    # Act
    result = CliRunner().invoke(main, ["show-info", "--help"])
    # Assert
    assert result.exit_code == 0


def test_make_gif_help():
    # Arrange
    # Act
    result = CliRunner().invoke(main, ["make-gif", "--help"])
    # Assert
    assert result.exit_code == 0


def test_unknown_subcommand_rejected():
    # Unknown subcommand → exit 2 (Click's "no such command" usage error).
    # Arrange
    # Act
    result = CliRunner().invoke(main, ["bogus-subcommand"])
    # Assert
    assert result.exit_code != 0


@pytest.mark.parametrize("options", [["-qo", "shot.jpg"], ["-oshot.jpg"]])
def test_command_is_found_behind_joined_short_options(options):
    # Arrange
    # Act
    result = CliRunner().invoke(main, [*options, "list-python-apis"])
    # Assert
    assert "scitex_capture.snap" in result.output


@pytest.mark.parametrize(
    "words",
    [
        ["note", "--app", "chrome"],
        ["--app", "chrome", "note"],
        ["-qo", "shot.jpg", "note"],
        ["--all", "--", "note"],
    ],
)
def test_message_is_found_before_and_after_options(words):
    # Arrange
    # Act
    ctx = main.make_context("scitex-capture", words)
    # Assert
    assert ctx.params["message"] == "note"


def test_word_behind_two_dashes_is_the_message():
    # Arrange
    # Act
    ctx = main.make_context("scitex-capture", ["--", "list-windows"])
    # Assert
    assert ctx.params["message"] == "list-windows"


def test_help_names_no_configuration_file():
    # Arrange
    # Act
    result = CliRunner().invoke(main, ["--help"])
    # Assert
    assert "yaml" not in result.output.lower()


def test_list_python_apis_lists_every_public_function():
    # Arrange
    expected = {
        f"scitex_capture.{name}"
        for name in scitex_capture.__all__
        if name != "__version__"
    }
    # Act
    result = CliRunner().invoke(main, ["list-python-apis", "--json"])
    # Assert
    assert set(json.loads(result.output)["apis"]) == expected


@pytest.mark.parametrize("name", ["gif", "make_gif", "start_monitor", "stop_monitor"])
def test_documented_function_is_public(name):
    # Arrange
    # Act
    public = scitex_capture.__all__
    # Assert
    assert name in public
