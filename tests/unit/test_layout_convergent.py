import pytest

from reaxfig.errors import LayoutError
from reaxfig.layout.convergent import convergent_layout
from reaxfig.schema import Molecule, PathwaySpec, ReactionEdge


def _spec(branches, target):
    mol_ids = set()
    for b in branches:
        mol_ids.update(b)
    mol_ids.add(target)
    molecules = {i: Molecule(id=i, smiles="C") for i in mol_ids}
    reactions = []
    for b in branches:
        for i in range(len(b) - 1):
            reactions.append(ReactionEdge(sources=[b[i]], targets=[b[i + 1]]))
    sources = [b[-1] for b in branches]
    reactions.append(ReactionEdge(sources=sources, targets=[target]))
    return PathwaySpec(
        title="t",
        molecules=molecules,
        reactions=reactions,
        layout="convergent",
    )


def test_convergent_two_branches_merge_centered():
    spec = _spec([["A"], ["B"]], "C")
    res = convergent_layout(spec)
    nodes_by_id = {n.mol_id: n for n in res.nodes}
    a, b, c = nodes_by_id["A"], nodes_by_id["B"], nodes_by_id["C"]
    assert c.x == pytest.approx((a.x + b.x) / 2, abs=5)
    assert c.y > a.y
    assert c.y > b.y


def test_convergent_has_convergent_edges():
    spec = _spec([["A"], ["B"]], "C")
    res = convergent_layout(spec)
    ce = [e for e in res.edges if e.kind == "convergent"]
    assert len(ce) == 2
    assert all(e.to_id == "C" for e in ce)


def test_convergent_multi_convergence_raises():
    spec = PathwaySpec(
        title="t",
        molecules={i: Molecule(id=i, smiles="C") for i in ["A", "B", "C", "D", "E", "F"]},
        reactions=[
            ReactionEdge(sources=["A", "B"], targets=["C"]),
            ReactionEdge(sources=["D", "E"], targets=["F"]),
        ],
        layout="convergent",
    )
    with pytest.raises(LayoutError, match="多合流点"):
        convergent_layout(spec)


def test_convergent_too_many_branches_raises():
    spec = _spec([["A"], ["B"], ["D"], ["E"]], "C")
    with pytest.raises(LayoutError, match=r"分支数.*超过"):
        convergent_layout(spec)


def test_convergent_no_convergent_edges_raises():
    from reaxfig.schema import Molecule, PathwaySpec, ReactionEdge

    spec = PathwaySpec(
        title="t",
        molecules={"A": Molecule(id="A", smiles="C"), "B": Molecule(id="B", smiles="C")},
        reactions=[ReactionEdge(sources=["A"], targets=["B"])],
        layout="convergent",
    )
    with pytest.raises(LayoutError, match="没有合流 reaction"):
        convergent_layout(spec)


def test_compute_layout_explicit_convergent_dispatches():
    from reaxfig.layout import compute_layout

    spec = _spec([["A"], ["B"]], "C")
    res = compute_layout(spec)
    ce = [e for e in res.edges if e.kind == "convergent"]
    assert len(ce) == 2


def test_convergent_branch_chain_extends_backwards():
    from reaxfig.schema import Molecule, PathwaySpec, ReactionEdge

    spec = PathwaySpec(
        title="t",
        molecules={
            "P": Molecule(id="P", smiles="C"),
            "A": Molecule(id="A", smiles="C"),
            "B": Molecule(id="B", smiles="C"),
            "C": Molecule(id="C", smiles="C"),
        },
        reactions=[
            ReactionEdge(sources=["P"], targets=["A"]),
            ReactionEdge(sources=["A"], targets=["B"]),
            ReactionEdge(sources=["A", "B"], targets=["C"]),
        ],
        layout="convergent",
    )
    res = convergent_layout(spec)
    nodes_by_id = {n.mol_id: n for n in res.nodes}
    assert "P" in nodes_by_id
    assert "C" in nodes_by_id
