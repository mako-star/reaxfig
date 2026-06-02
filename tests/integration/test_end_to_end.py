import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from reaxfig.cli import main

EXAMPLES = [
    "examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml",
    "examples/openclaw_reacnet/HMF_to_Formaldehyde/spec.yaml",
    "examples/openclaw_reacnet/Acetone_Pathway/spec.yaml",
    "examples/openclaw_reacnet/Glycolaldehyde_Pathway/spec.yaml",
]


@pytest.mark.parametrize("spec_rel", EXAMPLES)
def test_build_with_assets_no_pymol(repo_root: Path, tmp_path: Path, spec_rel: str) -> None:
    spec_path = repo_root / spec_rel
    if not spec_path.exists():
        pytest.skip(f"Example not yet migrated: {spec_rel}")
    rc = main(["build", str(spec_path), "-o", str(tmp_path), "--no-render"])
    assert rc == 0, f"build failed for {spec_rel}"
    svg = tmp_path / "pathway.svg"
    assert svg.exists()
    manifest = tmp_path / "manifest.json"
    assert manifest.exists()
    root = ET.fromstring(svg.read_text())
    assert root.tag.endswith("svg")
