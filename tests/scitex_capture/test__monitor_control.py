"""Tests for stopping a monitor of another process."""

import os
import subprocess
import sys
import time

import pytest

from scitex_capture._monitor_control import (
    RunningMonitor,
    running_monitors,
    stop_running_monitors,
)


@pytest.fixture
def scitex_dir(tmp_path):
    """An empty $SCITEX_DIR for this process and its children."""
    before = os.environ.get("SCITEX_DIR")
    os.environ["SCITEX_DIR"] = str(tmp_path)
    yield tmp_path
    if before is None:
        del os.environ["SCITEX_DIR"]
    else:
        os.environ["SCITEX_DIR"] = before


@pytest.fixture
def monitor_process(scitex_dir):
    """A real ``start-monitor``, handed over when it can be stopped."""
    process = subprocess.Popen(
        [sys.executable, "-m", "scitex_capture"]
        + ["start-monitor", "--interval", "60", "--quiet", "--yes"],
        stdout=subprocess.PIPE,
        text=True,
    )
    deadline = time.monotonic() + 30
    while not running_monitors() and time.monotonic() < deadline:
        time.sleep(0.05)
    yield process
    process.kill()
    process.communicate()


def _stop_monitor_command():
    return subprocess.run(
        [sys.executable, "-m", "scitex_capture", "stop-monitor", "--yes"],
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_stop_monitor_ends_the_monitor_of_another_process(monitor_process):
    # Arrange
    _stop_monitor_command()
    # Act
    code = monitor_process.wait(timeout=30)
    # Assert
    assert code == 0


def test_stop_monitor_names_the_monitor_that_it_stopped(monitor_process):
    # Arrange
    expected = f"-{monitor_process.pid}\n"
    # Act
    result = _stop_monitor_command()
    # Assert
    assert result.stdout.endswith(expected)


def test_stop_monitor_says_when_none_is_running(scitex_dir):
    # Arrange
    expected = "No monitor is running.\n"
    # Act
    result = _stop_monitor_command()
    # Assert
    assert result.stdout == expected


def test_running_monitor_is_listed(scitex_dir):
    # Arrange
    # Act
    with RunningMonitor():
        names = running_monitors()
    # Assert
    assert [name.rpartition("-")[2] for name in names] == [str(os.getpid())]


def test_ended_monitor_is_not_listed(scitex_dir):
    # Arrange
    with RunningMonitor():
        pass
    # Act
    names = running_monitors()
    # Assert
    assert names == []


def test_monitor_that_ended_without_cleaning_up_is_reported_as_silent(scitex_dir):
    # Arrange
    folder = scitex_dir / "capture" / "runtime" / "monitor"
    folder.mkdir(parents=True)
    (folder / "host-1.run").touch()
    # Act
    result = stop_running_monitors(timeout=0.2)
    # Assert
    assert result == ([], ["host-1"])


if __name__ == "__main__":
    pytest.main([os.path.abspath(__file__)])
