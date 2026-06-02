from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from PIL import Image

from reaxfig.errors import RenderError
from reaxfig.pipeline import build_pathway


def _spec_with_assets(tmp_path: Path, ids: list[str]) -> Path:
    spec = {
        "title": "T",
        "molecules": [
            {"id": i, "asset_path": str(tmp_path / f"{i}.png"), "formula": i}
            for i in ids
        ],
        "reactions": [{"from": [ids[0]], "to": [ids[1]]}],
        "main_chain": list(ids),
    }
    p = tmp_path / "spec.yaml"
    p.write_text(yaml.safe_dump(spec), encoding="utf-8")
    for i in ids:
        Image.new("RGBA", (1, 1), (0, 0, 0, 255)).save(tmp_path / f"{i}.png")
    return p


def test_build_pathway_creates_svg_and_manifest(tmp_path: Path) -> None:
    spec = _spec_with_assets(tmp_path, ["A", "B"])
    out = tmp_path / "out"
    svg = build_pathway(spec, out, do_render=False)
    assert svg == out / "pathway.svg"
    assert svg.exists()
    assert (out / "manifest.json").exists()


def test_build_pathway_no_render_missing_asset_raises(tmp_path: Path) -> None:
    Image.new("RGBA", (1, 1)).save(tmp_path / "A.png")
    spec = {
        "title": "T",
        "molecules": [
            {"id": "A", "asset_path": str(tmp_path / "A.png")},
            {"id": "B", "smiles": "C"},
        ],
        "reactions": [{"from": ["A"], "to": ["B"]}],
        "main_chain": ["A", "B"],
    }
    p = tmp_path / "s.yaml"
    p.write_text(yaml.safe_dump(spec), encoding="utf-8")
    with pytest.raises(RenderError, match="无可用缓存或 asset_path"):
        build_pathway(p, tmp_path / "out", do_render=False)


def test_manifest_json_has_required_keys(tmp_path: Path) -> None:
    spec = _spec_with_assets(tmp_path, ["A", "B"])
    out = tmp_path / "out"
    build_pathway(spec, out, do_render=False)
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["title"] == "T"
    assert "A" in manifest["molecules"]
    assert "pathway.svg" in manifest["artifacts"]["pathway_svg"]
