import json
from pathlib import Path

import pytest
import yaml

from reaxfig.errors import SpecError
from reaxfig.schema import PathwaySpec
from reaxfig.spec_loader import load_spec, validate_spec


def _spec_dict(*, molecules=None):
    mols = molecules or [{"id": "A", "smiles": "C"}, {"id": "B", "smiles": "CC"}]
    return {
        "title": "t",
        "molecules": mols,
        "reactions": [{"from": ["A"], "to": ["B"]}],
    }


def test_load_spec_from_yaml(tmp_path: Path):
    p = tmp_path / "s.yaml"
    p.write_text(yaml.safe_dump(_spec_dict()), encoding="utf-8")
    spec = load_spec(p)
    assert isinstance(spec, PathwaySpec)
    assert spec.title == "t"


def test_load_spec_from_json(tmp_path: Path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps(_spec_dict()), encoding="utf-8")
    spec = load_spec(p)
    assert spec.molecules["A"].id == "A"


def test_load_spec_unsupported_extension(tmp_path: Path):
    p = tmp_path / "s.txt"
    p.write_text("title: t", encoding="utf-8")
    with pytest.raises(SpecError, match="Unsupported"):
        load_spec(p)


def test_load_spec_missing_file(tmp_path: Path):
    with pytest.raises(SpecError, match="不存在"):
        load_spec(tmp_path / "missing.yaml")


def test_validate_spec_duplicate_ids():
    with pytest.raises(SpecError, match="重复 id"):
        PathwaySpec.from_dict({
            "title": "t",
            "molecules": [{"id": "A", "smiles": "C"}, {"id": "A", "smiles": "CC"}],
            "reactions": [{"from": ["A"], "to": ["A"]}],
        })


def test_validate_spec_invalid_id_characters():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "C₆H₆O₃ (HMF)", "smiles": "C"}],
        "reactions": [{"from": ["C₆H₆O₃ (HMF)"], "to": ["C₆H₆O₃ (HMF)"]}],
    })
    with pytest.raises(SpecError, match="id 不合法"):
        validate_spec(spec)


def test_validate_spec_id_must_start_with_letter():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "1ABC", "smiles": "C"}],
        "reactions": [{"from": ["1ABC"], "to": ["1ABC"]}],
    })
    with pytest.raises(SpecError, match="id 不合法"):
        validate_spec(spec)


def test_validate_spec_molecule_needs_smiles_or_asset():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A"}],
        "reactions": [{"from": ["A"], "to": ["A"]}],
    })
    with pytest.raises(SpecError, match="smiles 或 asset_path"):
        validate_spec(spec)


def test_validate_spec_reaction_refs_must_exist():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}],
        "reactions": [{"from": ["A"], "to": ["B"]}],
    })
    with pytest.raises(SpecError, match="引用了未定义"):
        validate_spec(spec)


def test_validate_spec_orphan_molecule():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [
            {"id": "A", "smiles": "C"},
            {"id": "B", "smiles": "CC"},
            {"id": "ORPHAN", "smiles": "CCC"},
        ],
        "reactions": [{"from": ["A"], "to": ["B"]}],
    })
    with pytest.raises(SpecError, match="未参与任何反应"):
        validate_spec(spec)


def test_validate_spec_unknown_theme():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}],
        "reactions": [{"from": ["A"], "to": ["A"]}],
        "theme": {"name": "nonexistent"},
    })
    with pytest.raises(SpecError, match=r"theme\.name"):
        validate_spec(spec)


def test_validate_spec_happy_path():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [
            {"id": "A", "smiles": "C"},
            {"id": "B", "smiles": "CC"},
            {"id": "C", "smiles": "CCC"},
        ],
        "reactions": [{"from": ["A"], "to": ["B"], "side_products": ["C"]}],
    })
    validate_spec(spec)


def test_validate_spec_no_reactions_and_no_equation():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}],
        "reactions": [],
    })
    with pytest.raises(SpecError, match="至少一条 reaction"):
        validate_spec(spec)
