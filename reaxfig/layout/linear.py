from __future__ import annotations

from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
from reaxfig.schema import PathwaySpec


def linear_layout(spec: PathwaySpec) -> LayoutResult:
    theme = spec.theme
    main_w = theme.molecule_width
    main_h = theme.molecule_height
    side_w = theme.side_molecule_width
    side_h = theme.side_molecule_height
    palette = theme.palette
    top_margin = 80
    main_gap_y = 80
    side_offset_x = 60
    title_band = 60 if spec.canvas.show_title else 0

    main_chain = spec.main_chain
    if not main_chain:
        main_chain = _infer_main_chain(spec)

    nodes: list[NodeBox] = []
    edges: list[EdgePath] = []
    steps: list[StepMark] = []

    main_x = 200
    side_x = main_x + main_w + side_offset_x

    main_node_by_id: dict[str, NodeBox] = {}
    for i, mid in enumerate(main_chain):
        if mid not in spec.molecules:
            continue
        y = title_band + top_margin + i * (main_h + main_gap_y)
        nb = NodeBox(
            mol_id=mid,
            x=main_x,
            y=y,
            width=main_w,
            height=main_h,
            role_in_layout="main",
            color_index=i % len(palette),
            step_index=i,
        )
        nodes.append(nb)
        main_node_by_id[mid] = nb

    for i in range(len(main_chain) - 1):
        a, b = main_chain[i], main_chain[i + 1]
        if a not in main_node_by_id or b not in main_node_by_id:
            continue
        a_node = main_node_by_id[a]
        b_node = main_node_by_id[b]
        d = (
            f"M{a_node.x + a_node.width / 2:.1f} {a_node.y + a_node.height:.1f} "
            f"L{b_node.x + b_node.width / 2:.1f} {b_node.y:.1f}"
        )
        edges.append(
            EdgePath(
                from_id=a,
                to_id=b,
                svg_path_d=d,
                kind="main",
                color_index=a_node.color_index,
            )
        )
        steps.append(
            StepMark(
                x=a_node.x - 80,
                y=(a_node.y + a_node.height + b_node.y) / 2,
                number=i + 1,
                color_index=a_node.color_index,
            )
        )

    for edge in spec.reactions:
        if not edge.side_products:
            continue
        if len(edge.sources) != 1 or edge.targets[0] not in main_node_by_id:
            continue
        src = edge.sources[0]
        src_node = main_node_by_id[src]
        ci = src_node.color_index
        sy = src_node.y + main_h / 2 - side_h / 2
        for j, sp_id in enumerate(edge.side_products):
            if sp_id not in spec.molecules:
                continue
            nodes.append(
                NodeBox(
                    mol_id=sp_id,
                    x=side_x,
                    y=sy + j * (side_h + 20),
                    width=side_w,
                    height=side_h,
                    role_in_layout="side",
                    color_index=ci,
                    step_index=None,
                )
            )
            arrow_y = src_node.y + main_h / 2
            d = (
                f"M{src_node.x + src_node.width:.1f} {arrow_y:.1f} "
                f"L{side_x:.1f} {arrow_y:.1f}"
            )
            edges.append(
                EdgePath(
                    from_id=src,
                    to_id=sp_id,
                    svg_path_d=d,
                    kind="side",
                    color_index=ci,
                    label=edge.label,
                )
            )

    max_x = max((n.x + n.width for n in nodes), default=0)
    max_y = max((n.y + n.height for n in nodes), default=0)
    return LayoutResult(
        nodes=nodes,
        edges=edges,
        steps=steps,
        canvas_used=(max_x, max_y),
    )


def _infer_main_chain(spec: PathwaySpec) -> list[str]:
    if not spec.reactions:
        return []
    starts = [r.sources[0] for r in spec.reactions if r.sources]
    if not starts:
        return []
    chain = [starts[0]]
    for r in spec.reactions:
        if r.sources == [chain[-1]]:
            chain.append(r.targets[0])
    return chain
