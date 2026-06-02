# reaxfig 合并设计 spec

- **状态**: Draft (brainstorming approved, awaiting user review)
- **日期**: 2026-06-02
- **作者**: mako-star
- **阶段**: Brainstorming → Spec 写完，待用户审
- **目标读者**: 自己（实施者），未来可能的合作者

---

## 0. 背景与动机

维护两个相邻仓库已一年多，**边界混乱**成为持续痛点：

- `mako-star/smiles-to-3d` 解决"单分子 → PNG/3D"（render 能力），但自己有一个弱版 pathway SVG 生成器（`pathway.py` 397 行），与下游冲突
- `mako-star/reaction-pathway-svg-workflow` 解决"反应路径 → 整合卡片 SVG"（layout 能力），但软依赖上游的 `smiles_to_3d.render.batch_render`（无 pyproject、无 LICENSE、跨平台路径 bug 已知）

下游 README 自称"三件套核心规则"，但 `unified_card_template.py` 实际**不消费模板图输入**，是空话。`sam_roboflow.py` 输出的 `boxlib_roboflow.json` **无人消费**。`hydroxyacetone_convergent.py` 是手写硬编码的特例。三套 pathway 实现（svg / mpl / pptx）功能重叠。`examples/reaction_pathway_equation_only.json` 仍存在但 README 警告"不要暴露 equation-only"——内部规范自相矛盾。

合并为单一产品 **`reaxfig`** 后能解决：

1. **单一 spec 入口**：用户写一份 yaml，端到端 `reaxfig build spec.yaml` 出 SVG
2. **layout / painter 分层**：现在 `unified_card_template.py` 把"算什么位置"和"怎么画"耦合在 375 行内，分层后两者可独立测试 / 扩展
3. **砍掉不消费 / 重叠的代码**：3 套 pathway 实现、4 套 SVG 模板生成器、3 个 thin wrapper scripts、sam_roboflow 全砍
4. **统一的 spec 数据模型**：现在上游 `PathwaySpec`（main_chain + side_fragments 元组）和下游 `PathwaySpec`（Molecule + ReactionEdge + Canvas + Style + LayoutMode）共存，合并后用下游版（含 sources/targets 列表，已支持收敛）

## 0.1 关键决策摘要

| 决策 | 选择 |
|------|------|
| 产品形态 | 单产品、合并仓库 |
| 主用户流 | A：SMILES + 方程 → SVG（端到端） |
| 单分子渲染 | 保留为公开 CLI + Python API |
| 新名字 | `reaxfig` |
| 输入形式 | A：spec 文件（YAML/JSON）唯一 |
| 砍掉清单 | 三件套理念、mpl/pptx 输出、vertical/styled 模板、hydroxyacetone 硬编码、SAM/Roboflow、thin wrapper scripts、老 spec demo 文件 |
| 架构方案 | 2：分层重构（layout engine 介入） |

---

## 1. 架构总览 & 分层职责

### 1.1 数据流

```
┌───────────────────────────────────────────────────────────────┐
│  用户                                                          │
│  └─ pathway.yaml  (molecules + reactions + canvas + style)    │
└───────────────────────────────┬───────────────────────────────┘
                                │ reaxfig build pathway.yaml
                                ▼
        ┌──────────────────────────────────────────┐
        │  spec_loader                              │
        │  YAML/JSON → PathwaySpec (frozen dataclass)│
        │  + 校验 + equation 推断 reactions          │
        └─────────────────────┬────────────────────┘
                              ▼
        ┌─────────────────────────────────┐
        │  render                          │
        │  对每个 mol.smiles 调用 RDKit+    │  ┌─────────────┐
        │  PyMOL，产出 PNG/asset 路径       │◀─│ PyMOL CLI   │
        │  缓存到 outputs/<run>/molecules/  │  └─────────────┘
        │  跳过已有 asset_path 的分子        │
        └─────────────────────┬───────────┘
                              │ PathwaySpec + {mol_id: PNG path}
                              ▼
        ┌─────────────────────────────────┐
        │  layout (纯计算)                  │
        │  根据 spec.layout 选 linear /     │
        │  convergent 算法，输出：           │
        │   - NodeBox[]   (id, x, y, w, h) │
        │   - EdgePath[]  (from, to, d, kind)│
        │   - 无 SVG 字符串                  │
        └─────────────────────┬───────────┘
                              │ LayoutResult
                              ▼
        ┌─────────────────────────────────┐
        │  painter                          │
        │  根据 spec.style.theme 选主题     │
        │  接收 LayoutResult + 资源 PNG，   │
        │  生成 SVG 字符串：                 │
        │   - base64 嵌入 PNG               │
        │   - <marker> 箭头                 │
        │   - 稳定 id（Inkscape 可改）       │
        └─────────────────────┬───────────┘
                              ▼
                       pathway.svg
                       manifest.json
```

### 1.2 各层职责

| 层 | 输入 | 输出 | 不能做 |
|---|------|------|--------|
| `spec_loader` | YAML/JSON 路径 | `PathwaySpec` | 不调 RDKit/PyMOL，不画 SVG |
| `render` | `PathwaySpec` + output_dir | `{mol_id: Path}` PNG 字典 | 不算坐标，不画 SVG |
| `layout` | `PathwaySpec` | `LayoutResult` 纯数据 | 不接触 SVG 字符串、不接触 PNG 二进制 |
| `painter` | `PathwaySpec` + `LayoutResult` + assets | SVG string | 不算位置，不解析 spec |
| `cli` | argv | exit code | 不直接绘 SVG，只串联以上 |

### 1.3 顶层目录

```
reaxfig/
├── pyproject.toml            # 包元数据 + extras
├── LICENSE                   # MIT（继承自 smiles-to-3d）
├── README.md
├── docs/
├── examples/
│   └── openclaw_reacnet/     # 4 个 *_Path 复用
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── smoke/
│   └── snapshot/             # SVG/PathwaySpec snapshots
├── reaxfig/                  # 实际包
│   ├── __init__.py           # 公开 API
│   ├── schema.py
│   ├── spec_loader.py
│   ├── render.py
│   ├── errors.py
│   ├── pipeline.py           # build_pathway() 一站式串联
│   ├── layout/
│   │   ├── __init__.py       # 主分发函数
│   │   ├── types.py
│   │   ├── linear.py
│   │   └── convergent.py
│   ├── painter/
│   │   ├── __init__.py
│   │   ├── registry.py
│   │   ├── card_theme.py     # 当前的 unified_card 风格（默认）
│   │   └── svg_builder.py    # marker / card / arrow 原语
│   └── cli.py
└── scripts/                  # 仅留 generate_all + validate
    ├── generate_all_pathways.py
    └── validate_svgs.py
```

### 1.4 公开 API（`from reaxfig import ...`）

```python
from reaxfig import (
    # 核心数据
    PathwaySpec, Molecule, ReactionEdge, ReactionEdge, Canvas, Theme,
    # 一站式
    build_pathway,           # spec → svg 字符串（内部串起 load→render→layout→paint→write）
    # 子能力（方便嵌入外部工作流）
    load_spec,               # YAML/JSON 路径 → PathwaySpec
    render_molecule,         # 单分子 SMILES → PNG
    batch_render,            # 多 SMILES 批量
    compute_layout,          # PathwaySpec → LayoutResult（re-export 自 reaxfig.layout）
    render_svg,              # (spec, layout, assets) → SVG 字符串（re-export 自 reaxfig.painter）
    # 异常
    ReaxfigError, SpecError, RenderError, LayoutError, PaintError, IOIssue,
)
```

`reaxfig/__init__.py` 仅做 re-export，不放逻辑：

