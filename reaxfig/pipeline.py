from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from reaxfig.layout import compute_layout
from reaxfig.layout.types import LayoutResult
from reaxfig.painter import render_svg
from reaxfig.render import cached_or_render
from reaxfig.schema import PathwaySpec
from reaxfig.spec_loader import load_spec


def build_pathway(
    spec_path: str | Path,
    output_dir: str | Path,
    *,
    do_render: bool = True,
    write_manifest: bool = True,
) -> Path:
    spec = load_spec(spec_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    assets_dir = out / "molecules"
    assets_dir.mkdir(exist_ok=True)
    assets: dict[str, str] = {}
    for mol_id, mol in spec.molecules.items():
        png = cached_or_render(mol, assets_dir, do_render=do_render)
        assets[mol_id] = str(png)
    layout = compute_layout(spec)
    svg = render_svg(spec, layout, assets)
    svg_path = out / "pathway.svg"
    svg_path.write_text(svg, encoding="utf-8")
    if write_manifest:
        _write_manifest(spec, layout, assets, svg_path, out)
    return svg_path


def _write_manifest(
    spec: PathwaySpec,
    layout: LayoutResult,
    assets: dict[str, str],
    svg_path: Path,
    out_dir: Path,
) -> None:
    manifest = {
        "title": spec.title,
        "generated_at": datetime.now(UTC).isoformat(),
        "layout_mode": spec.layout or "auto",
        "molecules": {
            mol_id: {
                "asset": assets[mol_id],
                "smiles": mol.smiles,
                "formula": mol.formula,
            }
            for mol_id, mol in spec.molecules.items()
        },
        "reactions": [
            {
                "from": list(e.sources),
                "to": list(e.targets),
                "side_products": list(e.side_products),
                "label": e.label,
            }
            for e in spec.reactions
        ],
        "layout": {
            "nodes": [
                {
                    "mol_id": n.mol_id,
                    "x": n.x,
                    "y": n.y,
                    "width": n.width,
                    "height": n.height,
                    "role": n.role_in_layout,
                }
                for n in layout.nodes
            ],
            "edges": [
                {"from": e.from_id, "to": e.to_id, "kind": e.kind, "d": e.svg_path_d}
                for e in layout.edges
            ],
            "canvas_used": list(layout.canvas_used),
        },
        "artifacts": {"pathway_svg": str(svg_path.relative_to(out_dir))},
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
