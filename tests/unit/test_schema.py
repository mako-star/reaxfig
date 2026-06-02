import pytest

from reaxfig.schema import Canvas, Molecule, PathwaySpec, ReactionEdge, Theme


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


def test_reaction_edge_minimal():
    e = ReactionEdge(sources=["A"], targets=["B"])
    assert e.sources == ["A"]
    assert e.targets == ["B"]
    assert e.label is None
    assert e.conditions is None
    assert e.kind == "main"
    assert e.side_products == []


def test_reaction_edge_convergent():
    e = ReactionEdge(sources=["A", "B"], targets=["C"], kind="main")
    assert len(e.sources) == 2


def test_reaction_edge_branch():
    e = ReactionEdge(sources=["A"], targets=["B"], kind="branch", side_products=["X"])
    assert e.kind == "branch"
    assert e.side_products == ["X"]


def test_reaction_edge_is_frozen():
    e = ReactionEdge(sources=["A"], targets=["B"])
    with pytest.raises(Exception) as exc_info:  # noqa: PT011
        e.sources = ["Z"]  # type: ignore[misc]
    assert "frozen" in str(exc_info.value).lower() or "cannot assign" in str(exc_info.value).lower()


def test_canvas_defaults():
    c = Canvas()
    assert c.width == 1456
    assert c.height == 1024
    assert c.background == "#fbfbf9"
    assert c.show_title is True


def test_theme_defaults():
    t = Theme()
    assert t.name == "card"
    assert t.molecule_width == 190
    assert t.molecule_height == 145
    assert t.max_branches == 3
    assert len(t.palette) >= 3
    assert t.palette[0].startswith("#")


def test_theme_custom_palette():
    t = Theme(palette=["#000000", "#ffffff"])
    assert t.palette == ["#000000", "#ffffff"]


def _mol(id_):
    return Molecule(id=id_, smiles="C")


def test_pathway_spec_minimal():
    s = PathwaySpec(
        title="t",
        molecules={"A": _mol("A"), "B": _mol("B")},
        reactions=[ReactionEdge(sources=["A"], targets=["B"])],
    )
    assert s.title == "t"
    assert len(s.molecules) == 2
    assert len(s.reactions) == 1
    assert s.layout is None
    assert s.equation is None
    assert s.main_chain == []


def test_pathway_spec_explicit_layout():
    s = PathwaySpec(
        title="t",
        molecules={"A": _mol("A")},
        reactions=[ReactionEdge(sources=["A"], targets=["A"])],
        layout="linear",
    )
    assert s.layout == "linear"


def test_pathway_spec_is_frozen():
    s = PathwaySpec(
        title="t",
        molecules={"A": _mol("A")},
        reactions=[ReactionEdge(sources=["A"], targets=["A"])],
    )
    with pytest.raises(Exception) as exc_info:  # noqa: PT011
        s.title = "x"  # type: ignore[misc]
    assert "frozen" in str(exc_info.value).lower() or "cannot assign" in str(exc_info.value).lower()