```python
from .schema import PathwaySpec, Molecule, ReactionEdge, Canvas, Theme
from .errors import ReaxfigError, SpecError, RenderError, LayoutError, PaintError, IOIssue
from .spec_loader import load_spec
from .render import render_molecule, batch_render
from .layout import compute_layout
from .painter import render_svg
from .pipeline import build_pathway   # 一站式入口
```

### 1.5 一站式入口 `build_pathway`（`reaxfig/pipeline.py`）

```python
# reaxfig/pipeline.py
from pathlib import Path
from reaxfig import load_spec, render_molecule, compute_layout, render_svg

def build_pathway(
    spec_path: str | Path,
    output_dir: str | Path,
    *,
    do_render: bool = True,
    write_manifest: bool = True,
) -> Path:
    """spec 文件 → 一站式产出 pathway.svg，返回 SVG 路径。

    串联顺序：
      1. load_spec 解析 + 校验
      2. 对每个有 smiles 无 asset_path 的 mol，render_molecule → PNG
      3. compute_layout(spec) → LayoutResult
      4. render_svg(spec, layout, assets) → SVG 字符串
      5. 写入 output_dir/pathway.svg
      6. （可选）写 manifest.json
    """
    spec = load_spec(spec_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = output_dir / "molecules"
    assets = _ensure_assets(spec, assets_dir, do_render=do_render)
    layout = compute_layout(spec)
    svg = render_svg(spec, layout, assets)
    svg_path = output_dir / "pathway.svg"
    svg_path.write_text(svg, encoding="utf-8")
    if write_manifest:
        _write_manifest(spec, layout, assets, output_dir)
    return svg_path
```

`CLI build` 子命令只做 argparse 解析 + 调用 `build_pathway` + 错误信息格式化。

---

## 2. 数据模型

### 2.1 类型定义（`reaxfig/schema.py`）

```python
from dataclasses import dataclass, field
from typing import Literal

LayoutMode = Literal["linear", "convergent"]
Role = Literal["reactant", "intermediate", "product", "side", "catalyst"]
EdgeKind = Literal["main", "branch"]

@dataclass(frozen=True)
class Molecule:
    id: str                           # 必填，唯一
    smiles: str | None = None         # smiles 或 asset_path 必须有其一
    label: str | None = None          # 默认 = id
    formula: str | None = None        # 显示用，比如 "C₆H₆O₃"
    role: Role | None = None          # 仅做信息标记 + legend 分组
    asset_path: str | None = None     # 预渲染 PNG 时填，跳过 render 阶段

    @property
    def display_label(self) -> str:
        return self.label or self.formula or self.id

@dataclass(frozen=True)
class ReactionEdge:
    sources: list[str]                # mol id；len ≥ 1（≥2 即收敛）
    targets: list[str]                # mol id；len ≥ 1（≥2 即分支）
    label: str | None = None          # 渲染在箭头上方
    conditions: str | None = None     # 渲染在箭头下方/旁
    kind: EdgeKind = "main"           # main=粗箭头，branch=虚线
    side_products: list[str] = field(default_factory=list)  # 不在主链但需画卡片的副产物

@dataclass(frozen=True)
class Canvas:
    width: int = 1456
    height: int = 1024
    background: str = "#fbfbf9"
    show_title: bool = True

@dataclass(frozen=True)
class Theme:
    name: str = "card"                # 目前唯一可选；painter 注册表查找
    molecule_width: int = 190
    molecule_height: int = 145
    side_molecule_width: int = 145
    side_molecule_height: int = 108
    font_family: str = "Times New Roman, Times, serif"
    text_color: str = "#111111"
    muted_text_color: str = "#5f6368"
    main_arrow_color: str = "#2c2c2c"
    side_arrow_color: str = "#8a8a8a"
    max_branches: int = 3               # convergent 算法最多分支数
    palette: list[str] = field(default_factory=lambda: [
        "#087b78", "#6652a1", "#9b6616", "#c4554a", "#4d8f8a", "#7a678f",
    ])

@dataclass(frozen=True)
class PathwaySpec:
    title: str
    molecules: dict[str, Molecule]      # by id（构造时从 list 转 dict）
    reactions: list[ReactionEdge]
    main_chain: list[str] = field(default_factory=list)  # 空则从 reactions 推
    layout: LayoutMode | None = None    # None 表示自动推断
    equation: str | None = None
    canvas: Canvas = field(default_factory=Canvas)
    theme: Theme = field(default_factory=Theme)
    note: str | None = None

    @classmethod
    def from_dict(cls, data: dict) -> "PathwaySpec": ...
    def validate(self) -> None: ...
```

### 2.2 YAML 示例（用户面对的样子）

```yaml
title: "HMF → 甲醛 (Formaldehyde) 反应路径"
equation: "HMF -> C3H5O2 + C3HO -> CH2O + C2H3O"  # 可选，能驱动反应推断

molecules:
  - id: HMF
    smiles: OCc1ccc(C=O)o1
    formula: C₆H₆O₃
    role: reactant
  - id: C3H5O2
    smiles: CC(=O)CO
    formula: C₃H₅O₂
    role: intermediate
  - id: CH2O
    smiles: C=O
    formula: CH₂O
    role: product
  - id: C3HO
    smiles: C#CC=O
    formula: C₃HO
    role: side
  - id: C2H3O
    smiles: CC=O
    formula: C₂H₃O
    role: side

# 显式定义（如果不写，由 equation 自动推）
reactions:
  - from: [HMF]
    to: [C3H5O2]
    side_products: [C3HO]
    label: "+ C₃HO"
  - from: [C3H5O2]
    to: [CH2O]
    side_products: [C2H3O]
    label: "+ C₂H₃O"

# 全部可选
layout: linear
canvas: { width: 1456, height: 1024 }
theme:
  name: card
  palette: ["#087b78", "#6652a1", "#9b6616"]
```

### 2.3 与现有下游 schema 的具体差异

| 项 | 现在下游 | 提案 | 理由 |
|----|----------|------|------|
| `LayoutMode` | `"auto" \| "linear" \| "network"` | `"linear" \| "convergent"` + None 表示自动 | 砍了模糊的 "auto" 字面量；"network" 改名为更准确的 "convergent" |
| `Role` | 自由字符串 | 枚举字面量 | 避免拼写错误，给 painter 用于分组/染色 |
| `EdgeKind` | `"main"` 默认无枚举 | `"main" \| "branch"` | 收敛/分支视觉区分需要 |
| `Style` → `Theme` | `Style` | `Theme`，加 `name` + `palette` | 为未来主题切换留口；palette 作为一等公民 |
| `Canvas.title` | bool 字段名歧义 | 改名 `show_title` | 字面意义更清晰 |
| `Molecule.id` 字符 | 任意 | 校验仅 `[A-Za-z0-9_]`（不能含空格/下标） | 解决"`C₆H₆O₃ (HMF)`"做 id 导致 `_safe_name` 改名后反查失败的 bug |
| 推断逻辑 | 在 `from_dict` 里 | 同上但拆为可独立调用的 `infer_reactions_from_equation()` | 测试友好 |

### 2.4 验证规则（`spec.validate()` 必检）

1. `molecules` 非空，id 唯一且匹配 `^[A-Za-z][A-Za-z0-9_]*$`
2. 每个 molecule 必须有 `smiles` 或 `asset_path`
3. 所有 `reactions.{from,to,side_products}` 和 `main_chain` 引用的 id 都在 molecules 里
4. 至少有 1 条 reaction（或能从 equation 推出）
5. `canvas.width/height > 0`
6. `theme.name` 在已注册主题列表里
7. SMILES 在 render 阶段才真正校验（RDKit），spec 阶段不做（避免 schema 强依赖 rdkit）

---

## 3. layout 层

### 3.1 数据类型（`reaxfig/layout/types.py`）

