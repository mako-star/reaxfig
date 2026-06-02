"""Shared pytest fixtures for reaxfig tests."""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = REPO_ROOT / "examples"


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def examples_dir() -> Path:
    return EXAMPLES_DIR


@pytest.fixture
def tmp_png(tmp_path: Path) -> Path:
    """Return a path to a 1x1 transparent PNG for testing asset embedding."""
    # Smallest valid PNG: 67 bytes, 1x1 black pixel
    from PIL import Image

    img = Image.new("RGBA", (1, 1), (0, 0, 0, 255))
    p = tmp_path / "pixel.png"
    img.save(p)
    return p
