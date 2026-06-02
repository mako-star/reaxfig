"""Layout engine: pure geometry, no SVG strings, no I/O."""

from __future__ import annotations

from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
from reaxfig.schema import PathwaySpec


def compute_layout(spec: PathwaySpec) -> LayoutResult:
    mode = spec.layout or _auto_detect(spec)
    if mode == "linear":
        from reaxfig.layout.linear import linear_layout

        return linear_layout(spec)
    if mode == "convergent":
        from reaxfig.layout.convergent import convergent_layout

        return convergent_layout(spec)
    raise ValueError(f"Unknown layout mode: {mode}")


def _auto_detect(spec: PathwaySpec) -> str:
    if any(len(e.sources) > 1 for e in spec.reactions):
        return "convergent"
    return "linear"


__all__ = ["EdgePath", "LayoutResult", "NodeBox", "StepMark", "compute_layout"]