```python
from dataclasses import dataclass
from typing import Literal

NodeRole = Literal["main", "side", "input"]
EdgePathKind = Literal["main", "side", "convergent"]   # 与 §2.1 的 EdgeKind 区分

@dataclass(frozen=True)
class NodeBox:
    mol_id: str
    x: float; y: float            # 左上角
    width: float; height: float
    role_in_layout: NodeRole       # painter 据此选卡片样式
    color_index: int               # 在 palette 中的索引
    step_index: int | None         # 主链序号（side/input 为 None）

@dataclass(frozen=True)
class EdgePath:
    from_id: str
    to_id: str
    svg_path_d: str                # SVG `d` 属性内容，纯几何
    kind: EdgePathKind
    color_index: int
    label: str | None = None
    label_anchor: tuple[float, float] | None = None

@dataclass(frozen=True)
class StepMark:
    x: float; y: float
    number: int                    # "Step 1" 的 1
    title: str | None = None       # 短标题（可选）
    equation_text: str | None = None
    color_index: int = 0

@dataclass(frozen=True)
class LayoutResult:
    nodes: list[NodeBox]
    edges: list[EdgePath]
    steps: list[StepMark]
    canvas_used: tuple[float, float]  # 实际占用宽高（可能 ≤ canvas）
```

> **重要约定**：`EdgePath.svg_path_d` 字符串只是几何（如 `"M100 200 V300"`），painter 才知道要包成 `<path stroke=... marker-end=.../>`。layout 层不知道、不需要知道 `<svg>`、`<marker>`、`base64` 这些字眼。

### 3.2 主分发（`reaxfig/layout/__init__.py`）

```python
def compute_layout(spec: PathwaySpec) -> LayoutResult:
    mode = spec.layout or _auto_detect(spec)
    if mode == "linear":
        from .linear import linear_layout
        return linear_layout(spec)
    if mode == "convergent":
        from .convergent import convergent_layout
        return convergent_layout(spec)
    raise ValueError(f"Unknown layout: {mode}")

def _auto_detect(spec: PathwaySpec) -> LayoutMode:
    if any(len(e.sources) > 1 for e in spec.reactions):
        return "convergent"
    return "linear"
```

### 3.3 linear 算法

适用于"主链一条直路 + 每步旁挂副产物"，覆盖 4 个 example 里的 3 个。

```
1. 主链卡片：等距纵向排列在左列
   y_i = top_margin + i * (card_h + gap)
   每张卡片配 palette[i % len(palette)] 的颜色

2. 主链箭头：相邻卡片之间的竖直箭头（粗，实线）

3. 副产物卡片：在对应主链卡片右侧适当位置
   x_side = main_x + main_w + side_gap

4. 副产物箭头：从主箭头中点水平指向副产物卡片（细，虚线）

5. step label + equation box：在主箭头左侧放 "Step N"，
   右侧放"反应方程片段"小卡片

6. canvas_used = 实际用到的右下角
```

### 3.4 convergent 算法

适用于"多条分支先各自向下、最后合流到一个终点"。当前 `hydroxyacetone_convergent.py` 是手写硬编码版本，本算法把它一般化。

```
输入：spec.reactions 中至少一条 edge 的 len(sources) > 1
判定为收敛点的节点：被作为某 edge.targets 且其 edge.sources >1 的节点

1. 识别"合流节点"集合 M = { edge.targets[0] for edge in spec.reactions if len(edge.sources) > 1 }
2. 对每个合流节点 m，反推参与合流的分支（DFS 回溯 sources）
3. 把分支按横向位置铺开（等宽分布），每条分支内部纵向 linear 布局
4. 合流点放在所有分支的下方中心
5. 用贝塞尔曲线（C 命令）从每条分支末端绘制汇聚到合流点

简化版：仅支持单一合流点 + 至多 N 条等深度分支（N 由 spec.theme.max_branches 限制，默认 3）
更复杂的情况留 "network" 后续算法的位置
```

### 3.5 边界 & 限制

| 情况 | linear | convergent | 备注 |
|------|--------|-----------|------|
| 单链 A→B→C | ✅ | (可用但浪费) | 自动选 linear |
| A→B + C (分支) | ✅（side_products）| - | linear |
| A + B → C (收敛) | ❌ | ✅ | auto-detect 触发 convergent |
| 多合流点 | ❌ | ⚠️ 限 1 | 多合流点暂时报错"not supported yet, try splitting your spec" |
| 完全图状网络 | ❌ | ❌ | 留给未来 network 算法（不在本次范围） |

### 3.6 测试切入点

- `linear_layout` 单测：给定固定 spec → 断言 NodeBox 的 (x, y) 在容差内
- `convergent_layout` 单测：HMF 羟基丙酮 spec → 断言收敛贝塞尔的关键控制点
- 这些测试不需要 PyMOL，不需要 SVG diff，运行毫秒级

---

## 4. painter 层 + 主题

### 4.1 入口（`reaxfig/painter/__init__.py`）

```python
from reaxfig.schema import PathwaySpec
from reaxfig.layout.types import LayoutResult

def render_svg(
    spec: PathwaySpec,
    layout: LayoutResult,
    assets: dict[str, str],   # mol_id -> PNG 文件路径（base64 嵌入）
) -> str:                      # 完整 SVG 字符串
    theme = _load_theme(spec.theme.name)
    return theme.render(spec, layout, assets)


def _load_theme(name: str) -> "Theme":
    if name == "card":
        from .card_theme import CardTheme
        return CardTheme()
    # "minimal" 等其他主题留待 v0.3，本期 registry 中未注册
    raise ValueError(f"Unknown theme: {name}")
```

### 4.2 主题抽象（`reaxfig/painter/base.py`）

```python
class Theme(Protocol):
    name: str
    def render(self, spec, layout, assets) -> str: ...
    def render_molecule_card(self, node: NodeBox, mol: Molecule,
                             asset_b64: str) -> str: ...
    def render_edge(self, edge: EdgePath) -> str: ...
    def render_step_mark(self, step: StepMark) -> str: ...
    def render_defs(self) -> str: ...   # <marker>、<filter>、<symbol>
    def render_title(self, spec) -> str: ...
```

每张 SVG 都由以下五段拼装：

```
<svg ...>
  <defs>...</defs>          # marker 箭头、卡片阴影 filter、symbol
  <rect ... background/>     # canvas 背景
  <g class="cards">...cards...</g>
  <g class="edges">...edges...</g>
  <g class="labels">...steps + title...</g>
</svg>
```

### 4.3 默认主题 `card`（`reaxfig/painter/card_theme.py`）

直接对应当前下游 `unified_card_template.py` 的视觉风格，避免重新设计画风。

```python
class CardTheme:
    name = "card"
    def render(self, spec, layout, assets) -> str:
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {spec.canvas.width} {spec.canvas.height}" '
            f'width="{spec.canvas.width}" height="{spec.canvas.height}">',
            self._defs(),
            f'<rect width="100%" height="100%" fill="{spec.canvas.background}"/>',
        ]
        if spec.canvas.show_title:
            parts.append(self._title(spec))
        # z-order: 卡片先、箭头后、step 标记最上
        parts.append('<g class="cards">')
        for n in layout.nodes:
            mol = spec.molecules[n.mol_id]
            parts.append(self._card(n, mol, assets[n.mol_id]))
        parts.append('</g>')
        parts.append('<g class="edges">')
        for e in layout.edges:
            parts.append(self._edge(e, spec.theme))
        parts.append('</g>')
        parts.append('<g class="step-marks">')
        for s in layout.steps:
            parts.append(self._step(s, spec.theme))
        parts.append('</g>')
        parts.append('</svg>')
        return '\n'.join(parts)
```

#### 4.3.1 卡片内部布局

