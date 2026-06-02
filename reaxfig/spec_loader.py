from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Literal, cast

import yaml

from reaxfig.errors import SpecError
from reaxfig.schema import (
    Canvas,
    Molecule,
    PathwaySpec,
    ReactionEdge,
    Theme,
)

_MOL_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_VALID_THEMES = frozenset({"card"})


def load_spec(path: str | Path) -> PathwaySpec:
    p = Path(path)
    if not p.exists():
        raise SpecError(f"Spec 文件不存在: {p}", hint="检查路径是否正确")
    suffix = p.suffix.lower()
    raw = p.read_text(encoding="utf-8")
    if suffix in {".yaml", ".yml"}:
        data = yaml.safe_load(raw)
    elif suffix == ".json":
        data = json.loads(raw)
    else:
        raise SpecError(
            f"Unsupported spec format: '{suffix}'",
            hint="仅支持 .yaml / .yml / .json",
        )
    if not isinstance(data, dict):
        raise SpecError("Spec 根必须是 mapping (dict)", hint="检查 YAML/JSON 顶层结构")
    return PathwaySpec.from_dict(cast(dict[str, object], data))


def validate_spec(spec: PathwaySpec) -> None:
    seen: set[str] = set()
    for mol_id in spec.molecules:
        if mol_id in seen:
            raise SpecError(
                f"molecules 有重复 id: '{mol_id}'", hint="每个 id 只能出现一次"
            )
        seen.add(mol_id)
    for mol_id in spec.molecules:
        if not _MOL_ID_RE.match(mol_id):
            raise SpecError(
                f"id 不合法: '{mol_id}'",
                hint="id 必须匹配 ^[A-Za-z][A-Za-z0-9_]*$",
            )
        mol = spec.molecules[mol_id]
        if mol.smiles is None and mol.asset_path is None:
            raise SpecError(
                f"molecule '{mol_id}' 必须有 smiles 或 asset_path",
                hint="二选一: 填 smiles 走 RDKit 渲染, 或填 asset_path 指向预渲染 PNG",
            )
    referenced: set[str] = set()
    for e in spec.reactions:
        referenced.update(e.sources, e.targets, e.side_products)
    referenced.update(spec.main_chain)
    unknown = referenced - set(spec.molecules)
    if unknown:
        raise SpecError(
            f"引用了未定义的 molecule: {sorted(unknown)}",
            hint="在 molecules 列表中加缺失的 id",
        )
    if not spec.reactions and not spec.equation:
        raise SpecError(
            "spec 缺少至少一条 reaction 或一个 equation",
            hint="添加 reactions 条目, 或用 equation 字段自动推断",
        )
    orphans = set(spec.molecules) - referenced
    if orphans:
        raise SpecError(
            f"未参与任何反应的 molecule: {sorted(orphans)}",
            hint="加 reaction 让它连入网络, 或从 molecules 列表移除",
        )
    if spec.theme.name not in _VALID_THEMES:
        raise SpecError(
            f"theme.name '{spec.theme.name}' 不在已注册主题列表中: {sorted(_VALID_THEMES)}",
            hint=f"目前只支持: {sorted(_VALID_THEMES)}",
        )
    if spec.canvas.width <= 0 or spec.canvas.height <= 0:
        raise SpecError(
            f"canvas 尺寸非法: {spec.canvas.width}x{spec.canvas.height}",
            hint="width / height 必须为正整数",
        )


