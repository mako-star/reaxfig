from __future__ import annotations

from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
from reaxfig.schema import Molecule, PathwaySpec


class CardTheme:
    name = "card"

    def render(self, spec: PathwaySpec, layout: LayoutResult, assets: dict[str, str]) -> str:
        return '<svg xmlns="http://www.w3.org/2000/svg"></svg>'

    def render_defs(self) -> str:
        return ""

    def render_molecule_card(
        self, node: NodeBox, mol: Molecule, asset_b64: str, color: str
    ) -> str:
        return ""

    def render_edge(self, edge: EdgePath, color: str) -> str:
        return ""

    def render_step_mark(self, step: StepMark, color: str) -> str:
        return ""

    def render_title(self, spec: PathwaySpec) -> str:
        return ""
