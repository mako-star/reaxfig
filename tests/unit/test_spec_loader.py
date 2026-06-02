import json
from pathlib import Path

import pytest
import yaml

from reaxfig.errors import SpecError
from reaxfig.schema import PathwaySpec
from reaxfig.spec_loader import (
    infer_reactions_from_equation,
    load_spec,
    validate_spec,
)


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
        PathwaySpec.from_dict(
            {
                "title": "t",
                "molecules": [{"id": "A", "smiles": "C"}, {"id": "A", "smiles": "CC"}],
                "reactions": [{"from": ["A"], "to": ["A"]}],
            }
        )


def test_validate_spec_invalid_id_characters():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [{"id": "C₆H₆O₃ (HMF)", "smiles": "C"}],
            "reactions": [{"from": ["C₆H₆O₃ (HMF)"], "to": ["C₆H₆O₃ (HMF)"]}],
        }
    )
    with pytest.raises(SpecError, match="id 不合法"):
        validate_spec(spec)


def test_validate_spec_id_must_start_with_letter():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [{"id": "1ABC", "smiles": "C"}],
            "reactions": [{"from": ["1ABC"], "to": ["1ABC"]}],
        }
    )
    with pytest.raises(SpecError, match="id 不合法"):
        validate_spec(spec)


def test_validate_spec_molecule_needs_smiles_or_asset():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [{"id": "A"}],
            "reactions": [{"from": ["A"], "to": ["A"]}],
        }
    )
    with pytest.raises(SpecError, match="smiles 或 asset_path"):
        validate_spec(spec)


def test_validate_spec_reaction_refs_must_exist():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [{"id": "A", "smiles": "C"}],
            "reactions": [{"from": ["A"], "to": ["B"]}],
        }
    )
    with pytest.raises(SpecError, match="引用了未定义"):
        validate_spec(spec)


def test_validate_spec_orphan_molecule():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [
                {"id": "A", "smiles": "C"},
                {"id": "B", "smiles": "CC"},
                {"id": "ORPHAN", "smiles": "CCC"},
            ],
            "reactions": [{"from": ["A"], "to": ["B"]}],
        }
    )
    with pytest.raises(SpecError, match="未参与任何反应"):
        validate_spec(spec)


def test_validate_spec_unknown_theme():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [{"id": "A", "smiles": "C"}],
            "reactions": [{"from": ["A"], "to": ["A"]}],
            "theme": {"name": "nonexistent"},
        }
    )
    with pytest.raises(SpecError, match=r"theme\.name"):
        validate_spec(spec)


def test_validate_spec_happy_path():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [
                {"id": "A", "smiles": "C"},
                {"id": "B", "smiles": "CC"},
                {"id": "C", "smiles": "CCC"},
            ],
            "reactions": [{"from": ["A"], "to": ["B"], "side_products": ["C"]}],
        }
    )
    validate_spec(spec)


def test_validate_spec_no_reactions_and_no_equation():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [{"id": "A", "smiles": "C"}],
            "reactions": [],
        }
    )
    with pytest.raises(SpecError, match="至少一条 reaction"):
        validate_spec(spec)


def test_infer_simple_chain():
    edges = infer_reactions_from_equation("A -> B", {"A", "B"})
    assert len(edges) == 1
    assert edges[0].sources == ["A"]
    assert edges[0].targets == ["B"]


def test_infer_chain_with_side():
    edges = infer_reactions_from_equation("A -> B + C", {"A", "B", "C"})
    assert len(edges) == 1
    assert edges[0].sources == ["A"]
    assert edges[0].targets == ["B"]
    assert edges[0].side_products == ["C"]


def test_infer_two_step_chain():
    edges = infer_reactions_from_equation("A -> B -> C", {"A", "B", "C"})
    assert len(edges) == 2
    assert edges[0].sources == ["A"]
    assert edges[0].targets == ["B"]
    assert edges[1].sources == ["B"]
    assert edges[1].targets == ["C"]


def test_infer_convergent():
    edges = infer_reactions_from_equation("A + B -> C", {"A", "B", "C"})
    assert len(edges) == 1
    assert sorted(edges[0].sources) == ["A", "B"]
    assert edges[0].targets == ["C"]


