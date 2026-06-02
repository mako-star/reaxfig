# reaxfig/painter/svg_builder.py
from __future__ import annotations

import base64
import mimetypes
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape


def embed_png_b64(path: str | Path) -> str:
    p = Path(path)
    mime, _ = mimetypes.guess_type(str(p))
    mime = mime or "image/png"
    data = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def make_marker(color: str, marker_id: str) -> str:
    return (
        f'<marker id="{marker_id}" markerWidth="10" markerHeight="10" '
        f'refX="8" refY="3" orient="auto" markerUnits="strokeWidth">'
        f'<path d="M0,0 L0,6 L9,3 z" fill="{xml_escape(color)}"/>'
        f"</marker>"
    )


def make_defs(palette: list[str]) -> str:
    parts = [
        "<defs>",
        '<filter id="card-shadow" x="-10%" y="-10%" width="120%" height="120%">',
        '<feGaussianBlur stdDeviation="1.2"/>',
        '<feOffset dx="0" dy="1" result="offsetblur"/>',
        '<feComponentTransfer><feFuncA type="linear" slope="0.25"/></feComponentTransfer>',
        '<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>',
        "</filter>",
    ]
    for i, color in enumerate(palette):
        parts.append(make_marker(color, f"arrow-main-{i}"))
    parts.append("</defs>")
    return "\n".join(parts)


def make_molecule_card(
    *,
    mol_id: str,
    x: float,
    y: float,
    width: float,
    height: float,
    asset_b64: str,
    color: str,
    label: str,
    formula: str | None = None,
) -> str:
    png_size = int(width * 0.6)
    png_x = x + 10
    png_y = y + 10
    formula_x = x + width - 10
    formula_y = y + 30
    label_x = x + width / 2
    label_y = y + height - 14
    parts = [
        f'<g id="mol-{xml_escape(mol_id)}">',
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" '
        f'rx="6" ry="6" fill="white" stroke="{xml_escape(color)}" '
        f'stroke-width="2" filter="url(#card-shadow)"/>',
        f'<image x="{png_x:.1f}" y="{png_y:.1f}" width="{png_size:.1f}" '
        f'height="{png_size:.1f}" href="{asset_b64}"/>',
    ]
    if formula:
        parts.append(
            f'<text x="{formula_x:.1f}" y="{formula_y:.1f}" '
            f'text-anchor="end" font-size="14" font-weight="bold" '
            f'fill="{xml_escape(color)}">{xml_escape(formula)}</text>'
        )
    parts.append(
        f'<text x="{label_x:.1f}" y="{label_y:.1f}" '
        f'text-anchor="middle" font-size="14" fill="#111">'
        f"{xml_escape(label)}</text>"
    )
    parts.append("</g>")
    return "\n".join(parts)


def make_edge(
    *,
    edge_id: str,
    svg_path_d: str,
    color: str,
    kind: str,
    color_index: int,
    label: str | None = None,
    label_anchor: tuple[float, float] | None = None,
) -> str:
    if kind == "side":
        stroke_dasharray = ' stroke-dasharray="4,3"'
    else:
        stroke_dasharray = ""
    stroke_width = "1.5" if kind == "side" else "2.5"
    parts = [
        f'<g id="edge-{xml_escape(edge_id)}">',
        f'<path d="{xml_escape(svg_path_d)}" fill="none" '
        f'stroke="{xml_escape(color)}" stroke-width="{stroke_width}"'
        f'{stroke_dasharray} marker-end="url(#arrow-main-{color_index})"/>',
    ]
    if label and label_anchor:
        lx, ly = label_anchor
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="12" fill="#444" '
            f'text-anchor="middle">{xml_escape(label)}</text>'
        )
    parts.append("</g>")
    return "\n".join(parts)


def make_step_mark(*, x: float, y: float, number: int, color: str) -> str:
    return (
        f'<g id="step-{number}">'
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="13" font-weight="bold" '
        f'fill="{xml_escape(color)}">Step {number}</text>'
        f"</g>"
    )


def make_title(title: str, canvas_width: float) -> str:
    return (
        f'<text x="{canvas_width / 2:.1f}" y="34" font-size="20" '
        f'font-weight="bold" text-anchor="middle" fill="#111">'
        f"{xml_escape(title)}</text>"
    )
