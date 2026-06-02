import re

import pytest

from reaxfig.layout import compute_layout
from reaxfig.painter import render_svg
from reaxfig.spec_loader import load_spec

EXAMPLES = [
    "examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml",
    "examples/openclaw_reacnet/HMF_to_Formaldehyde/spec.yaml",
    "examples/openclaw_reacnet/Acetone_Pathway/spec.yaml",
    "examples/openclaw_reacnet/Glycolaldehyde_Pathway/spec.yaml",
]


@pytest.fixture
def fake_png_b64():
    return "data:image/png;base64,PLACEHOLDER"


@pytest.mark.parametrize("spec_rel", EXAMPLES)
def test_layout_snapshot(repo_root, snapshot, spec_rel):
    spec_path = repo_root / spec_rel
    if not spec_path.exists():
        pytest.skip(f"Example missing: {spec_rel}")
    spec = load_spec(spec_path)
    layout = compute_layout(spec)
    data = {
        "nodes": [
            {
                "id": n.mol_id,
                "x": round(n.x, 1),
                "y": round(n.y, 1),
                "w": round(n.width, 1),
                "h": round(n.height, 1),
                "role": n.role_in_layout,
                "ci": n.color_index,
            }
            for n in layout.nodes
        ],
        "edges": [
            {"from": e.from_id, "to": e.to_id, "kind": e.kind, "ci": e.color_index}
            for e in layout.edges
        ],
    }
    assert data == snapshot(name=spec_path.stem + "_layout.json")


@pytest.mark.parametrize("spec_rel", EXAMPLES)
def test_svg_snapshot(repo_root, snapshot, spec_rel, fake_png_b64):
    spec_path = repo_root / spec_rel
    if not spec_path.exists():
        pytest.skip(f"Example missing: {spec_rel}")
    spec = load_spec(spec_path)
    layout = compute_layout(spec)
    assets = dict.fromkeys(spec.molecules, fake_png_b64)
    svg = render_svg(spec, layout, assets)
    normalized = re.sub(r"data:image/png;base64,[A-Za-z0-9+/=]+", "data:PNG_BLOB", svg)
    assert normalized == snapshot(name=spec_path.stem + ".svg")