def test_infer_unknown_token_raises():
    with pytest.raises(SpecError, match="未知 molecule"):
        infer_reactions_from_equation("A -> Z", {"A", "B"})


def test_infer_via_from_dict_no_explicit_reactions():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [{"id": "A", "smiles": "C"}, {"id": "B", "smiles": "CC"}],
            "equation": "A -> B",
        }
    )
    assert len(spec.reactions) == 1
    assert spec.reactions[0].sources == ["A"]
    assert spec.reactions[0].targets == ["B"]


def test_load_spec_yaml_root_not_dict(tmp_path: Path):
    p = tmp_path / "s.yaml"
    p.write_text("- item1\n- item2\n", encoding="utf-8")
    with pytest.raises(SpecError, match="根必须是 mapping"):
        load_spec(p)


def test_spec_from_dict_title_missing():
    with pytest.raises(SpecError, match="title 必填"):
        PathwaySpec.from_dict(
            {
                "molecules": [{"id": "A", "smiles": "C"}],
                "reactions": [{"from": ["A"], "to": ["A"]}],
            }
        )


def test_spec_from_dict_molecules_missing():
    with pytest.raises(SpecError, match="molecules 必填"):
        PathwaySpec.from_dict(
            {
                "title": "t",
                "reactions": [],
            }
        )


def test_spec_from_dict_molecule_no_id():
    with pytest.raises(SpecError, match="必须是 dict 且含 'id'"):
        PathwaySpec.from_dict(
            {
                "title": "t",
                "molecules": [{"smiles": "C"}],
                "reactions": [],
            }
        )


def test_spec_from_dict_molecule_id_not_string():
    with pytest.raises(SpecError, match="id 必须是 string"):
        PathwaySpec.from_dict(
            {
                "title": "t",
                "molecules": [{"id": 123, "smiles": "C"}],
                "reactions": [],
            }
        )


def test_spec_from_dict_reactions_not_list():
    with pytest.raises(SpecError, match="reactions 必须是 list"):
        PathwaySpec.from_dict(
            {
                "title": "t",
                "molecules": [{"id": "A", "smiles": "C"}],
                "reactions": "not a list",
            }
        )


def test_spec_from_dict_reaction_not_dict():
    with pytest.raises(SpecError, match="每条 reaction 必须是 dict"):
        PathwaySpec.from_dict(
            {
                "title": "t",
                "molecules": [{"id": "A", "smiles": "C"}],
                "reactions": ["A -> B"],
            }
        )


def test_spec_from_dict_reaction_missing_from_or_to():
    with pytest.raises(SpecError, match="必填 'from' 和 'to'"):
        PathwaySpec.from_dict(
            {
                "title": "t",
                "molecules": [{"id": "A", "smiles": "C"}],
                "reactions": [{"to": ["A"]}],
            }
        )


def test_spec_from_dict_reaction_from_to_not_list():
    with pytest.raises(SpecError, match="必须是 list"):
        PathwaySpec.from_dict(
            {
                "title": "t",
                "molecules": [{"id": "A", "smiles": "C"}],
                "reactions": [{"from": "A", "to": "A"}],
            }
        )


def test_spec_from_dict_reaction_kind_invalid_falls_back_to_main():
    spec = PathwaySpec.from_dict(
        {
            "title": "t",
            "molecules": [{"id": "A", "smiles": "C"}],
            "reactions": [{"from": ["A"], "to": ["A"], "kind": "bogus"}],
        }
    )
    assert spec.reactions[0].kind == "main"


def test_infer_equation_empty_string():
    with pytest.raises(SpecError, match="equation 不能为空"):
        infer_reactions_from_equation("", {"A", "B"})


def test_infer_equation_missing_arrow():
    with pytest.raises(SpecError, match="缺少 '->'"):
        infer_reactions_from_equation("A B", {"A", "B"})


def test_infer_equation_step_missing_tokens():
    with pytest.raises(SpecError, match="缺少 token"):
        infer_reactions_from_equation("A -> ", {"A", "B"})
