# tests/unit/test_painter.py
import pytest

from reaxfig.errors import PaintError
from reaxfig.layout import compute_layout
from reaxfig.layout.types import EdgePath, StepMark
from reaxfig.painter import render_svg
from reaxfig.painter.card_theme import CardTheme
from reaxfig.painter.svg_builder import (
    embed_png_b64,
    make_defs,
    make_edge,
    make_molecule_card,
    make_title,
)
from reaxfig.schema import Molecule, PathwaySpec, ReactionEdge, Theme


def test_embed_png_b64_returns_data_uri(tmp_png):
    uri = embed_png_b64(tmp_png)
    assert uri.startswith("data:image/png;base64,")
    assert len(uri) > 50


def test_make_defs_has_markers_per_palette():
    defs = make_defs(["#ff0000", "#00ff00", "#0000ff"])
    assert defs.count("<marker ") == 3
    assert "arrow-main-0" in defs
    assert "arrow-main-2" in defs


def test_make_molecule_card_has_required_elements():
    card = make_molecule_card(
        mol_id="HMF",
        x=10,
        y=20,
        width=190,
        height=145,
        asset_b64="data:image/png;base64,XXX",
        color="#087b78",
        label="HMF",
        formula="C6H6O3",
    )
    assert 'id="mol-HMF"' in card
    assert 'href="data:image/png;base64,XXX"' in card
    assert "HMF" in card
    assert "C6H6O3" in card


def test_make_edge_side_has_dasharray():
    edge = make_edge(
        edge_id="A-X",
        svg_path_d="M0 0 L10 10",
        color="#888",
        kind="side",
        color_index=0,
    )
    assert "stroke-dasharray" in edge


def test_make_edge_main_no_dasharray():
    edge = make_edge(
        edge_id="A-B",
        svg_path_d="M0 0 L10 10",
        color="#222",
        kind="main",
        color_index=0,
    )
    assert "stroke-dasharray" not in edge


def test_make_title_centred():
    t = make_title("My Pathway", 1456)
    assert "My Pathway" in t
    assert 'text-anchor="middle"' in t


def test_render_svg_minimal(tmp_png):
    spec = PathwaySpec(
        title="t",
        molecules={"A": Molecule(id="A", smiles="C", formula="A")},
        reactions=[ReactionEdge(sources=["A"], targets=["A"])],
        main_chain=["A"],
    )
    layout = compute_layout(spec)
    svg = render_svg(spec, layout, {"A": embed_png_b64(tmp_png)})
    assert svg.startswith("<svg")
    assert "</svg>" in svg
    assert 'id="mol-A"' in svg
    assert "data:image/png;base64," in svg


def test_render_svg_uses_palette_color():
    spec = PathwaySpec(
        title="t",
        molecules={"A": Molecule(id="A", smiles="C")},
        reactions=[ReactionEdge(sources=["A"], targets=["A"])],
        main_chain=["A"],
        theme=Theme(palette=["#abcdef"]),
    )
    layout = compute_layout(spec)
    svg = render_svg(spec, layout, {"A": "data:image/png;base64,XXX"})
    assert "#abcdef" in svg


def test_render_svg_no_title_when_disabled():
    from reaxfig.schema import Canvas

    spec = PathwaySpec(
        title="t",
        molecules={"A": Molecule(id="A", smiles="C")},
        reactions=[ReactionEdge(sources=["A"], targets=["A"])],
        main_chain=["A"],
        canvas=Canvas(show_title=False),
    )
    layout = compute_layout(spec)
    svg = render_svg(spec, layout, {"A": "data:image/png;base64,XXX"})
    assert 'y="34"' not in svg


def test_render_svg_unknown_theme_raises_paint_error():
    spec = PathwaySpec(
        title="t",
        molecules={"A": Molecule(id="A", smiles="C")},
        reactions=[ReactionEdge(sources=["A"], targets=["A"])],
        main_chain=["A"],
        theme=Theme(name="nonexistent"),
    )
    layout = compute_layout(spec)
    with pytest.raises(PaintError, match="Unknown theme"):
        render_svg(spec, layout, {"A": "data:image/png;base64,XXX"})


def test_card_theme_render_defs():
    theme = CardTheme()
    defs = theme.render_defs()
    assert "<defs>" in defs
    assert "</defs>" in defs


def test_card_theme_render_molecule_card():
    from reaxfig.layout.types import NodeBox

    theme = CardTheme()
    node = NodeBox(
        mol_id="A",
        x=10,
        y=20,
        width=190,
        height=145,
        role_in_layout="main",
        color_index=0,
        step_index=0,
    )
    mol = Molecule(id="A", smiles="C", label="ALabel", formula="AFormula")
    card = theme.render_molecule_card(node, mol, "data:image/png;base64,XXX", "#ff0000")
    assert 'id="mol-A"' in card
    assert "ALabel" in card
    assert "AFormula" in card
    assert "#ff0000" in card


def test_card_theme_render_edge():
    theme = CardTheme()
    edge = EdgePath(from_id="A", to_id="B", svg_path_d="M0 0 L10 10", kind="main", color_index=0)
    out = theme.render_edge(edge, "#222")
    assert 'id="edge-A-B"' in out
    assert "M0 0 L10 10" in out


def test_card_theme_render_step_mark():
    theme = CardTheme()
    step = StepMark(x=50.0, y=80.0, number=2, color_index=0)
    out = theme.render_step_mark(step, "#333")
    assert "Step 2" in out


def test_card_theme_render_title():
    from reaxfig.schema import Canvas

    theme = CardTheme()
    spec = PathwaySpec(
        title="T",
        molecules={},
        reactions=[],
        canvas=Canvas(width=800),
    )
    out = theme.render_title(spec)
    assert "T" in out
    assert "400" in out
