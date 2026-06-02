import pytest

from reaxfig.layout.linear import linear_layout
from reaxfig.schema import Molecule, PathwaySpec, ReactionEdge


def _spec(ids, side_products=None):
    molecules = {i: Molecule(id=i, smiles="C") for i in ids}
    reactions = [ReactionEdge(sources=[ids[i]], targets=[ids[i + 1]]) for i in range(len(ids) - 1)]
    sp = side_products or {}
    for src, side in sp.items():
        molecules[side] = Molecule(id=side, smiles="C", role="side")
        for r in reactions:
            if r.sources == [src]:
                r.side_products.append(side)
    return PathwaySpec(
        title="t",
        molecules=molecules,
        reactions=reactions,
        main_chain=ids,
    )


def test_linear_main_chain_vertical():
    spec = _spec(["A", "B", "C"])
    res = linear_layout(spec)
    nodes_by_id = {n.mol_id: n for n in res.nodes}
    assert nodes_by_id["A"].x == nodes_by_id["B"].x == nodes_by_id["C"].x
    assert nodes_by_id["B"].y > nodes_by_id["A"].y
    assert nodes_by_id["C"].y > nodes_by_id["B"].y


def test_linear_main_chain_evenly_spaced():
    spec = _spec(["A", "B", "C", "D"])
    res = linear_layout(spec)
    ys = [n.y for n in res.nodes if n.role_in_layout == "main"]
    assert ys[1] - ys[0] == pytest.approx(ys[2] - ys[1], abs=0.01)
    assert ys[2] - ys[1] == pytest.approx(ys[3] - ys[2], abs=0.01)


def test_linear_side_product_right_of_main():
    spec = _spec(["A", "B"], side_products={"A": "X"})
    res = linear_layout(spec)
    main_a = next(n for n in res.nodes if n.mol_id == "A")
    side_x = next(n for n in res.nodes if n.mol_id == "X")
    assert side_x.x > main_a.x + main_a.width
    assert side_x.role_in_layout == "side"


def test_linear_edges_count():
    spec = _spec(["A", "B", "C"])
    res = linear_layout(spec)
    main_edges = [e for e in res.edges if e.kind == "main"]
    assert len(main_edges) == 2


def test_linear_steps_count():
    spec = _spec(["A", "B", "C"])
    res = linear_layout(spec)
    assert len(res.steps) == 2


def test_linear_canvas_used_contains_all_nodes():
    spec = _spec(["A", "B", "C", "D"])
    res = linear_layout(spec)
    used_w, used_h = res.canvas_used
    max_x = max(n.x + n.width for n in res.nodes)
    max_y = max(n.y + n.height for n in res.nodes)
    assert used_w >= max_x
    assert used_h >= max_y


def test_compute_layout_dispatches_to_linear():
    from reaxfig.layout import compute_layout

    spec = _spec(["A", "B", "C"])
    res = compute_layout(spec)
    assert len(res.nodes) == 3


def test_compute_layout_explicit_linear():
    from reaxfig.layout import compute_layout

    spec = _spec(["A", "B", "C"])
    spec = spec.__class__(
        title=spec.title,
        molecules=spec.molecules,
        reactions=spec.reactions,
        main_chain=spec.main_chain,
        layout="linear",
    )
    res = compute_layout(spec)
    nodes_by_id = {n.mol_id: n for n in res.nodes}
    assert nodes_by_id["A"].x == nodes_by_id["B"].x == nodes_by_id["C"].x


def test_linear_infer_main_chain_no_reactions_returns_empty():
    from reaxfig.layout.linear import _infer_main_chain
    from reaxfig.schema import PathwaySpec

    spec = PathwaySpec(
        title="t",
        molecules={},
        reactions=[],
    )
    assert _infer_main_chain(spec) == []


def test_linear_side_product_target_not_in_main_chain_skipped():
    from reaxfig.layout import compute_layout
    from reaxfig.schema import Molecule, PathwaySpec, ReactionEdge

    spec = PathwaySpec(
        title="t",
        molecules={
            "A": Molecule(id="A", smiles="C"),
            "B": Molecule(id="B", smiles="C"),
            "X": Molecule(id="X", smiles="C", role="side"),
        },
        reactions=[
            ReactionEdge(sources=["A"], targets=["B"], side_products=["X"]),
            ReactionEdge(sources=["A"], targets=["Z"]),
        ],
        main_chain=["A", "B"],
    )
    res = compute_layout(spec)
    assert any(n.mol_id == "X" for n in res.nodes)
