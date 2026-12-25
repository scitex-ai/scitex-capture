#!/usr/bin/env python3
"""Smoke tests for scitex_capture._mcp.handlers."""

import asyncio
import os
from pathlib import Path

import pytest


class TestHandlersModule:
    def test_module_importable_handlers_is_not_none(self):
        # Arrange
        pytest.importorskip("mcp")
        # Act
        from scitex_capture._mcp import handlers

        # Assert
        assert handlers is not None

    def test_module_has_callables(self):
        # Arrange
        pytest.importorskip("mcp")
        from scitex_capture._mcp import handlers

        # Act
        callables = [
            name
            for name in dir(handlers)
            if not name.startswith("_") and callable(getattr(handlers, name))
        ]
        # Assert
        assert callables, "expected at least one public callable in handlers"


@pytest.fixture
def scitex_dir(tmp_path):
    """An empty $SCITEX_DIR."""
    before = os.environ.get("SCITEX_DIR")
    os.environ["SCITEX_DIR"] = str(tmp_path / "state")
    yield tmp_path / "state"
    if before is None:
        del os.environ["SCITEX_DIR"]
    else:
        os.environ["SCITEX_DIR"] = before


def test_gif_of_given_images_goes_to_the_gif_folder(scitex_dir, tmp_path):
    # Arrange
    pytest.importorskip("mcp")
    from PIL import Image

    from scitex_capture._mcp.handlers import create_gif_handler

    frame = tmp_path / "frame.png"
    Image.new("RGB", (8, 8)).save(frame)
    # Act
    result = asyncio.run(create_gif_handler(image_paths=[str(frame)]))
    # Assert
    assert Path(result["path"]).parent == scitex_dir / "capture" / "runtime" / "gifs"


if __name__ == "__main__":
    pytest.main([os.path.abspath(__file__)])
