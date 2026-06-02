from __future__ import annotations

from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
from reaxfig.painter.registry import Theme  # noqa: F401  # for Protocol structural match
from reaxfig.painter.svg_builder import (
    make_defs,
    make_edge,
    make_molecule_card,
    make_step_mark,
    make_title,
)
from reaxfig.schema import Molecule, PathwaySpec


class CardTheme:
    name = "card"

    def render(self, spec: PathwaySpec, layout: LayoutResult, assets: dict[str, str]) -> str:
        w, h = spec.canvas.width, spec.canvas.height
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
            make_defs(spec.theme.palette),
            f'<rect width="100%" height="100%" fill="{spec.canvas.background}"/>',
        ]
        if spec.canvas.show_title:
            parts.append(make_title(spec.title, w))
        parts.append('<g class="cards">')
        for node in layout.nodes:
            mol = spec.molecules[node.mol_id]
            color = spec.theme.palette[node.color_index % len(spec.theme.palette)]
            parts.append(
                make_molecule_card(
                    mol_id=node.mol_id,
                    x=node.x,
                    y=node.y,
                    width=node.width,
                    height=node.height,
                    asset_b64=assets.get(node.mol_id, ""),
                    color=color,
                    label=mol.display_label,
                    formula=mol.formula,
                )
            )
        parts.append('</g>')
        parts.append('<g class="edges">')
        for edge in layout.edges:
            color = spec.theme.palette[edge.color_index % len(spec.theme.palette)]
            parts.append(
                make_edge(
                    edge_id=f"{edge.from_id}-{edge.to_id}",
                    svg_path_d=edge.svg_path_d,
                    color=color,
                    kind=edge.kind,
                    color_index=edge.color_index,
                    label=edge.label,
                    label_anchor=edge.label_anchor,
                )
            )
        parts.append('</g>')
        parts.append('<g class="step-marks">')
        for step in layout.steps:
            color = spec.theme.palette[step.color_index % len(spec.theme.palette)]
            parts.append(make_step_mark(x=step.x, y=step.y, number=step.number, color=color))
        parts.append('</g>')
        parts.append('</svg>')
        return "\n".join(parts)

    def render_defs(self) -> str:
        return make_defs([])

    def render_molecule_card(
        self, node: NodeBox, mol: Molecule, asset_b64: str, color: str
    ) -> str:
        return make_molecule_card(
            mol_id=node.mol_id,
            x=node.x,
            y=node.y,
            width=node.width,
            height=node.height,
            asset_b64=asset_b64,
            color=color,
            label=mol.display_label,
            formula=mol.formula,
        )

    def render_edge(self, edge: EdgePath, color: str) -> str:
        return make_edge(
            edge_id=f"{edge.from_id}-{edge.to_id}",
            svg_path_d=edge.svg_path_d,
            color=color,
            kind=edge.kind,
            color_index=edge.color_index,
            label=edge.label,
            label_anchor=edge.label_anchor,
        )

    def render_step_mark(self, step: StepMark, color: str) -> str:
        return make_step_mark(x=step.x, y=step.y, number=step.number, color=color)

    def render_title(self, spec: PathwaySpec) -> str:
        return make_title(spec.title, spec.canvas.width)