def build_pathway_spec_from_dict(data: dict[str, object]) -> PathwaySpec:
    d: dict[str, Any] = cast(dict[str, Any], data)
    title = d.get("title")
    if not title or not isinstance(title, str):
        raise SpecError("spec.title 必填且为非空字符串", hint="加 title: '你的路径名'")
    raw_mols = d.get("molecules", [])
    if not isinstance(raw_mols, list) or not raw_mols:
        raise SpecError(
            "spec.molecules 必填且为非空 list", hint="填 [{id: ..., smiles: ...}, ...]"
        )
    molecules: dict[str, Molecule] = {}
    for m in raw_mols:
        if not isinstance(m, dict) or "id" not in m:
            raise SpecError("每个 molecule 必须是 dict 且含 'id'", hint="检查 spec.molecules 项")
        mol_id_obj = m["id"]
        if not isinstance(mol_id_obj, str):
            raise SpecError("molecule id 必须是 string", hint="检查 spec.molecules 项")
        mol = Molecule(
            id=mol_id_obj,
            smiles=m.get("smiles") if isinstance(m.get("smiles"), str) else None,
            label=m.get("label") if isinstance(m.get("label"), str) else None,
            formula=m.get("formula") if isinstance(m.get("formula"), str) else None,
            role=m.get("role") if isinstance(m.get("role"), str) else None,
            asset_path=m.get("asset_path") if isinstance(m.get("asset_path"), str) else None,
        )
        if mol.id in molecules:
            raise SpecError(f"molecules 有重复 id: '{mol.id}'", hint="每个 id 只能出现一次")
        molecules[mol.id] = mol
    raw_reactions = d.get("reactions", [])
    if not isinstance(raw_reactions, list):
        raise SpecError("spec.reactions 必须是 list", hint="填 [{from: [A], to: [B]}, ...]")
    reactions: list[ReactionEdge] = []
    for r in raw_reactions:
        if not isinstance(r, dict):
            raise SpecError("每条 reaction 必须是 dict", hint="格式: {from: [A], to: [B]}")
        if "from" not in r or "to" not in r:
            raise SpecError(
                "每条 reaction 必填 'from' 和 'to'",
                hint="格式: {from: [A], to: [B], side_products: [X]?}",
            )
        from_obj = r["from"]
        to_obj = r["to"]
        if not isinstance(from_obj, list) or not isinstance(to_obj, list):
            raise SpecError(
                "'from' 和 'to' 必须是 list", hint="填 [A, B] 这种形式"
            )
        kind_obj = r.get("kind", "main")
        kind: Literal["main", "branch"]
        if isinstance(kind_obj, str) and kind_obj in ("main", "branch"):
            kind = cast(Literal["main", "branch"], kind_obj)
        else:
            kind = "main"
        sp_obj = r.get("side_products", [])
        reactions.append(
            ReactionEdge(
                sources=[str(x) for x in from_obj],
                targets=[str(x) for x in to_obj],
                label=r.get("label") if isinstance(r.get("label"), str) else None,
                conditions=r.get("conditions") if isinstance(r.get("conditions"), str) else None,
                kind=kind,
                side_products=[str(x) for x in sp_obj] if isinstance(sp_obj, list) else [],
            )
        )
    equation_obj = d.get("equation")
    equation: str | None = equation_obj if isinstance(equation_obj, str) else None
    if equation and not reactions:
        reactions = infer_reactions_from_equation(equation, set(molecules))
    layout_obj = d.get("layout")
    layout: Literal["linear", "convergent"] | None
    if isinstance(layout_obj, str) and layout_obj in ("linear", "convergent"):
        layout = cast(Literal["linear", "convergent"], layout_obj)
    else:
        layout = None
    main_chain_obj = d.get("main_chain", [])
    main_chain: list[str] = (
        [str(x) for x in main_chain_obj] if isinstance(main_chain_obj, list) else []
    )
    canvas_obj = d.get("canvas") or {}
    canvas_dict: dict[str, Any] = (
        cast(dict[str, Any], canvas_obj) if isinstance(canvas_obj, dict) else {}
    )
    theme_obj = d.get("theme") or {}
    theme_dict: dict[str, Any] = (
        cast(dict[str, Any], theme_obj) if isinstance(theme_obj, dict) else {}
    )
    note_obj = d.get("note")
    note: str | None = note_obj if isinstance(note_obj, str) else None
    return PathwaySpec(
        title=title,
        molecules=molecules,
        reactions=reactions,
        main_chain=main_chain,
        layout=layout,
        equation=equation,
        canvas=Canvas(**canvas_dict),
        theme=Theme(**theme_dict),
        note=note,
    )


def infer_reactions_from_equation(
    equation: str, known_ids: set[str]
) -> list[ReactionEdge]:
    if not equation or not equation.strip():
        raise SpecError("equation 不能为空", hint="填 'A -> B' 或 'A + B -> C'")
    steps = [s.strip() for s in equation.split("->")]
    if len(steps) < 2:
        raise SpecError(
            f"equation 缺少 '->': '{equation}'",
            hint="格式: 'A -> B' 或 'A + B -> C'",
        )
    edges: list[ReactionEdge] = []
    for i in range(len(steps) - 1):
        lhs_tokens = [t.strip() for t in steps[i].split("+") if t.strip()]
        rhs_tokens = [t.strip() for t in steps[i + 1].split("+") if t.strip()]
        if not lhs_tokens or not rhs_tokens:
            raise SpecError(
                f"equation 步骤 {i + 1} 缺少 token",
                hint="检查 '->' 两端是否有空 token",
            )
        for tok in lhs_tokens + rhs_tokens:
            if tok not in known_ids:
                raise SpecError(
                    f"equation 出现未知 molecule: '{tok}'",
                    hint=f"在 spec.molecules 加 {{id: '{tok}', smiles: '...'}}",
                )
        edges.append(
            ReactionEdge(
                sources=lhs_tokens,
                targets=[rhs_tokens[0]],
                side_products=rhs_tokens[1:],
            )
        )
    return edges
