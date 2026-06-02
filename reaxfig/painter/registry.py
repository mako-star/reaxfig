from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
    from reaxfig.schema import Molecule, PathwaySpec


class Theme(Protocol):
    name: str

    def render(self, spec: PathwaySpec, layout: LayoutResult, assets: dict[str, str]) -> str: ...
    def render_defs(self) -> str: ...
    def render_molecule_card(
        self, node: NodeBox, mol: Molecule, asset_b64: str, color: str
    ) -> str: ...
    def render_edge(self, edge: EdgePath, color: str) -> str: ...
    def render_step_mark(self, step: StepMark, color: str) -> str: ...
    def render_title(self, spec: PathwaySpec) -> str: ...


THEMES: dict[str, type[Theme]] = {}


def register_theme(name: str, cls: type[Theme]) -> None:
    if name in THEMES:
        raise ValueError(f"Theme '{name}' already registered")
    THEMES[name] = cls


def get_theme_class(name: str) -> type[Theme]:
    if name not in THEMES:
        raise ValueError(f"Unknown theme: {name}. Available: {sorted(THEMES)}")
    return THEMES[name]
