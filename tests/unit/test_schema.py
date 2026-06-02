import pytest

from reaxfig.schema import Molecule


def test_molecule_minimal_id_only():
    m = Molecule(id="HMF")
    assert m.id == "HMF"
    assert m.smiles is None
    assert m.label is None
    assert m.formula is None
    assert m.role is None
    assert m.asset_path is None


def test_molecule_full():
    m = Molecule(
        id="HMF",
        smiles="OCc1ccc(C=O)o1",
        label="HMF",
        formula="C₆H₆O₃",
        role="reactant",
        asset_path="/tmp/hmf.png",
    )
    assert m.smiles == "OCc1ccc(C=O)o1"
    assert m.formula == "C₆H₆O₃"
    assert m.role == "reactant"


def test_molecule_is_frozen():
    m = Molecule(id="X")
    with pytest.raises(Exception) as exc_info:  # noqa: PT011
        m.id = "Y"  # type: ignore[misc]
    assert "frozen" in str(exc_info.value).lower() or "cannot assign" in str(exc_info.value).lower()


def test_molecule_display_label_falls_back():
    assert Molecule(id="X").display_label == "X"
    assert Molecule(id="X", label="LBL").display_label == "LBL"
    assert Molecule(id="X", formula="F").display_label == "F"
    assert Molecule(id="X", label="LBL", formula="F").display_label == "LBL"


def test_molecule_role_optional():
    m = Molecule(id="X", role="catalyst")
    assert m.role == "catalyst"