```
┌──────────────────────────┐
│   ┌────────────┐         │
│   │  molecule  │  C₆H₆O₃ │   ← PNG（顶左）+ formula pill（顶右）
│   │    PNG     │         │
│   └────────────┘         │
│        HMF                │   ← 标签（卡片底部居中）
└──────────────────────────┘
```

- 卡片边框色 = `palette[color_index]`，粗细 2px
- 副产物卡片 = 同结构但更小（`side_molecule_*` 字段控制）
- 角色标记（可选）：左上角小色块按 `role` 分组

#### 4.3.2 箭头（`_edge`）

- `kind=main`：粗实线，主色
- `kind=side`：细虚线，灰色
- `kind=convergent`：贝塞尔曲线（`svg_path_d` 已含 C 命令），主色，弧度由 layout 决定

箭头末端用 `<marker id="arrow-{color_index}">`，每个主色生成一个 marker。

#### 4.3.3 `<defs>` 内容

```xml
<defs>
  <marker id="arrow-main" markerWidth="10" markerHeight="10" refX="8" refY="3"
          orient="auto" markerUnits="strokeWidth">
    <path d="M0,0 L0,6 L9,3 z" fill="currentColor"/>
  </marker>
  <marker id="arrow-side" .../>
  <filter id="card-shadow" x="-10%" y="-10%" width="120%" height="120%">
    <feGaussianBlur stdDeviation="1.2"/>
    <feOffset dx="0" dy="1" result="offsetblur"/>
    <feComponentTransfer><feFuncA type="linear" slope="0.25"/></feComponentTransfer>
    <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>
```

#### 4.3.4 PNG 嵌入

```python
import base64, mimetypes
def _embed(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    mime = mime or "image/png"
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"
```

输出 SVG 自包含、Inkscape 可打开、浏览器可预览、PDF 转换无外部依赖。

### 4.4 主题注册表（`reaxfig/painter/registry.py`）

```python
THEMES: dict[str, type[Theme]] = {
    "card": CardTheme,
    # "minimal": MinimalTheme,  # 未来
}

def get_theme(name: str) -> Theme:
    if name not in THEMES:
        raise ValueError(f"Unknown theme: {name}. "
                         f"Available: {sorted(THEMES.keys())}")
    return THEMES[name]()
```

### 4.5 公开扩展点

- 用户在 conftest / 自定义脚本里 `THEMES["my_lab"] = MyLabTheme` 即可注册
- 主题类是无状态的（仅吃 spec+layout 算字符串），可单测

### 4.6 已知问题回避

- **不消费模板图**（README 那句"三件套"是空话）：我们直接程序生成，不要求用户提供 SVG 模板
- **稳定的 element id**：`mol-{id}`、`edge-{from}-{to}`，让用户能二次用 Inkscape 调

---

## 5. CLI 表面

### 5.1 入口点

```toml
# pyproject.toml
[project.scripts]
reaxfig = "reaxfig.cli:main"
```

合并后 **只保留这一个入口**，删掉下游 `reaction_pathway.cli`。

### 5.2 命令结构

```
reaxfig <子命令> [选项]
```

### 5.3 `build`（主路径）

```bash
reaxfig build [options] SPEC
```

| 选项 | 缩写 | 说明 | 默认 |
|------|------|------|------|
| `--output-dir` | `-o` | 输出目录 | `./out/<spec_stem>/` |
| `--format` | | 输出格式 `svg`（仅此一） | `svg` |
| `--render` | | 渲染缺失的分子（用 PyMOL） | `true` |
| `--no-render` | | 跳过 PyMOL（用现有 asset_path） | |
| `--manifest` | | 是否写 `manifest.json` | `true` |
| `--log-level` | | `debug`/`info`/`warn`/`error` | `info` |

**端到端一行：**

```bash
reaxfig build examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml
# → ./out/HMF_Formaldehyde_Path/pathway.svg
# → ./out/HMF_Formaldehyde_Path/manifest.json
# → ./out/HMF_Formaldehyde_Path/molecules/HMF.png ...
```

### 5.4 `render`（单分子，复用上游）

```bash
reaxfig render SMILES [SMILES ...] [options]
```

保留上游 `smiles-render render` 的能力，多 SMILES 批量。

| 选项 | 说明 |
|------|------|
| `-o, --output` | PNG 输出目录（自动建） |
| `--size` | 像素边长（默认 480） |
| `--no-label` | 不画公式标签 |
| `--existing` | 已存在则跳过 |

### 5.5 `validate`

```bash
reaxfig validate SPEC
```

不渲染、不输出 SVG，仅：
1. 解析 spec
2. 跑 `PathwaySpec.validate()`
3. 跑 layout 算法（确保不出错）
4. 打印 OK / 错误位置

CI 可用：`reaxfig validate path/to/spec.yaml && echo ok`

### 5.6 `info`

```bash
reaxfig info SPEC
```

打印 spec 的：标题、分子数、反应数、layout 模式、推算的 canvas_used 尺寸——不画 SVG。

### 5.7 退出码

| 码 | 含义 |
|----|------|
| 0 | 成功 |
| 1 | spec 错误（验证失败、缺字段） |
| 2 | render 失败（PyMOL 不可用、SMILES 解析失败） |
| 3 | 写入失败（权限、磁盘满） |
| 64 | 用法错误（argparse 默认） |
| 99 | 内部错误（不变量被破坏） |

### 5.8 错误信息风格

```text
$ reaxfig build spec.yaml
ERROR [render] molecules.HMF.smiles: RDKit 无法解析 SMILES 'OCc1xyz...'
  提示: 检查 spec.yaml 的 smiles 字段是否含非 SMILES 字符（空格、中文标点、错位括号等）
ERROR [render] molecules.C3HO: PyMOL 二进制 'pymol' 不可用
  提示: 安装 PyMOL 或在 spec.molecules.C3HO.asset_path 提供预渲染 PNG
exit code: 2
```

- 第一行：错误位置 + 原因
- 第二行：可读解释 + 修复建议
- 不堆栈（debug 模式下用 `reaxfig --log-level=debug build ...` 才会显示）

### 5.9 删掉的 CLI 表面

- ❌ `smiles-render batch` → 合并为 `reaxfig render SMILES...`
- ❌ `smiles-render pathway` → 用 `reaxfig build spec.yaml` 替代（功能更全）
- ❌ `reaction-pathway-cli from_assets` → 表达力弱于 `build`，砍
- ❌ `reaction-pathway-cli from_readme` → 输入是 spec 不是 README
- ❌ `reaction-pathway-cli main` → 改名为 `reaxfig build`
- ❌ `validate_unified_svgs.py` → 合并到 `reaxfig build` 的内置 SVG XML 校验

### 5.10 `--help` 样式

```
$ reaxfig build --help
usage: reaxfig build [-o OUTPUT_DIR] [--no-render] [--manifest] SPEC

positional:
  SPEC                   path to pathway spec (yaml or json)

options:
  -o, --output-dir DIR   output directory (default: ./out/<stem>/)
  --no-render            skip molecule rendering, use asset_path as-is
  --manifest             write manifest.json (default: true)
  --log-level LEVEL      debug|info|warn|error (default: info)
  -h, --help             show this help
```

---

## 6. 迁移计划

### 6.1 仓库选型

**决定**：新建 `github.com/mako-star/reaxfig`。两个旧仓库保留只读，添加 ARCHIVE 公告：

