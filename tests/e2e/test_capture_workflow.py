"""E2E: GIF creation from synthetic frames (real Pillow, no display)."""

import pytest

pytestmark = pytest.mark.e2e


def test_gif_from_synthetic_frames(tmp_path):
    # Arrange
    from PIL import Image

    from scitex_capture.gif import GifCreator

    frame = tmp_path / "frame_001.jpg"
    Image.new("RGB", (16, 16), color="red").save(frame)
    # Act
    out = GifCreator().create_gif_from_files([str(frame)], str(tmp_path / "out.gif"))
    # Assert
    assert out is not None
