#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/scitex_capture/_monitor_control.py
# ----------------------------------------
"""Let ``stop-monitor`` reach a ``start-monitor`` of another process.

A running monitor keeps a file ``<host>-<pid>.run`` under
``$SCITEX_DIR/capture/runtime/monitor/``. To stop it, the file is renamed to
``<host>-<pid>.stop``; the monitor sees that, stops, and removes the file.
A file that stays is that of a process which has ended without cleaning up.
No signal is sent, so no other process can be hit by a reused number.
"""

from __future__ import annotations

import os
import platform
import time
from pathlib import Path

from ._paths import get_runtime_dir

__all__ = ["RunningMonitor", "running_monitors", "stop_running_monitors"]


def _control_dir() -> Path:
    return get_runtime_dir("monitor")


class RunningMonitor:
    """Context of a monitor that other processes may ask to stop."""

    def __init__(self) -> None:
        self._run = _control_dir() / f"{platform.node()}-{os.getpid()}.run"
        self._stop = self._run.with_suffix(".stop")

    def __enter__(self) -> RunningMonitor:
        self._stop.unlink(missing_ok=True)
        self._run.touch()
        return self

    def __exit__(self, *_exc) -> None:
        self._run.unlink(missing_ok=True)
        self._stop.unlink(missing_ok=True)

    @property
    def stop_requested(self) -> bool:
        return self._stop.exists()


def running_monitors() -> list[str]:
    """Names (``<host>-<pid>``) of the monitors that have not been stopped."""
    return sorted(path.name[: -len(".run")] for path in _control_dir().glob("*.run"))


def stop_running_monitors(timeout: float = 15.0) -> tuple[list[str], list[str]]:
    """Ask every monitor to stop; return those that did and those that are silent."""
    asked = []
    for name in running_monitors():
        stop = _control_dir() / f"{name}.stop"
        try:
            (_control_dir() / f"{name}.run").rename(stop)
        except FileNotFoundError:
            continue  # it ended by itself in this moment
        asked.append((name, stop))

    deadline = time.monotonic() + timeout
    while any(stop.exists() for _, stop in asked) and time.monotonic() < deadline:
        time.sleep(0.1)

    silent = [name for name, stop in asked if stop.exists()]
    for name in silent:
        (_control_dir() / f"{name}.stop").unlink(missing_ok=True)
    return [name for name, _ in asked if name not in silent], silent


# EOF
