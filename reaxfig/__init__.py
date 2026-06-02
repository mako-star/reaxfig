"""reaxfig: Generate publication-ready reaction pathway SVG figures."""

from reaxfig.errors import (
    IOIssue,
    LayoutError,
    PaintError,
    ReaxfigError,
    RenderError,
    SpecError,
)
from reaxfig.layout import compute_layout
from reaxfig.painter import render_svg
from reaxfig.render import batch_render, cached_or_render, render_molecule
from reaxfig.schema import (
    Canvas,
    Molecule,
    PathwaySpec,
    ReactionEdge,
    Theme,
)
from reaxfig.spec_loader import load_spec, validate_spec

__version__ = "0.1.0+merge.dev0"   # must match pyproject.toml; PEP 440 local version label

__all__ = [
    "Canvas",
    "IOIssue",
    "LayoutError",
    "Molecule",
    "PaintError",
    "PathwaySpec",
    "ReactionEdge",
    "ReaxfigError",
    "RenderError",
    "SpecError",
    "Theme",
    "__version__",
    "batch_render",
    "cached_or_render",
    "compute_layout",
    "load_spec",
    "render_molecule",
    "render_svg",
    "validate_spec",
]
