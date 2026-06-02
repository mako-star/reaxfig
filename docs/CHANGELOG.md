# Changelog

## 0.1.0-merge (2026-06)

Initial merge of `mako-star/smiles-to-3d` and `mako-star/reaction-pathway-svg-workflow` into single product `reaxfig`.

**Breaking changes from previous repos:**

- `pip install smiles-to-3d` → `pip install reaxfig`
- `from smiles_to_3d import smiles_to_png` → `from reaxfig import render_molecule`
- `smiles-render render <smiles>` → `reaxfig render <smiles>`
- `smiles-render pathway spec.yaml` → `reaxfig build spec.yaml`
- `python -m reaction_pathway` → `reaxfig build spec.yaml` (no more 3 entry points)

**New:**

- Layered architecture: `spec_loader` / `render` / `layout` / `painter`
- `layout` algorithm: `linear` (default) and `convergent` (auto-detected)
- Single CLI: `build` / `render` / `validate` / `info`
- Theme registry: only `card` in v0.1, but extensible
- `equation` field in spec: auto-infer reactions
- Snapshot tests for layout and SVG
- PyMOL 16KB silent-failure detection
- Error model: stage-specific exception classes with hint messages

**Removed (from previous repos):**

- `pathway_mpl.py` (matplotlib output)
- `pathway_pptx.py` (PowerPoint output)
- `unified_card_template.py` / `vertical_template.py` / `styled_template.py` (4 hard-coded templates)
- `hydroxyacetone_convergent.py` (replaced by general `convergent` algorithm)
- `sam_roboflow.py` (output `boxlib_roboflow.json` had no consumer)
- 3 thin wrapper scripts (`stitch_*.py`, `generate_reaction_pathway.py`)
- `validate_unified_svgs.py` (merged into CLI)
- README's "三件套核心规则" (the "three-piece" claim was a fiction — no consumer for the template image input)
- `examples/reaction_pathway_equation_only.json` (contradicting spec that README itself warned about)
