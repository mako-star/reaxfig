# tests/unit/test_painter.py
from reaxfig.painter.svg_builder import (
    embed_png_b64,
    make_defs,
    make_edge,
    make_molecule_card,
    make_title,
)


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
        mol_id="HMF", x=10, y=20, width=190, height=145,
        asset_b64="data:image/png;base64,XXX",
        color="#087b78", label="HMF", formula="C6H6O3",
    )
    assert 'id="mol-HMF"' in card
    assert 'href="data:image/png;base64,XXX"' in card
    assert "HMF" in card
    assert "C6H6O3" in card


def test_make_edge_side_has_dasharray():
    edge = make_edge(
        edge_id="A-X", svg_path_d="M0 0 L10 10", color="#888",
        kind="side", color_index=0,
    )
    assert "stroke-dasharray" in edge


def test_make_edge_main_no_dasharray():
    edge = make_edge(
        edge_id="A-B", svg_path_d="M0 0 L10 10", color="#222",
        kind="main", color_index=0,
    )
    assert "stroke-dasharray" not in edge


def test_make_title_centred():
    t = make_title("My Pathway", 1456)
    assert "My Pathway" in t
    assert 'text-anchor="middle"' in t
