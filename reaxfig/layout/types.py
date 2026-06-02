from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

NodeRole = Literal["main", "side", "input"]
EdgePathKind = Literal["main", "side", "convergent"]


@dataclass(frozen=True)
class NodeBox:
    mol_id: str
    x: float
    y: float
    width: float
    height: float
    role_in_layout: NodeRole
    color_index: int
    step_index: int | None


@dataclass(frozen=True)
class EdgePath:
    from_id: str
    to_id: str
    svg_path_d: str
    kind: EdgePathKind
    color_index: int
    label: str | None = None
    label_anchor: tuple[float, float] | None = None


@dataclass(frozen=True)
class StepMark:
    x: float
    y: float
    number: int
    title: str | None = None
    equation_text: str | None = None
    color_index: int = 0


@dataclass(frozen=True)
class LayoutResult:
    nodes: list[NodeBox]
    edges: list[EdgePath]
    steps: list[StepMark]
    canvas_used: tuple[float, float]
