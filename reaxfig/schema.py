from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Role = Literal["reactant", "intermediate", "product", "side", "catalyst"]


@dataclass(frozen=True)
class Molecule:
    id: str
    smiles: str | None = None
    label: str | None = None
    formula: str | None = None
    role: Role | None = None
    asset_path: str | None = None

    @property
    def display_label(self) -> str:
        return self.label or self.formula or self.id


LayoutMode = Literal["linear", "convergent"]
EdgeKind = Literal["main", "branch"]


@dataclass(frozen=True)
class ReactionEdge:
    sources: list[str]
    targets: list[str]
    label: str | None = None
    conditions: str | None = None
    kind: EdgeKind = "main"
    side_products: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Canvas:
    width: int = 1456
    height: int = 1024
    background: str = "#fbfbf9"
    show_title: bool = True


@dataclass(frozen=True)
class Theme:
    name: str = "card"
    molecule_width: int = 190
    molecule_height: int = 145
    side_molecule_width: int = 145
    side_molecule_height: int = 108
    font_family: str = "Times New Roman, Times, serif"
    text_color: str = "#111111"
    muted_text_color: str = "#5f6368"
    main_arrow_color: str = "#2c2c2c"
    side_arrow_color: str = "#8a8a8a"
    max_branches: int = 3
    palette: list[str] = field(
        default_factory=lambda: [
            "#087b78",
            "#6652a1",
            "#9b6616",
            "#c4554a",
            "#4d8f8a",
            "#7a678f",
        ]
    )


@dataclass(frozen=True)
class PathwaySpec:
    title: str
    molecules: dict[str, Molecule]
    reactions: list[ReactionEdge]
    main_chain: list[str] = field(default_factory=list)
    layout: LayoutMode | None = None
    equation: str | None = None
    canvas: Canvas = field(default_factory=Canvas)
    theme: Theme = field(default_factory=Theme)
    note: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> PathwaySpec:
        from reaxfig.spec_loader import build_pathway_spec_from_dict

        return build_pathway_spec_from_dict(data)
