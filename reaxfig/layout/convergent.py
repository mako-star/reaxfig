from __future__ import annotations

from reaxfig.errors import LayoutError
from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
from reaxfig.schema import PathwaySpec


def convergent_layout(spec: PathwaySpec) -> LayoutResult:
    theme = spec.theme
    main_w = theme.molecule_width
    main_h = theme.molecule_height
    palette = theme.palette
    title_band = 60 if spec.canvas.show_title else 0
    branch_gap_x = 100

    convergent_edges = [e for e in spec.reactions if len(e.sources) > 1]
    if not convergent_edges:
        raise LayoutError(
            "convergent layout 模式但 spec 没有合流 reaction",
            hint="要么加一条 sources 长度 >1 的 reaction，要么改 layout=linear",  # noqa: RUF001
        )
    if len(convergent_edges) > 1:
        raise LayoutError(
            f"convergent 不支持多合流点（{len(convergent_edges)} 条合流边）",  # noqa: RUF001
            hint="拆成多个 spec 分别 build",
        )
    merge = convergent_edges[0]
    branches = merge.sources
    target = merge.targets[0]
    if len(branches) > theme.max_branches:
        raise LayoutError(
            f"convergent 分支数 {len(branches)} 超过 max_branches={theme.max_branches}",
            hint="减少分支数，或在 spec.theme.max_branches 提高上限",  # noqa: RUF001
        )

    branch_chains: list[list[str]] = []
    for branch_start in branches:
        chain = [branch_start]
        for r in spec.reactions:
            if r.targets and r.targets[0] == chain[0] and len(r.sources) == 1:
                chain.insert(0, r.sources[0])
        branch_chains.append(chain)

    nodes: list[NodeBox] = []
    edges: list[EdgePath] = []
    steps: list[StepMark] = []
    branch_node_by_id: dict[str, NodeBox] = {}
    for bi, chain in enumerate(branch_chains):
        bx = 200 + bi * (main_w + branch_gap_x)
        for ci, mid in enumerate(chain):
            if mid not in spec.molecules:
                continue
            y = title_band + 80 + ci * (main_h + 60)
            nb = NodeBox(
                mol_id=mid,
                x=bx,
                y=y,
                width=main_w,
                height=main_h,
                role_in_layout="main",
                color_index=bi % len(palette),
                step_index=ci,
            )
            nodes.append(nb)
            branch_node_by_id[mid] = nb

    for _bi, chain in enumerate(branch_chains):
        for i in range(len(chain) - 1):
            a, b = chain[i], chain[i + 1]
            if a not in branch_node_by_id or b not in branch_node_by_id:
                continue
            an = branch_node_by_id[a]
            bn = branch_node_by_id[b]
            d = (
                f"M{an.x + an.width / 2:.1f} {an.y + an.height:.1f} "
                f"L{bn.x + bn.width / 2:.1f} {bn.y:.1f}"
            )
            edges.append(
                EdgePath(
                    from_id=a,
                    to_id=b,
                    svg_path_d=d,
                    kind="main",
                    color_index=an.color_index,
                )
            )

    if target in spec.molecules:
        chain_xs = [
            n.x + n.width / 2
            for n in branch_node_by_id.values()
            if n.mol_id in branches
        ]
        if not chain_xs:
            chain_xs = [200.0]
        centre_x = (min(chain_xs) + max(chain_xs)) / 2
        max_branch_y = max(
            (n.y + n.height for n in branch_node_by_id.values()), default=0
        )
        ty = max_branch_y + 100
        target_node = NodeBox(
            mol_id=target,
            x=centre_x - main_w / 2,
            y=ty,
            width=main_w,
            height=main_h,
            role_in_layout="main",
            color_index=0,
            step_index=None,
        )
        nodes.append(target_node)
        branch_node_by_id[target] = target_node

    for branch_start in branches:
        if branch_start not in branch_node_by_id or target not in branch_node_by_id:
            continue
        start_node = branch_node_by_id[branch_start]
        end_node = branch_node_by_id[target]
        sx = start_node.x + start_node.width / 2
        sy = start_node.y + start_node.height
        ex = end_node.x + end_node.width / 2
        ey = end_node.y
        c1x, c1y = sx, sy + (ey - sy) * 0.5
        c2x, c2y = ex, ey - (ey - sy) * 0.5
        d = (
            f"M{sx:.1f} {sy:.1f} "
            f"C{c1x:.1f} {c1y:.1f}, {c2x:.1f} {c2y:.1f}, {ex:.1f} {ey:.1f}"
        )
        edges.append(
            EdgePath(
                from_id=branch_start,
                to_id=target,
                svg_path_d=d,
                kind="convergent",
                color_index=0,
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
