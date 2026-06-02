from __future__ import annotations

from dataclasses import dataclass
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