- 在 `smiles-to-3d` README 顶部加：
  > **本仓库已归档，新项目已迁至 [mako-star/reaxfig](https://github.com/mako-star/reaxfig)。`pip install reaxfig` 替代 `pip install smiles-to-3d`。**
- 同上在 `reaction-pathway-svg-workflow` README 顶部加。
- 在 GitHub 端设 Archive（Settings → Archive this repository），**不删**，让旧链接仍然可访问。

### 6.2 工作树迁移脚本

```bash
# 1. 准备
mkdir /tmp/merge && cd /tmp/merge
git clone https://github.com/mako-star/smiles-to-3d.git upstream_render
git clone https://github.com/mako-star/reaction-pathway-svg-workflow.git upstream_pathway
git clone https://github.com/mako-star/reaxfig.git target   # 预先建好空仓库

cd target
git checkout -b feat/initial-merge

# 2. 搬上游 Render 能力
mkdir -p reaxfig
cp -r ../upstream_render/smiles_to_3d/{__init__.py,render.py,cli.py} reaxfig/   # cli 后面重写
# 上游 pathway*.py / scripts/* 不搬，砍
cp ../upstream_render/LICENSE ./LICENSE
cp ../upstream_render/pyproject.toml ./pyproject.toml
# 改 pyproject.toml: name=reaxfig, scripts={reaxfig="reaxfig.cli:main"}, 删 mpl/pptx extras
cp -r ../upstream_render/examples examples/_basic_render
# 只保留 basic_render.py，删 pathway_demo.py、spec_example.yaml

# 3. 搬下游 Spec + Examples
cp ../upstream_pathway/reaction_pathway/schema.py reaxfig/schema.py  # 按 §2 调整
cp -r ../upstream_pathway/examples/openclaw_reacnet examples/
# 删 examples/openclaw_reacnet/*/generated_spec.json
# 重写每个 *_Path/ 下的 README，去掉 hydroxyacetone 等老 spec 引用

# 4. 删不要的东西（在 target 里删，不要碰 upstream 源仓）
rm -f reaxfig/pathway_mpl.py reaxfig/pathway_pptx.py
# 注：上一步 cp 只搬了必要的 3 个文件，unified_card_template.py 等压根没进 target，无需 rm

# 5. 写新文档
# README.md, docs/{installation,faq,spec-format,workflow,themes,architecture}.md
# CHANGELOG.md 首条 0.1.0-merge 写明从哪两个仓库来

# 6. 提交
git add -A
git commit -m "feat: initial merge of smiles-to-3d and reaction-pathway-svg-workflow"
git push -u origin feat/initial-merge
```

### 6.3 产物对照（用户视角"我原来用什么 → 现在用什么"）

| 旧用法 | 新用法 | 备注 |
|--------|--------|------|
| `pip install smiles-to-3d` | `pip install reaxfig` | 上游 PyPI 名必须释放 |
| `from smiles_to_3d import smiles_to_png` | `from reaxfig import render_molecule` | 兼容 shim 留 v0.2 评估 |
| `smiles-render render <smiles>` | `reaxfig render <smiles>` | |
| `smiles-render batch` | `reaxfig render <s1> <s2> ...` | 多 SMILES 合并 |
| `smiles-render pathway spec.yaml` | `reaxfig build spec.yaml` | |
| `python -m reaction_pathway path/to/assets` | `reaxfig build spec.yaml` | |
| `python -m reaction_pathway sam_roboflow` | 砍 | 没人消费 boxlib_roboflow.json |
| `python stitch_reaction_pathway.py` | 砍 | 改为 `reaxfig build` 内置 stitch |
| `templates/pathway-template.svg` | 砍 | 不再用模板图 |

### 6.4 文档迁移

| 旧 | 新 |
|----|-----|
| `smiles-to-3d/docs/spec-format.md` | `reaxfig/docs/spec-format.md`（合并下游版，**下游版是基础**） |
| `smiles-to-3d/docs/installation.md` | `reaxfig/docs/installation.md`（保留 + 加 PyMOL 安装提示） |
| `smiles-to-3d/docs/workflow.md` | 砍（被 README 主体吸收） |
| `smiles-to-3d/docs/faq.md` | `reaxfig/docs/faq.md`（合并上下游 FAQ） |
| `reaction-pathway-svg-workflow/README.md` | 拆成 `reaxfig/docs/{architecture,themes,examples}.md` + README 段落 |
| `reaction-pathway-svg-workflow/requirements.txt` | 改 `reaxfig/pyproject.toml` extras |

### 6.5 License & 版权

- 沿用 MIT（上游 `smiles-to-3d` 是 MIT）
- NOTICE 文件：致谢两个原仓库作者（用户自己就是原作者）
- 下游 `reaction-pathway-svg-workflow` 没有 LICENSE 文件——**用户的代码就是用户的**，合并时补 MIT 即可

### 6.6 发布策略

| 版本 | 内容 | 时机 |
|------|------|------|
| `0.1.0-merge` | 上述迁移 + 新架构首版 | 迁移 PR 完成 |
| `0.2.0` | 加测试 + 4 example 全跑通 + CI 绿 | 1-2 周后 |
| `0.3.0` | 加 `minimal` 主题、`network` 算法（如果做） | 视需求 |
| `1.0.0` | API 稳定、文档齐、PyPI 收录 | 远期 |

### 6.7 迁移期"双发"

合并后 **1 个月** 内，PyPI 上同时挂：
- `smiles-to-3d`（旧包，加一个 `DeprecationWarning` 提示用 reaxfig）
- `reaxfig`（新包）

旧包只发一个 `0.4.0-deprecated` 标签，README 顶部红字："已迁移到 reaxfig"。

### 6.8 风险点

- 旧 `smiles-render` 用户的 `from smiles_to_3d import ...` 代码会立即断。**不在 `reaxfig` 里提供兼容 shim**（避免架构污染）；用 changelog + 邮件通知的方式告知
- PyMOL 不可用的 CI 环境：保证 `reaxfig build --no-render spec.yaml` 能跑（跳过 RDKit+PyMOL 步骤，仅用 spec 中给的 asset_path），这样 CI 不依赖 PyMOL
- 旧 `examples/openclaw_reacnet/*/generated_spec.json` 含违规 id（`C₆H₆O₃ (HMF)`）——本设计 §2 要求 id 匹配 `^[A-Za-z][A-Za-z0-9_]*$`，迁移时手工改：把这种"带公式的 id"拆成 `id: HMF, formula: C₆H₆O₃`

---

## 7. 测试策略

> 当前两个仓库**零测试**。重写是补齐测试的最佳时机。**测试金字塔**：
> 底层 单元测试（快、纯函数）→ 中层 集成测试（端到端，无 PyMOL）→ 上层 烟雾测试（带 PyMOL，可选）

### 7.1 单元测试（`tests/unit/`，毫秒级，CI 必跑）

#### 7.1.1 schema / spec_loader（`tests/unit/test_schema.py`）

```python
def test_molecule_id_must_be_safe():
    with pytest.raises(ValueError, match="id 不合法"):
        PathwaySpec.from_dict({
            "title": "t", "molecules": [{"id": "C₆H₆O₃ (HMF)", "smiles": "c1ccccc1"}],
            "reactions": [{"from": ["C₆H₆O₃ (HMF)"], "to": ["x"]}],
        })

def test_molecule_requires_smiles_or_asset_path():
    with pytest.raises(ValueError, match="smiles 或 asset_path"):
        PathwaySpec.from_dict({
            "title": "t", "molecules": [{"id": "A"}],
            "reactions": [{"from": ["A"], "to": ["B"]}],
        })

def test_reaction_refs_must_exist():
    with pytest.raises(ValueError, match="references missing"):
        PathwaySpec.from_dict({
            "title": "t",
            "molecules": [{"id": "A", "smiles": "C"}],
            "reactions": [{"from": ["A"], "to": ["B"]}],
        })

def test_equation_inference():
    spec = PathwaySpec.from_dict({
        "title": "t", "equation": "A -> B + C",
        "molecules": [
            {"id": "A", "smiles": "C"},
            {"id": "B", "smiles": "CC"},
            {"id": "C", "smiles": "CCC"},
        ],
    })
    assert len(spec.reactions) == 1
    assert spec.reactions[0].sources == ["A"]
    assert spec.reactions[0].targets == ["B"]
    assert spec.reactions[0].side_products == ["C"]
```

#### 7.1.2 layout（`tests/unit/test_layout_*.py`）

```python
# tests/unit/test_layout_linear.py
def test_linear_layout_stacks_main_chain_vertically():
    spec = _spec_with_chain(["A", "B", "C", "D"])
    result = compute_layout(spec)
    xs = {n.mol_id: n.x for n in result.nodes}
    ys = {n.mol_id: n.y for n in result.nodes}
    assert len({xs.values()}) == 1          # 同一列
    assert ys["B"] > ys["A"]
    assert ys["C"] > ys["B"]
    assert ys["D"] > ys["C"]
    assert (ys["B"] - ys["A"]) == pytest.approx(ys["C"] - ys["B"], abs=0.01)

def test_linear_layout_places_side_products_right_of_main():
    spec = _spec_with_side_product("A", side_id="X")
    result = compute_layout(spec)
    main_a = next(n for n in result.nodes if n.mol_id == "A")
    side_x = next(n for n in result.nodes if n.mol_id == "X")
    assert side_x.x > main_a.x + main_a.width

# tests/unit/test_layout_convergent.py
def test_convergent_layout_merges_into_centered_node():
    spec = _spec_with_convergence(["A", "B"], target="C")
    result = compute_layout(spec)
    c = next(n for n in result.nodes if n.mol_id == "C")
    a = next(n for n in result.nodes if n.mol_id == "A")
    b = next(n for n in result.nodes if n.mol_id == "B")
    assert c.x == pytest.approx((a.x + b.x) / 2, abs=5)
    convergent_edges = [e for e in result.edges if e.kind == "convergent"]   # 这里 e 是 EdgePath，kind 属 EdgePathKind
    assert len(convergent_edges) == 2
    assert all("C" in e.svg_path_d for e in convergent_edges)
```

#### 7.1.3 painter（`tests/unit/test_painter.py`）

```python
def test_svg_is_self_contained_xml():
    spec, layout, assets = _minimal_card_spec()
    svg = render_svg(spec, layout, assets)
    assert svg.startswith("<?xml") or svg.startswith("<svg")
    assert "</svg>" in svg
    assert "data:image/png;base64," in svg

def test_svg_has_stable_ids():
    spec, layout, _ = _minimal_card_spec()
    svg = render_svg(spec, layout, _png_assets())
    assert 'id="mol-A"' in svg
    assert 'id="edge-A-B"' in svg

def test_theme_registry_unknown_raises():
    spec = _spec_with_theme("nonexistent")
    layout = compute_layout(spec)
    with pytest.raises(ValueError, match="Unknown theme"):
        render_svg(spec, layout, {})
```

### 7.2 集成测试（`tests/integration/`，秒级，CI 跑）

```python
# tests/integration/test_end_to_end.py
@pytest.mark.parametrize("spec_path", [
    "examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml",
    "examples/openclaw_reacnet/HMF_to_Formaldehyde/spec.yaml",
    "examples/openclaw_reacnet/Acetone_Pathway/spec.yaml",
    "examples/openclaw_reacnet/Glycolaldehyde_Pathway/spec.yaml",
])
def test_build_with_assets_no_pymol(tmp_path, spec_path):
    """给所有 molecule 配 asset_path（指向预先 commit 的 PNG），跳过 PyMOL。"""
    out = tmp_path
    subprocess.check_call(["reaxfig", "build", spec_path, "-o", str(out)])
    svg = out / "pathway.svg"
    assert svg.exists()
    assert (out / "manifest.json").exists()
    from xml.etree import ElementTree as ET
    root = ET.fromstring(svg.read_text())
    assert root.tag.endswith("svg")

def test_validate_subcommand_exits_zero():
    spec = "examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml"
    r = subprocess.run(["reaxfig", "validate", spec], capture_output=True)
    assert r.returncode == 0
    assert b"OK" in r.stdout
```

> **关键 trick**：在仓库里 `examples/*/assets/*.png` 提交 4 个 example 用的预渲染 PNG（生成自 PyMOL，check-in 一次），CI 不需要 PyMOL 也能跑端到端。

### 7.3 烟雾测试（`tests/smoke/`，本地 / nightly）

```python
@pytest.mark.skipif(shutil.which("pymol") is None, reason="PyMOL not installed")
def test_render_real_smiles(tmp_path):
    png = tmp_path / "benzene.png"
    r = subprocess.run(["reaxfig", "render", "c1ccccc1", "-o", str(tmp_path)],
                       capture_output=True)
    assert r.returncode == 0
    assert png.exists()
    assert png.stat().st_size > 16_000   # 不是空白
```

跑在 GitHub Actions nightly job + 本地 `tox -e smoke`（手动）。

### 7.4 Snapshot 测试

对 4 个 example 的 SVG 产物做 snapshot（仅在 `--snapshot-update` 时更新）：

```python
# tests/unit/test_snapshots.py
@pytest.mark.parametrize("spec_path", EXAMPLE_SPECS)
def test_svg_snapshot(spec_path, snapshot):
    spec = load_spec(spec_path)
    layout = compute_layout(spec)
    svg = render_svg(spec, layout, _png_assets_for(spec))
    normalized = re.sub(r'data:image/png;base64,[^"]+', 'data:PNG_BLOB', svg)
    assert normalized == snapshot(spec_path.stem + ".svg")
```

首版产出手工 review 接受；之后改 layout/painter 必看 diff。

### 7.5 CI 配置（`.github/workflows/ci.yml`）

```yaml
jobs:
  unit-and-integration:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: pip install -e ".[dev]"
      - run: pytest tests/unit tests/integration -v --cov=reaxfig
      - run: reaxfig validate examples/openclaw_reacnet/*/spec.yaml
  smoke:
    runs-on: ubuntu-latest
    if: github.event.schedule
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e ".[dev]"
      - run: conda install -c conda-forge pymol-open-source
      - run: pytest tests/smoke -v
```

### 7.6 覆盖率目标

| 模块 | 目标 |
|------|------|
| `schema.py` | 100% |
| `spec_loader.py` | 100% |
| `layout/` | 95% |
| `render.py` | 80%（PyMOL 失败分支用 mock） |
| `painter/` | 90% |
| `cli.py` | 80% |

`pytest --cov=reaxfig --cov-fail-under=85` 写在 CI 里。

### 7.7 测试基础设施

- `pytest` + `pytest-cov` + `pytest-parametrize` + `syrupy`（snapshot）
- `tox`：`tox -e py311, py312, lint`
- pre-commit：`ruff check`, `ruff format`, `mypy reaxfig/`
- 故意**不**用 `unittest`：保持简洁

---

## 8. 错误处理与边缘情况

### 8.1 错误分类

| 类别 | 子类 | 退出码 | 例子 |
|------|------|--------|------|
| **用户输入错误** | spec 解析失败、字段缺失、id 不合法、引用未知 id | 1 | `molecules.HMF.smiles` 缺 |
| **环境错误** | PyMOL 不在 PATH、磁盘满、文件权限不够 | 2 | `pymol: command not found` |
| **运行时错误** | RDKit 解析 SMILES 失败、布局算法内部异常 | 2 | `RDKit ERROR: SMILES parse` |
| **内部错误** | 不变量被破坏（应是 bug 而非配置） | 99 | 防御性 assert 触发 |

### 8.2 错误信息格式

```text
ERROR [<阶段>] <定位>: <原因>
  提示: <可执行修复建议>
```

**阶段** 字符串：

- `spec` — spec_loader 阶段
- `render` — render 阶段（PyMOL/RDKit）
- `layout` — layout 计算
- `paint` — painter 生成 SVG
- `io` — 文件写入

**示例**：

```
ERROR [spec] molecules.HMF.smiles: 不合法的 id 'C₆H₆O₃ (HMF)'
  提示: id 必须匹配 ^[A-Za-z][A-Za-z0-9_]*$。把 id 改为 'HMF'，formula 单独存于 'C₆H₆O₃'
ERROR [spec] reactions[2].to[0]: 引用了未定义的 molecule 'X'
  提示: 在 molecules 列表中加 {id: "X", smiles: "..."}
ERROR [render] molecules.C3HO: PyMOL 二进制 'pymol' 不在 PATH
  提示: 1) 安装 PyMOL: conda install -c conda-forge pymol-open-source
        2) 或在 spec.molecules.C3HO.asset_path 提供预渲染 PNG
        3) 或用 --no-render 跳过所有分子的渲染
ERROR [render] molecules.C3HO: RDKit 无法解析 SMILES 'OCc1xyz...'
  提示: 检查 SMILES 字符串是否有非 SMILES 字符（空格、中文标点、全角符号、错位括号）
ERROR [layout] reactions[1].sources: 不支持多合流点（检测到 2 个合流节点 C 和 D）
  提示: 把 spec 拆成两个 spec，分别 build；或合并为单合流点
ERROR [io] 写入 SVG 到 /readonly/out.svg: PermissionError
  提示: 换个可写目录: reaxfig build spec.yaml -o ./out
```

### 8.3 异常体系（`reaxfig/errors.py`）

```python
class ReaxfigError(Exception):
    """所有 reaxfig 异常的基类。"""
    stage: str = "general"
    exit_code: int = 1

    def __init__(self, message: str, hint: str | None = None):
        self.message = message
        self.hint = hint
        super().__init__(message)

    def format(self) -> str:
        msg = f"ERROR [{self.stage}] {self.message}"
        if self.hint:
            msg += f"\n  提示: {self.hint}"
        return msg

class SpecError(ReaxfigError):
    stage = "spec"
    exit_code = 1

class RenderError(ReaxfigError):
    stage = "render"
    exit_code = 2

class LayoutError(ReaxfigError):
    stage = "layout"
    exit_code = 2

class PaintError(ReaxfigError):
    stage = "paint"
    exit_code = 2

class IOIssue(ReaxfigError):  # 避免和 builtin 撞名
    stage = "io"
    exit_code = 3
```

### 8.4 CLI 主循环

```python
def main(argv=None) -> int:
    args = _parser.parse_args(argv)
    log_level = getattr(args, "log_level", "info")   # parse_args 失败时 args 不存在
    try:
        args.func(args)
        return 0
    except ReaxfigError as e:
        print(e.format(), file=sys.stderr)
        return e.exit_code
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    except Exception as e:
        if log_level == "debug":
            raise
        print(f"INTERNAL ERROR [{type(e).__name__}]: {e}", file=sys.stderr)
        print("  提示: 用 --log-level=debug 获取堆栈，欢迎提 issue", file=sys.stderr)
        return 99
```

### 8.5 边缘情况清单（必须显式处理）

#### 8.5.1 SMILES 解析失败

```python
# render.py
from rdkit import Chem
from rdkit import RDLogger
RDLogger.DisableLog("rdApp.*")

def render_molecule(smiles: str, output: Path) -> None:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise RenderError(
            message=f"SMILES 解析失败: '{smiles}'",
            hint="检查字符串是否包含非 SMILES 字符（空格、中文标点、全角符号）",
        )
```

#### 8.5.2 PyMOL 不可用

```python
def _pymol_binary() -> str:
    bin_ = shutil.which("pymol")
    if bin_ is None:
        raise RenderError(
            message="PyMOL 二进制 'pymol' 不在 PATH",
            hint="conda install -c conda-forge pymol-open-source"
                 "  或在 spec.molecules.*.asset_path 提供预渲染 PNG",
        )
    return bin_

def _run_pymol(pml_path: Path, png_path: Path) -> None:
    bin_ = _pymol_binary()
    r = subprocess.run([bin_, "-c", "-q", str(pml_path)],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RenderError(
            message=f"PyMOL 退出码 {r.returncode}",
            hint="用 --log-level=debug 看 pymol 完整输出",
        )
    if png_path.stat().st_size < 16_000:
        raise RenderError(
            message=f"PyMOL 产出过小 ({png_path.stat().st_size} bytes)",
            hint="可能是静默失败；尝试手动运行 pymol -c -q <pml>",
        )
```

#### 8.5.3 资产缓存

```python
def _cached_or_render(spec_mol: Molecule, cache_dir: Path) -> Path:
    if spec_mol.asset_path:
        return Path(spec_mol.asset_path)
    cache_key = hashlib.sha1(spec_mol.smiles.encode()).hexdigest()[:12]
    cached = cache_dir / f"{cache_key}.png"
    if cached.exists() and cached.stat().st_size > 16_000:
        return cached
    render_molecule(spec_mol.smiles, cached)
    return cached
```

`--no-render` 时直接 `asset_path` 必填；缺则报清晰错。

#### 8.5.4 重复 id

```python
def _check_unique_molecule_ids(molecules: list[dict]) -> None:
    seen, dups = set(), set()
    for m in molecules:
        if m["id"] in seen:
            dups.add(m["id"])
        seen.add(m["id"])
    if dups:
        raise SpecError(
            message=f"molecules 有重复 id: {sorted(dups)}",
            hint="每个 id 只能出现一次",
        )
```

#### 8.5.5 不可达节点（孤儿）

```python
def _check_orphan_molecules(spec: PathwaySpec) -> None:
    referenced = set()
    for e in spec.reactions:
        referenced.update(e.sources, e.targets, e.side_products)
    referenced.update(spec.main_chain)
    orphans = set(spec.molecules) - referenced
    if orphans:
        raise SpecError(
            message=f"未参与任何反应的 molecule: {sorted(orphans)}",
            hint="加 reaction 让它连入网络，或从 molecules 列表移除",
        )
```

#### 8.5.6 main_chain 与 reactions 不一致

```python
def _check_main_chain(spec: PathwaySpec) -> None:
    if not spec.main_chain:
        return
    chain = spec.main_chain
    for i in range(len(chain) - 1):
        a, b = chain[i], chain[i+1]
        if not any(e.sources == [a] and b in e.targets for e in spec.reactions):
            raise SpecError(
                message=f"main_chain[{i}]→[{i+1}]: 没有从 '{a}' 到 '{b}' 的 reaction",
                hint="在 reactions 加一条 {from: [a], to: [b]}"
                     "  或调整 main_chain 顺序",
            )
```

#### 8.5.7 多合流点

```python
def _check_single_convergence(spec: PathwaySpec) -> None:
    convergences = [e for e in spec.reactions if len(e.sources) > 1]
    if len(convergences) > 1:
        targets = {tuple(e.targets) for e in convergences}
        if len(targets) > 1:
            raise LayoutError(
                message=f"不支持多合流点（检测到 {len(convergences)} 条合流边）",
                hint="拆成多个 spec，分别 build；或重写反应让合流点唯一",
            )
```

#### 8.5.8 画布尺寸溢出

```python
def _check_canvas_capacity(spec, layout: LayoutResult) -> None:
    used_w, used_h = layout.canvas_used
    if used_w > spec.canvas.width or used_h > spec.canvas.height:
        print(f"WARNING [layout] 内容 ({used_w:.0f}x{used_h:.0f}) "
              f"超出 canvas ({spec.canvas.width}x{spec.canvas.height})，自动扩展",
              file=sys.stderr)
        # 决定：layout 内部扩，把 canvas_used 写回，spec 保留不变
        # painter 用 layout.canvas_used 而非 spec.canvas
```

#### 8.5.9 公式字符与字体

```python
def _sanitize_formula(formula: str) -> str:
    """保留 ⁻¹⁺ 等 Unicode，但剔除 XML 不安全字符。"""
    if not formula:
        return ""
    return "".join(c for c in formula if c in ("\t", "\n", "\r") or 0x20 <= ord(c) <= 0xFFFD)
```

#### 8.5.10 资产 PNG 太大

```python
MAX_PNG_SIZE = 500_000   # 500KB
def _check_asset_size(path: Path) -> None:
    if path.stat().st_size > MAX_PNG_SIZE:
        raise IOIssue(
            message=f"PNG 太大: {path} ({path.stat().st_size} bytes)",
            hint="降低 reaxfig render 的 --size，或在外部预压缩",
        )
```

### 8.6 调试模式

`--log-level=debug` 时：

- 打印每个阶段的耗时（spec→layout→paint）
- 打印 layout 阶段的 NodeBox/EdgePath dump
- 保留完整 Python 堆栈
- 写 `out/debug_layout.json`、`out/debug_paint.json`

```python
if args.log_level == "debug":
    import json
    (out / "debug_layout.json").write_text(json.dumps(asdict(layout), indent=2))
```

### 8.7 已知下游 bug 的处理位置

| bug | 设计中怎么防 |
|-----|-------------|
| `generated_spec.json` 含 `id: "C₆H₆O₃ (HMF)"` | §2 id 校验正则 |
| `examples\...` Windows 路径 | spec 中路径统一用 `/`；spec_loader 内部 `Path()` 自动转 |
| `smiles_to_svg` API 不存在 | §5 子命令改名 `render`（无 svg 后缀）+ 文档 |
| `Formaldehyde_Path.svg` 不存在但 README 声称 | 不再承诺这些文件名；`manifest.json` 是唯一真相源 |
| 16KB 空白 PNG 静默失败 | §8.5.2 PyMOL 产出大小校验 |

---

## 9. 范围之外（明确不做）

为防止 scope creep，明确以下**不**在本 spec 范围内：

- ❌ **网络算法**（完全图状布局）：convergent 仅支持单合流点 + 至多 3 条分支
- ❌ **第二主题（card→card 平滑动画/过渡）**
- ❌ **Interactive SVG**（点击放大、悬浮提示等）：本版只产静态 SVG
- ❌ **多语言文档**：docs 一律英文，issue/PR 也用英文
- ❌ **`minimal` / 其他主题**：本版只交付 `card` 主题，registry 留扩展点
- ❌ **JSON Schema 校验文件**：只做 Python 端 validate()，不输出 machine-readable schema
- ❌ **Web 演示 / 在线 playground**：不写
- ❌ **从老 repo 自动 import 的脚本**：手工迁移，不再写工具
- ❌ **兼容 shim**（`from smiles_to_3d import ...` 在 reaxfig 内转发）：本版不提供，靠 deprecation 通知
- ❌ **PyPI 收录 1.0 之前**：0.x 阶段用 `pip install -e .` / TestPyPI
- ❌ **conda 包**：远期评估
- ❌ **变更上游 PyPI 包名**（让 `pip install smiles-to-3d` 变成 reaxfig）：本版不劫持，靠 README 引导

---

## 10. 开放问题（实施中可能浮现）

以下问题**不在 spec 设计阶段解决**，但实施时需要决策或显式记入 PR 描述：

1. **`max_branches` 字段属于 spec.theme 还是 spec 顶层？**
   - 倾向：放 `spec.theme`，因为它影响视觉而非拓扑
   - 决定时间：实现 `convergent.py` 时定

2. **`side_products` 视觉上是放在主卡片右边（"右挂"），还是下方（"下挂"）？**
   - 当前下游是"右挂"
   - 倾向：保持右挂，避免视觉变化
   - 决定时间：第 1 个 example 跑出来对比

3. **`equation` 自动推断能否处理 `A + B -> C`（左侧两个源）？**
   - 倾向：支持，规则：左侧逗号/+ 都是 AND 关系
   - 决定时间：spec_loader 实现时

4. **`role` 字段在 legend 中是否展示？**
   - 倾向：默认不展示，UI 上仅"main vs side"二色
   - 决定时间：painter 1.0 freeze 时

5. **是否提供 "build all in dir" 命令**（`reaxfig build-all examples/`）？
   - 倾向：写一个 `scripts/generate_all_pathways.py` 即可，不进 CLI
   - 决定时间：CI 配置时

6. **CI 跑哪个 Python 版本？** 3.11/3.12 矩阵？3.10 兼容？
   - 倾向：3.11 + 3.12 矩阵，3.10 不支持（typing 用了 `Literal` `|` 等新语法）
   - 决定时间：CI 配置时

---

## 11. 决策日志（关键转折点）

| 时间 | 决策 | 备选 | 理由 |
|------|------|------|------|
| 澄清 Q1 | 单产品合并仓库 | 维持两仓 | 边界混乱是核心痛点，合并是必要解 |
| 澄清 Q2 | 主用户流 = A: SMILES+方程→SVG | B: 仅布局辅助 | 用户明说"端到端一条命令"是主要价值 |
| 澄清 Q3 | 单分子渲染保留为公开 | 砍掉 | 单分子是上游仓库原始定位，砍了等于砍掉过半价值 |
| 澄清 Q4 | 重命名 | 沿用 smiles-to-3d | "reaxfig" 表达"reaction figure"更准确 |
| 澄清 Q5 | 名字 = reaxfig | figchem/chempath/reaflow | reaxfig 含 "reac"（reaction）+ "fig"（figure）双语义 |
| 澄清 Q6 | 7 项全砍 | 部分保留 | 砍掉所有空话/死代码/特例硬编码 |
| 澄清 Q7 | 输入 = spec 文件唯一 | 既支持方程也支持 spec | "唯一"才能保证"端到端单命令" |
| 方案 | 分层重构 | 最小合并 / monorepo | layout 引擎介入是降本关键，纯重构不足以解决维护问题 |

---

## 12. 验收标准（DoD）

本 spec 实施完毕（0.1.0-merge）应满足：

- [ ] `pip install reaxfig` 在干净的 macOS / Linux 机器上能装（无需 conda）
- [ ] `pip install reaxfig[pymol]` 后 `reaxfig render c1ccccc1` 出非空白 PNG
- [ ] `reaxfig build examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml` 一行出 `pathway.svg`
- [ ] 4 个 openclaw example 全部能 `--no-render` 跑通（用 commit-in 的 PNG 资源）
- [ ] 4 个 example 的 SVG 在 Inkscape 中打开，元素有稳定 id 可二次编辑
- [ ] `pytest tests/unit tests/integration` 全绿，覆盖率 ≥ 85%
- [ ] `reaxfig validate` 对 4 个 example 返回 0
- [ ] 错误信息遵循 §8.2 格式（ERROR [阶段] 定位: 原因 + 提示）
- [ ] 旧 `smiles-to-3d` README 顶部有迁移公告
- [ ] 旧 `reaction-pathway-svg-workflow` README 顶部有迁移公告
- [ ] `reaxfig` 仓库 LICENSE = MIT，NOTICE 致谢两原仓

---

## 13. 后续（不在本 spec）

- v0.2: `from smiles_to_3d import *` 兼容 shim
- v0.3: `minimal` 主题 + `network` 布局
- v1.0: 交互式 SVG、PyPI 收录
- v?.?: conda-forge 包、网页 playground

---

**审阅检查点**：用户通读本文档 → 在 README/issue 评论里批注 → 我修订 → 用户再审 → 调 `writing-plans` 技能。
