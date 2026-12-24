"""The command line in real processes, on a machine without a screen."""

import json
import os
import shutil
import subprocess
import sys

import pytest

pytestmark = pytest.mark.smoke

WITHOUT_WINDOWS = (
    sys.platform == "linux" and "microsoft" not in os.uname().release.lower()
)
needs_no_windows = pytest.mark.skipif(
    not WITHOUT_WINDOWS, reason="only Linux without Windows can lack a screen"
)


@pytest.fixture
def env(tmp_path):
    # Only what the child needs: pytest prints fixture values when a test fails
    names = ("PATH", "PYTHONPATH", "COVERAGE_PROCESS_START", "COVERAGE_FILE")
    kept = {k: os.environ[k] for k in names if k in os.environ}
    return {**kept, "HOME": str(tmp_path), "SCITEX_DIR": str(tmp_path / "state")}


def _run(env, *args):
    return subprocess.run(
        [sys.executable, "-m", "scitex_capture", *args],
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )


def test_help_exits_zero(env):
    # Arrange
    # Act
    result = _run(env, "--help")
    # Assert
    assert result.returncode == 0


def test_subcommand_after_options_is_not_read_as_a_message(env):
    # Arrange
    # Act
    result = _run(env, "--monitor", "0", "list-python-apis")
    # Assert
    assert "scitex_capture.snap" in result.stdout


def test_nested_subcommand_runs(env):
    # Arrange
    pytest.importorskip("mcp")
    # Act
    result = _run(env, "mcp", "list-tools", "--json")
    # Assert
    assert len(json.loads(result.stdout)["tools"]) == 12


@needs_no_windows
@pytest.mark.parametrize("flags", [[], ["-q"], ["--json"]])
def test_screenshot_without_a_screen_says_why(env, flags):
    # Arrange
    # Act
    result = _run(env, "message", *flags)
    # Assert
    assert "this machine has no screen" in result.stderr


@needs_no_windows
def test_screenshot_without_a_screen_exits_one(env):
    # Arrange
    # Act
    result = _run(env, "message")
    # Assert
    assert result.returncode == 1


@needs_no_windows
def test_list_windows_without_windows_fails_instead_of_listing_none(env):
    # Arrange
    # Act
    result = _run(env, "list-windows", "--json")
    # Assert
    assert (result.returncode, result.stdout) == (1, "")


@needs_no_windows
class TestWithVirtualScreen:
    """A real capture of an Xvfb screen; skipped where Xvfb is missing."""

    @pytest.fixture
    def screen_env(self, env):
        if shutil.which("Xvfb") is None:
            pytest.skip("Xvfb is not installed")
        read_fd, write_fd = os.pipe()
        server = subprocess.Popen(
            ["Xvfb", "-displayfd", str(write_fd), "-screen", "0", "320x240x24"],
            pass_fds=[write_fd],
            stderr=subprocess.DEVNULL,
        )
        os.close(write_fd)
        with os.fdopen(read_fd) as pipe:
            number = pipe.readline().strip()
        yield {**env, "DISPLAY": f":{number}"}
        server.terminate()
        server.wait(timeout=10)

    def test_successful_screenshot_exits_zero(self, screen_env):
        # Arrange
        # Act
        result = _run(screen_env, "message")
        # Assert
        assert result.returncode == 0

    def test_json_output_names_an_image_of_the_whole_screen(self, screen_env):
        # Arrange
        from PIL import Image

        # Act
        result = _run(screen_env, "message", "--json")
        # Assert
        assert Image.open(json.loads(result.stdout)["path"]).size == (320, 240)

    def test_unknown_monitor_is_refused(self, screen_env):
        # Arrange
        # Act
        result = _run(screen_env, "--monitor", "5")
        # Assert
        assert "Monitor 5 does not exist" in result.stderr
