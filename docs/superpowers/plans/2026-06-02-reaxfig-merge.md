# reaxfig 合并实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 `mako-star/smiles-to-3d` 和 `mako-star/reaction-pathway-svg-workflow` 合并为单一产品 `reaxfig`：单一 spec 输入、端到端 `reaxfig build spec.yaml` 出 SVG、内部 4 层架构（spec_loader / render / layout / painter）。

**Architecture:** 分层 Python 包。`spec_loader` 解析 YAML/JSON 为 `PathwaySpec`；`render` 跑 RDKit+PyMOL 出 PNG；`layout`（纯计算）输出 `NodeBox`/`EdgePath`；`painter` 接收 layout + 资产出 SVG。CLI + pipeline 串联四层。

**Tech Stack:** Python 3.11+, RDKit, PyMOL (optional / CLI), Pillow, PyYAML, pytest, syrupy, ruff, mypy, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-06-02-reaxfig-merge-design.md`（必须先读）

---

## 文件结构总览

### 要创建的文件

```
reaxfig/                                      # 包根（git init 后）
├── pyproject.toml                            # Phase 0.2
├── LICENSE                                   # Phase 0.3
├── README.md                                 # Phase 0.4
├── .gitignore                                # Phase 0.1
├── .github/workflows/ci.yml                  # Phase 0.5
├── .pre-commit-config.yaml                   # Phase 0.6
├── tox.ini                                   # Phase 0.7
├── reaxfig/                                  # 实际包
│   ├── __init__.py                           # Phase 1.6
│   ├── errors.py                             # Phase 1.1
│   ├── schema.py                             # Phase 1.2
│   ├── spec_loader.py                        # Phase 1.3
│   ├── render.py                             # Phase 2.x
│   ├── layout/
│   │   ├── __init__.py                       # Phase 3.1
│   │   ├── types.py                          # Phase 3.2
│   │   ├── linear.py                         # Phase 3.3
│   │   └── convergent.py                     # Phase 4.x
│   ├── painter/
│   │   ├── __init__.py                       # Phase 5.1
│   │   ├── registry.py                       # Phase 5.1
│   │   ├── svg_builder.py                    # Phase 5.2
│   │   └── card_theme.py                     # Phase 5.3
│   ├── pipeline.py                           # Phase 6.1
│   └── cli.py                                # Phase 6.2
├── tests/
│   ├── conftest.py                           # Phase 0.8
│   ├── unit/
│   │   ├── test_errors.py                    # Phase 1.1
│   │   ├── test_schema.py                    # Phase 1.2
│   │   ├── test_spec_loader.py               # Phase 1.4
│   │   ├── test_render.py                    # Phase 2.x
│   │   ├── test_layout_linear.py             # Phase 3.3
│   │   ├── test_layout_convergent.py         # Phase 4.x
│   │   ├── test_painter.py                   # Phase 5.3
│   │   └── test_pipeline.py                  # Phase 6.1
│   ├── integration/
│   │   └── test_end_to_end.py                # Phase 7.1
│   ├── smoke/
│   │   └── test_pymol_render.py              # Phase 7.2
│   └── snapshot/                             # Phase 7.1（自动建）
├── examples/
│   ├── _basic_render/
│   │   ├── basic_render.py                   # Phase 8.x
│   │   └── README.md
│   └── openclaw_reacnet/
│       ├── HMF_Formaldehyde_Path/
│       │   ├── spec.yaml                     # Phase 8.1
│       │   ├── assets/                       # Phase 8.4（commit-in PNG）
│       │   └── README.md
│       ├── HMF_to_Formaldehyde/...
│       ├── Acetone_Pathway/...
│       └── Glycolaldehyde_Pathway/...
├── scripts/
│   ├── generate_all_pathways.py              # Phase 8.5
│   └── validate_svgs.py                      # Phase 8.5
├── docs/
│   ├── installation.md                       # Phase 0.9
│   ├── spec-format.md                        # Phase 6.3
│   ├── architecture.md                       # Phase 6.4
│   ├── faq.md                                # Phase 8.6
│   └── CHANGELOG.md                          # Phase 9.1
└── docs/superpowers/
    ├── specs/2026-06-02-reaxfig-merge-design.md   # 已有
    └── plans/2026-06-02-reaxfig-merge.md          # 本文件
```

### 关键模块职责（与 spec §1.2 一致）

| 模块 | 责任 |
|------|------|
| `errors.py` | 所有异常的基类 + 5 个子类 + `format()` |
| `schema.py` | 4 个 frozen dataclass：`Molecule`/`ReactionEdge`/`Canvas`/`Theme`/`PathwaySpec` |
| `spec_loader.py` | YAML/JSON 解析、`from_dict`、`validate`、`infer_reactions_from_equation` |
| `render.py` | `render_molecule(smiles, path)`、`batch_render`、`_pymol_binary`、`_run_pymol`、`_cached_or_render` |
| `layout/types.py` | `NodeBox`、`EdgePath`、`StepMark`、`LayoutResult` |
| `layout/linear.py` | `linear_layout(spec)` 算法 |
| `layout/convergent.py` | `convergent_layout(spec)` 算法 |
| `painter/svg_builder.py` | 纯函数：`make_marker`, `make_card_rect`, `embed_png_b64` 等 |
| `painter/card_theme.py` | `CardTheme` 类：拼装 SVG |
| `pipeline.py` | `build_pathway(spec_path, output_dir, ...)` |
| `cli.py` | argparse + 4 个子命令 |

---

## 提交策略

- 每个任务（含 bug 修复）一次提交
- 提交信息格式：`<type>(<scope>): <subject>`，type ∈ {feat, fix, refactor, test, docs, chore}
- scope ∈ {repo, errors, schema, loader, render, layout, painter, pipeline, cli, tests, examples, migration}
- subject 50 字内，祈使句，首字母不大写，结尾无句号
- 例：`feat(schema): add Molecule dataclass with smiles-or-asset rule`

---

# Phase 0: 仓库脚手架

> 目标：建一个能 `pip install -e ".[dev]"` 跑通、`pytest` 0 个 test 时 PASS 的空仓。CI 配好但不要求绿（无代码）。

## Task 0.1: 初始化 git 仓库

**Files:**
- Create: `/home/gakki/workspace/.gitignore`

- [ ] **Step 1: 在 GitHub 创建 reaxfig 仓库**

前往 https://github.com/new，仓库名 `reaxfig`，owner `mako-star`，description "Reaction pathway figure generator from SMILES + equations"，**不要**勾选 Initialize with README（我们要自己写）。点 Create。

- [ ] **Step 2: 本地 init + 关联 remote**

```bash
cd /home/gakki/workspace
git init -b main
git remote add origin git@github.com:mako-star/reaxfig.git
```

- [ ] **Step 3: 写 .gitignore**

```bash
cat > /home/gakki/workspace/.gitignore <<'EOF'
# Python
__pycache__/
*.py[cod]
*.egg-info/
*.egg
build/
dist/
.eggs/

# Virtual envs
.venv/
venv/
env/

# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store
Thumbs.db

# Testing
.pytest_cache/
.coverage
htmlcov/
.mypy_cache/
.ruff_cache/

# Build artifacts
/src/*.egg-info/

# Generated
out/
*.svg.tmp
debug_*.json
EOF
```

- [ ] **Step 4: 初次 commit**

```bash
cd /home/gakki/workspace
git add .gitignore
git commit -m "chore(repo): initialize git repo with python gitignore"
git push -u origin main
```

预期：`git log` 看到一个 commit；GitHub 仓可见 `.gitignore`。

---

## Task 0.2: pyproject.toml

**Files:**
- Create: `/home/gakki/workspace/pyproject.toml`

- [ ] **Step 1: 写 pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "reaxfig"
version = "0.1.0+merge.dev0"   # PEP 440: `+merge` is local version label; original `0.1.0-merge.dev0` invalid (PEP 440 disallows alpha in pre-release segment without digits)
description = "Generate publication-ready reaction pathway SVG figures from SMILES + equations"
readme = "README.md"
requires-python = ">=3.11"
license = {text = "MIT"}
authors = [{name = "mako-star"}]
keywords = ["chemistry", "reaction", "pathway", "svg", "rdkit", "pymol"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Science/Research",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Topic :: Scientific/Engineering :: Chemistry",
]

dependencies = [
    "Pillow>=10.0",
    "PyYAML>=6.0",
    "rdkit>=2024.3.1",
]

[project.optional-dependencies]
pymol = [
    # PyMOL is typically installed via conda, not pip; this is a marker only.
    # The runtime checks for the `pymol` binary in PATH (shutil.which).
]
dev = [
    "pytest>=8.0",
    "pytest-cov>=5.0",
    "syrupy>=4.6",
    "ruff>=0.6",
    "mypy>=1.10",
    "pre-commit>=3.5",
    "tox>=4.0",
]

[project.scripts]
reaxfig = "reaxfig.cli:main"

[project.urls]
Homepage = "https://github.com/mako-star/reaxfig"
Issues = "https://github.com/mako-star/reaxfig/issues"
Changelog = "https://github.com/mako-star/reaxfig/blob/main/docs/CHANGELOG.md"

[tool.setuptools.packages.find]
include = ["reaxfig*"]

[tool.pytest.ini_options]
minversion = "8.0"
testpaths = ["tests"]
addopts = "-v --tb=short --strict-markers"
markers = [
    "smoke: requires PyMOL binary in PATH",
]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP", "B", "A", "C4", "PT", "RUF"]
ignore = ["E501"]  # line-length handled by formatter

[tool.mypy]
python_version = "3.11"
strict = true
warn_unused_ignores = true
disallow_untyped_defs = true

[tool.coverage.run]
source = ["reaxfig"]
omit = ["tests/*", "scripts/*"]

[tool.coverage.report]
fail_under = 85
show_missing = true
```

- [ ] **Step 2: 创建空包以让 `pip install -e .` 跑通**

```bash
mkdir -p /home/gakki/workspace/reaxfig
touch /home/gakki/workspace/reaxfig/__init__.py
```

- [ ] **Step 3: 本地安装 + 验证**

```bash
cd /home/gakki/workspace
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -c "import reaxfig; print(reaxfig.__file__)"
```

预期：打印 `/home/gakki/workspace/reaxfig/__init__.py`。

- [ ] **Step 4: 跑 ruff + mypy 确保基线干净**

```bash
cd /home/gakki/workspace
ruff check reaxfig/
mypy reaxfig/
```

预期：两个都 exit 0，零警告。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add pyproject.toml reaxfig/__init__.py
git commit -m "feat(repo): add pyproject.toml with full dep + dev extras"
git push
```

---

## Task 0.3: LICENSE

**Files:**
- Create: `/home/gakki/workspace/LICENSE`

- [ ] **Step 1: 写 MIT LICENSE**

```bash
cat > /home/gakki/workspace/LICENSE <<'EOF'
MIT License

Copyright (c) 2024-2026 mako-star

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
EOF
```

- [ ] **Step 2: Commit**

```bash
cd /home/gakki/workspace
git add LICENSE
git commit -m "docs(repo): add MIT LICENSE"
```

---

## Task 0.4: README.md 骨架

**Files:**
- Create: `/home/gakki/workspace/README.md`

- [ ] **Step 1: 写 README**

```markdown
# reaxfig

> Generate publication-ready **reaction pathway SVG figures** from SMILES + equations.

A single CLI to take a YAML/JSON spec of molecules + reactions and produce
a self-contained SVG with embedded 3D-rendered molecule images, arrows, and
step labels.

## Why

This is the merged successor of two prior projects:

- [`mako-star/smiles-to-3d`](https://github.com/mako-star/smiles-to-3d) — SMILES → PNG via RDKit+PyMOL
- [`mako-star/reaction-pathway-svg-workflow`](https://github.com/mako-star/reaction-pathway-svg-workflow) — Reaction layout + SVG cards

The two have been unified under a layered architecture: `spec_loader` → `render` → `layout` → `painter`. See [docs/superpowers/specs/2026-06-02-reaxfig-merge-design.md](docs/superpowers/specs/2026-06-02-reaxfig-merge-design.md) for the full design.

## Quickstart

```bash
pip install reaxfig[pymol]      # pymol extra is just a marker; install pymol via conda
reaxfig build path/to/spec.yaml -o ./out
```

Result: `./out/pathway.svg` (self-contained, Inkscape-editable).

## Documentation

- [docs/installation.md](docs/installation.md) — install PyMOL, RDKit, etc.
- [docs/spec-format.md](docs/spec-format.md) — write your own spec
- [docs/architecture.md](docs/architecture.md) — internals
- [docs/faq.md](docs/faq.md)
- [CHANGELOG](docs/CHANGELOG.md)

## License

MIT — see [LICENSE](LICENSE).
```

- [ ] **Step 2: Commit**

```bash
cd /home/gakki/workspace
git add README.md
git commit -m "docs(repo): add README skeleton with quickstart"
```

---

## Task 0.5: GitHub Actions CI

**Files:**
- Create: `/home/gakki/workspace/.github/workflows/ci.yml`

- [ ] **Step 1: 写 ci.yml**

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  unit-and-integration:
    name: unit + integration (py${{ matrix.python-version }})
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python-version: ["3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
          cache: pip
      - name: Install package
        run: |
          python -m pip install --upgrade pip
          pip install -e ".[dev]"
      - name: Lint
        run: |
          ruff check reaxfig/ tests/
          ruff format --check reaxfig/ tests/
      - name: Type check
        run: mypy reaxfig/
      - name: Test
        run: |
          pytest tests/unit tests/integration \
            --cov=reaxfig \
            --cov-report=term-missing \
            --cov-fail-under=85

  smoke:
    name: smoke (PyMOL)
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      - uses: mamba-org/setup-mamba@v2
        with:
            environment-name: reaxfig-smoke
            channels: conda-forge
            python-version: "3.11"
      - name: Install
        run: |
          mamba install -y -c conda-forge pymol-open-source rdkit pillow pyyaml
          pip install -e ".[dev]"
      - name: Smoke test
        run: pytest tests/smoke -v
```

- [ ] **Step 2: Commit**

```bash
cd /home/gakki/workspace
git add .github/workflows/ci.yml
git commit -m "ci(repo): add GitHub Actions for unit/integration/smoke"
```

---

## Task 0.6: pre-commit 配置

**Files:**
- Create: `/home/gakki/workspace/.pre-commit-config.yaml`

- [ ] **Step 1: 写 pre-commit 配置**

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.9
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.11.2
    hooks:
      - id: mypy
        additional_dependencies: [types-PyYAML, types-Pillow]
        args: [--config-file=pyproject.toml]

  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-yaml
      - id: check-toml
      - id: end-of-file-fixer
      - id: trailing-whitespace
      - id: mixed-line-ending
        args: [--fix=lf]
```

- [ ] **Step 2: 安装 + 跑一次**

```bash
cd /home/gakki/workspace
pre-commit install
pre-commit run --all-files
```

预期：所有 hook 通过。

- [ ] **Step 3: Commit**

```bash
cd /home/gakki/workspace
git add .pre-commit-config.yaml
git commit -m "ci(repo): add pre-commit with ruff + mypy"
```

---

## Task 0.7: tox.ini

**Files:**
- Create: `/home/gakki/workspace/tox.ini`

- [ ] **Step 1: 写 tox.ini**

```ini
[tox]
envlist = py311, py312, lint, type
isolated_build = True

[testenv]
extras = dev
commands =
    pytest tests/unit tests/integration --cov=reaxfig --cov-fail-under=85

[testenv:lint]
deps = ruff
commands =
    ruff check reaxfig/ tests/
    ruff format --check reaxfig/ tests/

[testenv:type]
deps =
    mypy
    types-PyYAML
    types-Pillow
commands =
    mypy reaxfig/
```

- [ ] **Step 2: Commit**

```bash
cd /home/gakki/workspace
git add tox.ini
git commit -m "ci(repo): add tox config for py311/py312/lint/type"
```

---

## Task 0.8: conftest.py + 空测试目录

**Files:**
- Create: `/home/gakki/workspace/tests/__init__.py`
- Create: `/home/gakki/workspace/tests/unit/__init__.py`
- Create: `/home/gakki/workspace/tests/integration/__init__.py`
- Create: `/home/gakki/workspace/tests/smoke/__init__.py`
- Create: `/home/gakki/workspace/tests/conftest.py`
- Create: `/home/gakki/workspace/tests/unit/test_placeholder.py`

- [ ] **Step 1: 空 `__init__.py` 们**

```bash
cd /home/gakki/workspace
touch tests/__init__.py
touch tests/unit/__init__.py
touch tests/integration/__init__.py
touch tests/smoke/__init__.py
```

- [ ] **Step 2: 写 conftest.py**

```python
"""Shared pytest fixtures for reaxfig tests."""
from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = REPO_ROOT / "examples"


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def examples_dir() -> Path:
    return EXAMPLES_DIR


@pytest.fixture
def tmp_png(tmp_path: Path) -> Path:
    """Return a path to a 1x1 transparent PNG for testing asset embedding."""
    # Smallest valid PNG: 67 bytes, 1x1 black pixel
    from PIL import Image
    img = Image.new("RGBA", (1, 1), (0, 0, 0, 255))
    p = tmp_path / "pixel.png"
    img.save(p)
    return p
```

- [ ] **Step 3: 写占位测试**

```python
# tests/unit/test_placeholder.py
def test_repo_imports():
    import reaxfig
    assert reaxfig.__name__ == "reaxfig"
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest
```

预期：`1 passed`。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add tests/
git commit -m "test(repo): add pytest scaffolding with conftest and placeholder test"
```

---

## Task 0.9: docs/installation.md 初版

**Files:**
- Create: `/home/gakki/workspace/docs/installation.md`

- [ ] **Step 1: 写 installation.md**

````markdown
# Installation

## Stable (PyPI)

```bash
pip install reaxfig
```

## From source

```bash
git clone https://github.com/mako-star/reaxfig.git
cd reaxfig
pip install -e ".[dev]"
```

## Optional: PyMOL

PyMOL is **not** distributed via PyPI (its license is non-standard). Install it via conda:

```bash
conda install -c conda-forge pymol-open-source
```

Verify:

```bash
pymol -c -q -d 'print("ok")'
# 应输出: ok
```

If `pymol` is not in your `PATH`, `reaxfig build` will refuse to render new molecules and tell you to either install PyMOL or pre-provide PNGs via `asset_path` in the spec.

## Optional: development

```bash
pip install -e ".[dev]"
pre-commit install
tox -e py311
```
````

- [ ] **Step 2: Commit**

```bash
cd /home/gakki/workspace
git add docs/installation.md
git commit -m "docs(repo): add installation guide with PyMOL note"
```

---

# Phase 0 完成

- [x] git 仓 + 远程
- [x] pyproject.toml（含 dev extras，入口点 reaxfig=cli:main）
- [x] LICENSE (MIT)
- [x] README 骨架
- [x] GitHub Actions CI（unit/integration/smoke 三 job）
- [x] pre-commit（ruff + mypy + 基础 hooks）
- [x] tox.ini（py311/py312/lint/type）
- [x] tests/ 目录 + conftest + 占位测试
- [x] docs/installation.md

**验证 Phase 0 完成**：
```bash
cd /home/gakki/workspace
pytest          # 1 passed
ruff check .    # OK
mypy reaxfig/   # Success
```

**接下来 Phase 1**。

---

# Phase 1: errors + schema + spec_loader

> 目标：能 `from reaxfig import PathwaySpec, load_spec`；能 `load_spec("foo.yaml").validate()` 通过/报清晰错误。TDD。

## Task 1.1: errors.py（TDD）

**Files:**
- Create: `reaxfig/errors.py`
- Create: `tests/unit/test_errors.py`

- [ ] **Step 1: 写测试**

```python
# tests/unit/test_errors.py
import pytest

from reaxfig.errors import (
    IOIssue, LayoutError, PaintError, ReaxfigError, RenderError, SpecError,
)


def test_reaxfig_error_stores_message_and_hint():
    e = ReaxfigError("something broke", hint="try this")
    assert e.message == "something broke"
    assert e.hint == "try this"
    assert str(e) == "something broke"


def test_reaxfig_error_format_includes_stage_and_hint():
    e = SpecError("bad id 'X Y'", hint="use [A-Za-z0-9_]+")
    out = e.format()
    assert out == "ERROR [spec] bad id 'X Y'\n  提示: use [A-Za-z0-9_]+"


def test_reaxfig_error_format_omits_hint_when_none():
    e = SpecError("plain failure")
    assert e.format() == "ERROR [spec] plain failure"


@pytest.mark.parametrize("cls,stage,exit_code", [
    (SpecError, "spec", 1),
    (RenderError, "render", 2),
    (LayoutError, "layout", 2),
    (PaintError, "paint", 2),
    (IOIssue, "io", 3),
])
def test_subclass_stage_and_exit_code(cls, stage, exit_code):
    e = cls("msg")
    assert e.stage == stage
    assert e.exit_code == exit_code
    assert isinstance(e, ReaxfigError)
```

- [ ] **Step 2: 跑测试，确认失败**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_errors.py -v
```

预期：FAIL `ModuleNotFoundError: No module named 'reaxfig.errors'`。

- [ ] **Step 3: 实现 errors.py**

```python
# reaxfig/errors.py
from __future__ import annotations


class ReaxfigError(Exception):
    stage: str = "general"
    exit_code: int = 1

    def __init__(self, message: str, hint: str | None = None) -> None:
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


class IOIssue(ReaxfigError):
    stage = "io"
    exit_code = 3
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_errors.py -v
```

预期：`6 passed`。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/errors.py tests/unit/test_errors.py
git commit -m "feat(errors): add ReaxfigError base + 5 subclasses with format()"
```

---

## Task 1.2: schema.py — Molecule（TDD）

**Files:**
- Create: `reaxfig/schema.py`
- Create: `tests/unit/test_schema.py`

- [ ] **Step 1: 写测试**

```python
# tests/unit/test_schema.py
import pytest

from reaxfig.schema import Molecule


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
    with pytest.raises(Exception) as exc_info:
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
```

- [ ] **Step 2: 跑测试，确认失败**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_schema.py -v
```

预期：FAIL `ModuleNotFoundError`。

- [ ] **Step 3: 实现 Molecule**

```python
# reaxfig/schema.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


Role = Literal["reactant", "intermediate", "product", "side", "catalyst"]


@dataclass(frozen=True)
class Molecule:
    id: str
    smiles: str | None = None
    label: str | None = None
    formula: str | None = None
    role: Role | None = None
    asset_path: str | None = None

    @property
    def display_label(self) -> str:
        return self.label or self.formula or self.id
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_schema.py -v
```

预期：`5 passed`。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/schema.py tests/unit/test_schema.py
git commit -m "feat(schema): add Molecule dataclass with display_label fallback"
```

---

## Task 1.3: schema.py — ReactionEdge, Canvas, Theme（TDD）

**Files:**
- Modify: `reaxfig/schema.py`
- Modify: `tests/unit/test_schema.py`

- [ ] **Step 1: 追加测试到 test_schema.py**

```python
from reaxfig.schema import Canvas, ReactionEdge, Theme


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
    with pytest.raises(Exception):
        e.sources = ["Z"]  # type: ignore[misc]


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
```

- [ ] **Step 2: 追加实现到 schema.py**

```python
# 在 schema.py 末尾追加
from dataclasses import dataclass, field


LayoutMode = Literal["linear", "convergent"]
EdgeKind = Literal["main", "branch"]


@dataclass(frozen=True)
class ReactionEdge:
    sources: list[str]
    targets: list[str]
    label: str | None = None
    conditions: str | None = None
    kind: EdgeKind = "main"
    side_products: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Canvas:
    width: int = 1456
    height: int = 1024
    background: str = "#fbfbf9"
    show_title: bool = True


@dataclass(frozen=True)
class Theme:
    name: str = "card"
    molecule_width: int = 190
    molecule_height: int = 145
    side_molecule_width: int = 145
    side_molecule_height: int = 108
    font_family: str = "Times New Roman, Times, serif"
    text_color: str = "#111111"
    muted_text_color: str = "#5f6368"
    main_arrow_color: str = "#2c2c2c"
    side_arrow_color: str = "#8a8a8a"
    max_branches: int = 3
    palette: list[str] = field(
        default_factory=lambda: [
            "#087b78", "#6652a1", "#9b6616", "#c4554a", "#4d8f8a", "#7a678f",
        ]
    )
```

- [ ] **Step 3: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_schema.py -v
```

预期：`13 passed`。

- [ ] **Step 4: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/schema.py tests/unit/test_schema.py
git commit -m "feat(schema): add ReactionEdge, Canvas, Theme dataclasses"
```

---

## Task 1.4: schema.py — PathwaySpec

**Files:**
- Modify: `reaxfig/schema.py`
- Modify: `tests/unit/test_schema.py`

- [ ] **Step 1: 追加测试**

```python
from reaxfig.schema import PathwaySpec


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
    with pytest.raises(Exception):
        s.title = "x"  # type: ignore[misc]
```

- [ ] **Step 2: 追加 PathwaySpec 到 schema.py**

```python
# 在 schema.py 末尾追加
@dataclass(frozen=True)
class PathwaySpec:
    title: str
    molecules: dict[str, Molecule]
    reactions: list[ReactionEdge]
    main_chain: list[str] = field(default_factory=list)
    layout: LayoutMode | None = None
    equation: str | None = None
    canvas: Canvas = field(default_factory=Canvas)
    theme: Theme = field(default_factory=Theme)
    note: str | None = None

    @classmethod
    def from_dict(cls, data: dict) -> "PathwaySpec":
        from reaxfig.spec_loader import build_pathway_spec_from_dict
        return build_pathway_spec_from_dict(data)
```

- [ ] **Step 3: 占位 spec_loader 让 schema 编译过**

```bash
mkdir -p /home/gakki/workspace/reaxfig
touch /home/gakki/workspace/reaxfig/spec_loader.py
```

```python
# reaxfig/spec_loader.py
from reaxfig.schema import PathwaySpec


def build_pathway_spec_from_dict(data: dict) -> PathwaySpec:
    raise NotImplementedError
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_schema.py -v
```

预期：`16 passed`。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/schema.py reaxfig/spec_loader.py tests/unit/test_schema.py
git commit -m "feat(schema): add PathwaySpec with from_dict stub for spec_loader"
```

---

## Task 1.5: spec_loader.py — `load` + `validate`（TDD）

**Files:**
- Modify: `reaxfig/spec_loader.py`
- Create: `tests/unit/test_spec_loader.py`

- [ ] **Step 1: 写测试**

```python
# tests/unit/test_spec_loader.py
import json
from pathlib import Path

import pytest
import yaml

from reaxfig.errors import SpecError
from reaxfig.schema import Molecule, PathwaySpec, ReactionEdge
from reaxfig.spec_loader import load_spec, validate_spec


def _spec_dict(*, molecules=None):
    mols = molecules or [{"id": "A", "smiles": "C"}, {"id": "B", "smiles": "CC"}]
    return {
        "title": "t",
        "molecules": mols,
        "reactions": [{"from": ["A"], "to": ["B"]}],
    }


def test_load_spec_from_yaml(tmp_path: Path):
    p = tmp_path / "s.yaml"
    p.write_text(yaml.safe_dump(_spec_dict()), encoding="utf-8")
    spec = load_spec(p)
    assert isinstance(spec, PathwaySpec)
    assert spec.title == "t"


def test_load_spec_from_json(tmp_path: Path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps(_spec_dict()), encoding="utf-8")
    spec = load_spec(p)
    assert spec.molecules["A"].id == "A"


def test_load_spec_unsupported_extension(tmp_path: Path):
    p = tmp_path / "s.txt"
    p.write_text("title: t", encoding="utf-8")
    with pytest.raises(SpecError, match="Unsupported"):
        load_spec(p)


def test_load_spec_missing_file(tmp_path: Path):
    with pytest.raises(SpecError, match="不存在"):
        load_spec(tmp_path / "missing.yaml")


def test_validate_spec_duplicate_ids():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}, {"id": "A", "smiles": "CC"}],
        "reactions": [{"from": ["A"], "to": ["A"]}],
    })
    with pytest.raises(SpecError, match="重复 id"):
        validate_spec(spec)


def test_validate_spec_invalid_id_characters():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "C₆H₆O₃ (HMF)", "smiles": "C"}],
        "reactions": [{"from": ["C₆H₆O₃ (HMF)"], "to": ["C₆H₆O₃ (HMF)"]}],
    })
    with pytest.raises(SpecError, match="id 不合法"):
        validate_spec(spec)


def test_validate_spec_id_must_start_with_letter():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "1ABC", "smiles": "C"}],
        "reactions": [{"from": ["1ABC"], "to": ["1ABC"]}],
    })
    with pytest.raises(SpecError, match="id 不合法"):
        validate_spec(spec)


def test_validate_spec_molecule_needs_smiles_or_asset():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A"}],
        "reactions": [{"from": ["A"], "to": ["A"]}],
    })
    with pytest.raises(SpecError, match="smiles 或 asset_path"):
        validate_spec(spec)


def test_validate_spec_reaction_refs_must_exist():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}],
        "reactions": [{"from": ["A"], "to": ["B"]}],
    })
    with pytest.raises(SpecError, match="引用了未定义"):
        validate_spec(spec)


def test_validate_spec_orphan_molecule():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [
            {"id": "A", "smiles": "C"},
            {"id": "B", "smiles": "CC"},
            {"id": "ORPHAN", "smiles": "CCC"},
        ],
        "reactions": [{"from": ["A"], "to": ["B"]}],
    })
    with pytest.raises(SpecError, match="未参与任何反应"):
        validate_spec(spec)


def test_validate_spec_unknown_theme():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}],
        "reactions": [{"from": ["A"], "to": ["A"]}],
        "theme": {"name": "nonexistent"},
    })
    with pytest.raises(SpecError, match="theme.name"):
        validate_spec(spec)


def test_validate_spec_happy_path():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [
            {"id": "A", "smiles": "C"},
            {"id": "B", "smiles": "CC"},
            {"id": "C", "smiles": "CCC"},
        ],
        "reactions": [{"from": ["A"], "to": ["B"], "side_products": ["C"]}],
    })
    validate_spec(spec)


def test_validate_spec_no_reactions_and_no_equation():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}],
        "reactions": [],
    })
    with pytest.raises(SpecError, match="至少一条 reaction"):
        validate_spec(spec)
```

- [ ] **Step 2: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_spec_loader.py -v
```

预期：FAIL（`load_spec`/`validate_spec` 未实现）。

- [ ] **Step 3: 实现 spec_loader.py**

```python
# reaxfig/spec_loader.py
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from reaxfig.errors import SpecError
from reaxfig.schema import (
    Canvas, Molecule, PathwaySpec, ReactionEdge, Theme,
)

_MOL_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_VALID_THEMES = frozenset({"card"})


def load_spec(path):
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
        raise SpecError("Spec 根必须是 mapping（dict）", hint="检查 YAML/JSON 顶层结构")
    return PathwaySpec.from_dict(data)


def validate_spec(spec):
    seen = set()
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
                hint="二选一：填 smiles 走 RDKit 渲染，或填 asset_path 指向预渲染 PNG",
            )
    referenced = set()
    for e in spec.reactions:
        referenced.update(e.sources, e.targets, e.side_products)
    referenced.update(spec.main_chain)
    unknown = referenced - set(spec.molecules)
    if unknown:
        raise SpecError(
            f"引用了未定义的 molecule: {sorted(unknown)}",
            hint="在 molecules 列表中加缺失的 id",
        )
    orphans = set(spec.molecules) - referenced
    if orphans:
        raise SpecError(
            f"未参与任何反应的 molecule: {sorted(orphans)}",
            hint="加 reaction 让它连入网络，或从 molecules 列表移除",
        )
    if not spec.reactions and not spec.equation:
        raise SpecError(
            "spec 至少需要一条 reaction 或一个 equation",
            hint="添加 reactions 条目，或用 equation 字段自动推断",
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


def build_pathway_spec_from_dict(data):
    title = data.get("title")
    if not title or not isinstance(title, str):
        raise SpecError("spec.title 必填且为非空字符串", hint="加 title: '你的路径名'")
    raw_mols = data.get("molecules", [])
    if not isinstance(raw_mols, list) or not raw_mols:
        raise SpecError("spec.molecules 必填且为非空 list", hint="填 [{id: ..., smiles: ...}, ...]")
    molecules = {}
    for m in raw_mols:
        if not isinstance(m, dict) or "id" not in m:
            raise SpecError("每个 molecule 必须是 dict 且含 'id'", hint="检查 spec.molecules 项")
        mol = Molecule(
            id=m["id"],
            smiles=m.get("smiles"),
            label=m.get("label"),
            formula=m.get("formula"),
            role=m.get("role"),
            asset_path=m.get("asset_path"),
        )
        if mol.id in molecules:
            raise SpecError(f"molecules 有重复 id: '{mol.id}'", hint="每个 id 只能出现一次")
        molecules[mol.id] = mol
    raw_reactions = data.get("reactions", [])
    reactions = []
    for r in raw_reactions or []:
        if "from" not in r or "to" not in r:
            raise SpecError(
                "每条 reaction 必填 'from' 和 'to'",
                hint="格式: {from: [A], to: [B], side_products: [X]?}",
            )
        reactions.append(
            ReactionEdge(
                sources=list(r["from"]),
                targets=list(r["to"]),
                label=r.get("label"),
                conditions=r.get("conditions"),
                kind=r.get("kind", "main"),
                side_products=list(r.get("side_products", [])),
            )
        )
    equation = data.get("equation")
    if equation and not reactions:
        reactions = infer_reactions_from_equation(equation, set(molecules))
    layout = data.get("layout")
    main_chain = list(data.get("main_chain", []))
    canvas = Canvas(**(data.get("canvas") or {}))
    theme = Theme(**(data.get("theme") or {}))
    spec = PathwaySpec(
        title=title,
        molecules=molecules,
        reactions=reactions,
        main_chain=main_chain,
        layout=layout,
        equation=equation,
        canvas=canvas,
        theme=theme,
        note=data.get("note"),
    )
    validate_spec(spec)
    return spec


def infer_reactions_from_equation(equation, known_ids):
    raise NotImplementedError
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_spec_loader.py -v
```

预期：12 passed。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/spec_loader.py tests/unit/test_spec_loader.py
git commit -m "feat(loader): add load_spec + validate_spec + from_dict"
```

---

## Task 1.6: spec_loader.py — `infer_reactions_from_equation`（TDD）

**Files:**
- Modify: `reaxfig/spec_loader.py`
- Modify: `tests/unit/test_spec_loader.py`

- [ ] **Step 1: 追加测试**

```python
from reaxfig.spec_loader import infer_reactions_from_equation


def test_infer_simple_chain():
    edges = infer_reactions_from_equation("A -> B", {"A", "B"})
    assert len(edges) == 1
    assert edges[0].sources == ["A"]
    assert edges[0].targets == ["B"]


def test_infer_chain_with_side():
    edges = infer_reactions_from_equation("A -> B + C", {"A", "B", "C"})
    assert len(edges) == 1
    assert edges[0].sources == ["A"]
    assert edges[0].targets == ["B"]
    assert edges[0].side_products == ["C"]


def test_infer_two_step_chain():
    edges = infer_reactions_from_equation("A -> B -> C", {"A", "B", "C"})
    assert len(edges) == 2
    assert edges[0].sources == ["A"]
    assert edges[0].targets == ["B"]
    assert edges[1].sources == ["B"]
    assert edges[1].targets == ["C"]


def test_infer_convergent():
    edges = infer_reactions_from_equation("A + B -> C", {"A", "B", "C"})
    assert len(edges) == 1
    assert sorted(edges[0].sources) == ["A", "B"]
    assert edges[0].targets == ["C"]


def test_infer_unknown_token_raises():
    with pytest.raises(SpecError, match="未知 molecule"):
        infer_reactions_from_equation("A -> Z", {"A", "B"})


def test_infer_via_from_dict_no_explicit_reactions():
    spec = PathwaySpec.from_dict({
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}, {"id": "B", "smiles": "CC"}],
        "equation": "A -> B",
    })
    assert len(spec.reactions) == 1
    assert spec.reactions[0].sources == ["A"]
    assert spec.reactions[0].targets == ["B"]
```

- [ ] **Step 2: 实现 `infer_reactions_from_equation`**

替换 `reaxfig/spec_loader.py` 中的占位：

```python
def infer_reactions_from_equation(equation, known_ids):
    if not equation or not equation.strip():
        raise SpecError("equation 不能为空", hint="填 'A -> B' 或 'A + B -> C'")
    steps = [s.strip() for s in equation.split("->")]
    if len(steps) < 2:
        raise SpecError(
            f"equation 缺少 '->': '{equation}'",
            hint="格式: 'A -> B' 或 'A + B -> C'",
        )
    edges = []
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
```

- [ ] **Step 3: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_spec_loader.py -v
```

预期：18 passed。

- [ ] **Step 4: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/spec_loader.py tests/unit/test_spec_loader.py
git commit -m "feat(loader): add equation-based reaction inference"
```

---

## Task 1.7: `reaxfig/__init__.py` 公共 API re-export

**Files:**
- Modify: `reaxfig/__init__.py`

- [ ] **Step 1: 写 __init__.py**

```python
"""reaxfig: Generate publication-ready reaction pathway SVG figures."""

from reaxfig.errors import (
    IOIssue, LayoutError, PaintError, ReaxfigError, RenderError, SpecError,
)
from reaxfig.schema import (
    Canvas, Molecule, PathwaySpec, ReactionEdge, Theme,
)
from reaxfig.spec_loader import load_spec, validate_spec

__version__ = "0.1.0+merge.dev0"   # must match pyproject.toml; PEP 440 local version label

__all__ = [
    "Canvas", "IOIssue", "LayoutError", "Molecule", "PaintError",
    "PathwaySpec", "ReactionEdge", "ReaxfigError", "RenderError",
    "SpecError", "Theme", "__version__", "load_spec", "validate_spec",
]
```

- [ ] **Step 2: 跑全部测试 + 静态检查**

```bash
cd /home/gakki/workspace
pytest
ruff check reaxfig/ tests/
mypy reaxfig/
```

- [ ] **Step 3: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/__init__.py
git commit -m "feat(repo): add public API re-exports in reaxfig/__init__.py"
```

---

# Phase 1 完成

- [x] errors.py：5 个异常类 + format()
- [x] schema.py：5 个 frozen dataclass
- [x] spec_loader.py：load_spec / validate_spec / from_dict / infer_reactions_from_equation
- [x] 公共 API re-export

**验证 Phase 1**：
```bash
cd /home/gakki/workspace
pytest tests/unit -v
ruff check reaxfig/
mypy reaxfig/
```

---

# Phase 2: render 层

> 目标：`from reaxfig import render_molecule` 能跑，能缓存，能 `--no-render` 跑过。PyMOL 不可用时给清晰错。TDD。

## Task 2.1: render.py — `render_molecule`（TDD）

**Files:**
- Create: `reaxfig/render.py`
- Create: `tests/unit/test_render.py`

- [ ] **Step 1: 写测试**

```python
# tests/unit/test_render.py
import shutil
from pathlib import Path

import pytest
from PIL import Image

from reaxfig.errors import RenderError
from reaxfig.render import render_molecule

pymol_available = shutil.which("pymol") is not None
skip_no_pymol = pytest.mark.skipif(
    not pymol_available, reason="PyMOL not installed (skip in unit test env)"
)


def test_render_molecule_invalid_smiles(tmp_path: Path):
    out = tmp_path / "x.png"
    with pytest.raises(RenderError, match="无法解析 SMILES"):
        render_molecule("not_a_smiles_xyz", out)


@skip_no_pymol
def test_render_molecule_writes_png(tmp_path: Path):
    out = tmp_path / "benzene.png"
    render_molecule("c1ccccc1", out, size=200)
    assert out.exists()
    img = Image.open(out)
    assert img.size[0] == 200 or img.size[1] == 200


@skip_no_pymol
def test_render_molecule_creates_parent_dir(tmp_path: Path):
    out = tmp_path / "sub" / "benzene.png"
    render_molecule("C", out, size=100)
    assert out.exists()
```

- [ ] **Step 2: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_render.py -v
```

预期：FAIL `ModuleNotFoundError`。

- [ ] **Step 3: 实现 render.py**

```python
# reaxfig/render.py
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem

from reaxfig.errors import RenderError

RDLogger.DisableLog("rdApp.*")

_PYMOL_BIN = "pymol"


def _pymol_binary():
    bin_ = shutil.which(_PYMOL_BIN)
    if bin_ is None:
        raise RenderError(
            f"PyMOL 二进制 '{_PYMOL_BIN}' 不在 PATH",
            hint=(
                "conda install -c conda-forge pymol-open-source"
                "  或在 spec.molecules.*.asset_path 提供预渲染 PNG"
            ),
        )
    return bin_


def render_molecule(smiles, output, size=480, label=True):
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise RenderError(
            f"无法解析 SMILES '{smiles}'",
            hint="检查字符串是否含非 SMILES 字符（空格、中文标点、错位括号等）",
        )
    pml_path = out.with_suffix(".pml")
    sdf_path = out.with_suffix(".sdf")
    pml_text = _build_pml(mol, out, sdf_path, size=size, label=label)
    sdf_path.write_text(Chem.MolToMolBlock(Chem.AddHs(mol) if False else mol), encoding="utf-8")
    # 上面这行用错了，下面重写
    m3d = Chem.AddHs(mol)
    AllChem.EmbedMolecule(m3d, randomSeed=42)
    AllChem.MMFFOptimizeMolecule(m3d)
    sdf_path.write_text(Chem.MolToMolBlock(m3d), encoding="utf-8")
    pml_path.write_text(pml_text, encoding="utf-8")
    bin_ = _pymol_binary()
    r = subprocess.run(
        [bin_, "-c", "-q", str(pml_path)],
        capture_output=True, text=True, timeout=120,
    )
    if r.returncode != 0:
        raise RenderError(
            f"PyMOL 退出码 {r.returncode}",
            hint="用 --log-level=debug 看 PyMOL 完整输出",
        )
    if not out.exists() or out.stat().st_size < 16_000:
        size_bytes = out.stat().st_size if out.exists() else 0
        raise RenderError(
            f"PyMOL 产出过小 ({size_bytes} bytes)，可能静默失败",
            hint="手动运行 pymol -c -q <pml> 排查；或换 asset_path 提供预渲染 PNG",
        )
    pml_path.unlink(missing_ok=True)
    sdf_path.unlink(missing_ok=True)
    return out


def _build_pml(mol, png_path, sdf_path, *, size, label):
    label_line = (
        'set label_font_id, 5; set label_size, -0.6; '
        'util.cbaw; bg_color white; '
        'set ray_opaque_background, off\n'
    ) if label else 'util.cbaw; bg_color white; '
    return (
        f"{label_line}"
        f"load {sdf_path}\n"
        f"hide everything\n"
        f"show sticks\n"
        f"show spheres\n"
        f"set stick_radius, 0.15\n"
        f"set sphere_scale, 0.22\n"
        f"zoom\n"
        f"ray {size}, {size}\n"
        f"png {png_path}, dpi=150\n"
        f"quit\n"
    )


def batch_render(smiles_list, output_dir, *, size=480, skip_existing=True):
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {}
    for i, smi in enumerate(smiles_list):
        key = str(i)
        target = out_dir / f"mol_{i:04d}.png"
        if skip_existing and target.exists() and target.stat().st_size >= 16_000:
            result[key] = target
            continue
        try:
            render_molecule(smi, target, size=size)
            result[key] = target
        except RenderError as e:
            result[key] = e
    return result
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_render.py -v
```

预期：
- `test_render_molecule_invalid_smiles` PASS
- 另两个 SKIP（无 PyMOL）或 PASS（有 PyMOL）

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/render.py tests/unit/test_render.py
git commit -m "feat(render): add render_molecule with RDKit + PyMOL pipeline"
```

---

## Task 2.2: render.py — `cached_or_render`

**Files:**
- Modify: `reaxfig/render.py`
- Modify: `tests/unit/test_render.py`

- [ ] **Step 1: 追加测试**

```python
def test_cached_or_render_uses_asset_path(tmp_path: Path):
    from reaxfig.render import cached_or_render
    from reaxfig.schema import Molecule
    pre = tmp_path / "pre.png"
    Image.new("RGBA", (1, 1), (0, 0, 0, 255)).save(pre)
    mol = Molecule(id="X", smiles="C", asset_path=str(pre))
    out = cached_or_render(mol, tmp_path / "cache", do_render=False)
    assert out == pre


def test_cached_or_render_no_render_missing_asset_raises(tmp_path: Path):
    from reaxfig.render import cached_or_render
    from reaxfig.schema import Molecule
    mol = Molecule(id="X", smiles="C")
    with pytest.raises(RenderError, match="无可用缓存或 asset_path"):
        cached_or_render(mol, tmp_path / "cache", do_render=False)
```

- [ ] **Step 2: 追加 `cached_or_render` 到 render.py**

在 `reaxfig/render.py` 顶部 `from reaxfig.errors import RenderError` 之后加：

```python
import hashlib
from reaxfig.schema import Molecule
```

然后在 `batch_render` 前追加：

```python
def cached_or_render(mol, cache_dir, *, do_render=True):
    if mol.asset_path:
        return Path(mol.asset_path)
    if not mol.smiles:
        raise RenderError(
            f"molecule '{mol.id}' 无 asset_path 也无 smiles",
            hint="二选一：填 smiles + 装 PyMOL，或填 asset_path 指向预渲染 PNG",
        )
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_key = hashlib.sha1(mol.smiles.encode("utf-8")).hexdigest()[:12]
    cached = cache_dir / f"{cache_key}.png"
    if cached.exists() and cached.stat().st_size >= 16_000:
        return cached
    if not do_render:
        raise RenderError(
            f"--no-render 模式下 molecule '{mol.id}' 无可用缓存或 asset_path",
            hint="去掉 --no-render，或先在外部用 reaxfig render 跑一次预热缓存",
        )
    render_molecule(mol.smiles, cached)
    return cached
```

- [ ] **Step 3: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_render.py -v
```

预期：5 个测试（原 3 个 + 新 2 个，PyMOL 相关 skip）。

- [ ] **Step 4: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/render.py tests/unit/test_render.py
git commit -m "feat(render): add cached_or_render helper for pipeline"
```

---

## Task 2.3: re-export render 到 `__init__.py`

**Files:**
- Modify: `reaxfig/__init__.py`

- [ ] **Step 1: 追加**

```python
from reaxfig.render import batch_render, cached_or_render, render_molecule
```

更新 `__all__` 加 `batch_render`、`cached_or_render`、`render_molecule`。

- [ ] **Step 2: 跑全测 + 静态**

```bash
cd /home/gakki/workspace
pytest tests/unit -v
ruff check reaxfig/
mypy reaxfig/
```

- [ ] **Step 3: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/__init__.py
git commit -m "feat(render): re-export render_molecule / batch_render in public API"
```

---

# Phase 2 完成

- [x] `render_molecule`：RDKit+PyMOL 完整管线
- [x] `batch_render`
- [x] `cached_or_render`：asset_path / 缓存 / 渲染三级 fallback
- [x] 异常：SMILES 失败、PyMOL 不可用、产出过小
- [x] 公共 API re-export

**验证 Phase 2**：
```bash
cd /home/gakki/workspace
pytest tests/unit -v
```

---

# Phase 3: layout 类型 + linear 算法

> 目标：`from reaxfig import compute_layout` 能跑，linear 算法覆盖主链 + side_products。

## Task 3.1: layout/types.py + layout 包骨架

**Files:**
- Create: `reaxfig/layout/__init__.py`
- Create: `reaxfig/layout/types.py`

- [ ] **Step 1: 写 types.py**

```python
# reaxfig/layout/types.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

NodeRole = Literal["main", "side", "input"]
EdgePathKind = Literal["main", "side", "convergent"]


@dataclass(frozen=True)
class NodeBox:
    mol_id: str
    x: float
    y: float
    width: float
    height: float
    role_in_layout: NodeRole
    color_index: int
    step_index: int | None


@dataclass(frozen=True)
class EdgePath:
    from_id: str
    to_id: str
    svg_path_d: str
    kind: EdgePathKind
    color_index: int
    label: str | None = None
    label_anchor: tuple[float, float] | None = None


@dataclass(frozen=True)
class StepMark:
    x: float
    y: float
    number: int
    title: str | None = None
    equation_text: str | None = None
    color_index: int = 0


@dataclass(frozen=True)
class LayoutResult:
    nodes: list[NodeBox]
    edges: list[EdgePath]
    steps: list[StepMark]
    canvas_used: tuple[float, float]
```

- [ ] **Step 2: layout/__init__.py 空壳**

```python
"""Layout engine: pure geometry, no SVG strings, no I/O."""
```

- [ ] **Step 3: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/layout/
git commit -m "feat(layout): add types (NodeBox, EdgePath, StepMark, LayoutResult)"
```

---

## Task 3.2: layout/linear.py（TDD）

**Files:**
- Create: `reaxfig/layout/linear.py`
- Create: `tests/unit/test_layout_linear.py`

- [ ] **Step 1: 写测试**

```python
# tests/unit/test_layout_linear.py
import pytest

from reaxfig.layout.linear import linear_layout
from reaxfig.schema import Molecule, PathwaySpec, ReactionEdge


def _spec(ids, side_products=None):
    molecules = {i: Molecule(id=i, smiles="C") for i in ids}
    reactions = [
        ReactionEdge(sources=[ids[i]], targets=[ids[i + 1]])
        for i in range(len(ids) - 1)
    ]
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
```

- [ ] **Step 2: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_layout_linear.py -v
```

预期：FAIL `ModuleNotFoundError`。

- [ ] **Step 3: 实现 linear.py**

```python
# reaxfig/layout/linear.py
from __future__ import annotations

from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
from reaxfig.schema import PathwaySpec


def linear_layout(spec):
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

    nodes = []
    edges = []
    steps = []

    main_x = 200
    side_x = main_x + main_w + side_offset_x

    main_node_by_id = {}
    for i, mid in enumerate(main_chain):
        if mid not in spec.molecules:
            continue
        y = title_band + top_margin + i * (main_h + main_gap_y)
        nb = NodeBox(
            mol_id=mid, x=main_x, y=y,
            width=main_w, height=main_h,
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
        edges.append(EdgePath(
            from_id=a, to_id=b, svg_path_d=d, kind="main",
            color_index=a_node.color_index,
        ))
        steps.append(StepMark(
            x=a_node.x - 80,
            y=(a_node.y + a_node.height + b_node.y) / 2,
            number=i + 1,
            color_index=a_node.color_index,
        ))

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
            nodes.append(NodeBox(
                mol_id=sp_id, x=side_x, y=sy + j * (side_h + 20),
                width=side_w, height=side_h,
                role_in_layout="side",
                color_index=ci, step_index=None,
            ))
            arrow_y = src_node.y + main_h / 2
            d = (
                f"M{src_node.x + src_node.width:.1f} {arrow_y:.1f} "
                f"L{side_x:.1f} {arrow_y:.1f}"
            )
            edges.append(EdgePath(
                from_id=src, to_id=sp_id, svg_path_d=d, kind="side",
                color_index=ci, label=edge.label,
            ))

    max_x = max((n.x + n.width for n in nodes), default=0)
    max_y = max((n.y + n.height for n in nodes), default=0)
    return LayoutResult(nodes=nodes, edges=edges, steps=steps, canvas_used=(max_x, max_y))


def _infer_main_chain(spec):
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
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_layout_linear.py -v
```

预期：6 passed。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/layout/linear.py tests/unit/test_layout_linear.py
git commit -m "feat(layout): add linear algorithm with side_products"
```

---

## Task 3.3: layout/__init__.py — compute_layout 分发

**Files:**
- Modify: `reaxfig/layout/__init__.py`
- Create: `reaxfig/layout/convergent.py`（骨架）
- Modify: `reaxfig/__init__.py`

- [ ] **Step 1: 替换 layout/__init__.py**

```python
"""Layout engine: pure geometry, no SVG strings, no I/O."""
from __future__ import annotations

from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
from reaxfig.schema import PathwaySpec


def compute_layout(spec):
    mode = spec.layout or _auto_detect(spec)
    if mode == "linear":
        from reaxfig.layout.linear import linear_layout
        return linear_layout(spec)
    if mode == "convergent":
        from reaxfig.layout.convergent import convergent_layout
        return convergent_layout(spec)
    raise ValueError(f"Unknown layout mode: {mode}")


def _auto_detect(spec):
    if any(len(e.sources) > 1 for e in spec.reactions):
        return "convergent"
    return "linear"


__all__ = ["LayoutResult", "NodeBox", "EdgePath", "StepMark", "compute_layout"]
```

- [ ] **Step 2: convergent 骨架**

```python
# reaxfig/layout/convergent.py
from __future__ import annotations

from reaxfig.layout.types import LayoutResult
from reaxfig.schema import PathwaySpec


def convergent_layout(spec):
    raise NotImplementedError("convergent_layout to be implemented in Phase 4")
```

- [ ] **Step 3: 追加测试**

```python
# tests/unit/test_layout_linear.py 末尾追加
def test_compute_layout_dispatches_to_linear():
    from reaxfig.layout import compute_layout
    spec = _spec(["A", "B", "C"])
    res = compute_layout(spec)
    assert len(res.nodes) == 3
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_layout_linear.py -v
```

预期：7 passed。

- [ ] **Step 5: re-export `compute_layout` 到 `__init__.py`**

```python
from reaxfig.layout import compute_layout
```

更新 `__all__`。

- [ ] **Step 6: 跑全测 + 静态**

```bash
cd /home/gakki/workspace
pytest tests/unit -v
ruff check reaxfig/
mypy reaxfig/
```

- [ ] **Step 7: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/layout/ reaxfig/__init__.py tests/unit/test_layout_linear.py
git commit -m "feat(layout): add compute_layout dispatcher with auto-detect"
```

---

# Phase 3 完成

**验证 Phase 3**：
```bash
cd /home/gakki/workspace
pytest tests/unit -v
```

---

# Phase 4: layout convergent 算法

## Task 4.1: convergent 实现（TDD）

**Files:**
- Modify: `reaxfig/layout/convergent.py`
- Create: `tests/unit/test_layout_convergent.py`

- [ ] **Step 1: 写测试**

```python
# tests/unit/test_layout_convergent.py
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
        title="t", molecules=molecules, reactions=reactions,
        layout="convergent",
    )


def test_convergent_two_branches_merge_centered():
    spec = _spec([["A"], ["B"]], "C")
    res = convergent_layout(spec)
    nodes_by_id = {n.mol_id: n for n in res.nodes}
    a, b, c = nodes_by_id["A"], nodes_by_id["B"], nodes_by_id["C"]
    assert c.x == pytest.approx((a.x + b.x) / 2, abs=5)
    assert c.y > a.y and c.y > b.y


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
    with pytest.raises(LayoutError, match="分支数.*超过"):
        convergent_layout(spec)
```

- [ ] **Step 2: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_layout_convergent.py -v
```

预期：FAIL `NotImplementedError`。

- [ ] **Step 3: 实现 convergent.py**

```python
# reaxfig/layout/convergent.py
from __future__ import annotations

from reaxfig.errors import LayoutError
from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
from reaxfig.schema import PathwaySpec


def convergent_layout(spec):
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
            hint="要么加一条 sources 长度 >1 的 reaction，要么改 layout=linear",
        )
    if len(convergent_edges) > 1:
        raise LayoutError(
            f"convergent 不支持多合流点（{len(convergent_edges)} 条合流边）",
            hint="拆成多个 spec 分别 build",
        )
    merge = convergent_edges[0]
    branches = merge.sources
    target = merge.targets[0]
    if len(branches) > theme.max_branches:
        raise LayoutError(
            f"convergent 分支数 {len(branches)} 超过 max_branches={theme.max_branches}",
            hint=f"减少分支数，或在 spec.theme.max_branches 提高上限",
        )

    branch_chains = []
    for branch_start in branches:
        chain = [branch_start]
        for r in spec.reactions:
            if r.targets and r.targets[0] == chain[0] and len(r.sources) == 1:
                chain.insert(0, r.sources[0])
        branch_chains.append(chain)

    nodes = []
    edges = []
    steps = []
    branch_node_by_id = {}
    for bi, chain in enumerate(branch_chains):
        bx = 200 + bi * (main_w + branch_gap_x)
        for ci, mid in enumerate(chain):
            if mid not in spec.molecules:
                continue
            y = title_band + 80 + ci * (main_h + 60)
            nb = NodeBox(
                mol_id=mid, x=bx, y=y,
                width=main_w, height=main_h,
                role_in_layout="main",
                color_index=bi % len(palette),
                step_index=ci,
            )
            nodes.append(nb)
            branch_node_by_id[mid] = nb

    for bi, chain in enumerate(branch_chains):
        for i in range(len(chain) - 1):
            a, b = chain[i], chain[i + 1]
            if a not in branch_node_by_id or b not in branch_node_by_id:
                continue
            an, bn = branch_node_by_id[a], branch_node_by_id[b]
            d = (
                f"M{an.x + an.width / 2:.1f} {an.y + an.height:.1f} "
                f"L{bn.x + bn.width / 2:.1f} {bn.y:.1f}"
            )
            edges.append(EdgePath(
                from_id=a, to_id=b, svg_path_d=d, kind="main",
                color_index=an.color_index,
            ))

    if target in spec.molecules:
        chain_xs = [n.x for n in branch_node_by_id.values() if n.mol_id in branches]
        if not chain_xs:
            chain_xs = [200.0]
        centre_x = (min(chain_xs) + max(chain_xs)) / 2
        max_branch_y = max((n.y + n.height for n in branch_node_by_id.values()), default=0)
        ty = max_branch_y + 100
        target_node = NodeBox(
            mol_id=target, x=centre_x - main_w / 2, y=ty,
            width=main_w, height=main_h,
            role_in_layout="main", color_index=0, step_index=None,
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
        edges.append(EdgePath(
            from_id=branch_start, to_id=target, svg_path_d=d,
            kind="convergent", color_index=0,
        ))

    max_x = max((n.x + n.width for n in nodes), default=0)
    max_y = max((n.y + n.height for n in nodes), default=0)
    return LayoutResult(nodes=nodes, edges=edges, steps=steps, canvas_used=(max_x, max_y))
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_layout_convergent.py -v
```

预期：4 passed。

- [ ] **Step 5: 跑全测 + 静态**

```bash
cd /home/gakki/workspace
pytest tests/unit -v
ruff check reaxfig/
mypy reaxfig/
```

- [ ] **Step 6: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/layout/convergent.py tests/unit/test_layout_convergent.py
git commit -m "feat(layout): add convergent algorithm with single-merge and max_branches"
```

---

# Phase 4 完成

**验证 Phase 4**：
```bash
cd /home/gakki/workspace
pytest tests/unit -v
```

---

# Phase 5: painter

> 目标：`from reaxfig import render_svg` 能跑，输出自包含 SVG，base64 嵌入 PNG。

## Task 5.1: painter 注册表 + 协议

**Files:**
- Create: `reaxfig/painter/__init__.py`
- Create: `reaxfig/painter/registry.py`
- Create: `reaxfig/painter/card_theme.py`（stub）

- [ ] **Step 1: 写 registry.py**

```python
# reaxfig/painter/registry.py
from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
    from reaxfig.schema import Molecule, PathwaySpec


class Theme(Protocol):
    name: str

    def render(self, spec, layout, assets): ...
    def render_defs(self): ...
    def render_molecule_card(self, node, mol, asset_b64, color): ...
    def render_edge(self, edge, color): ...
    def render_step_mark(self, step, color): ...
    def render_title(self, spec): ...


THEMES: dict[str, type] = {}


def register_theme(name, cls):
    if name in THEMES:
        raise ValueError(f"Theme '{name}' already registered")
    THEMES[name] = cls


def get_theme_class(name):
    if name not in THEMES:
        raise ValueError(f"Unknown theme: {name}. Available: {sorted(THEMES)}")
    return THEMES[name]
```

- [ ] **Step 2: 写 card_theme.py stub**

```python
# reaxfig/painter/card_theme.py
from __future__ import annotations

from reaxfig.layout.types import LayoutResult
from reaxfig.painter.registry import Theme
from reaxfig.schema import PathwaySpec


class CardTheme:
    name = "card"

    def render(self, spec, layout, assets):
        return '<svg xmlns="http://www.w3.org/2000/svg"></svg>'

    def render_defs(self):
        return ""

    def render_molecule_card(self, node, mol, asset_b64, color):
        return ""

    def render_edge(self, edge, color):
        return ""

    def render_step_mark(self, step, color):
        return ""

    def render_title(self, spec):
        return ""
```

- [ ] **Step 3: 写 painter/__init__.py**

```python
# reaxfig/painter/__init__.py
from __future__ import annotations

from reaxfig.errors import PaintError
from reaxfig.layout.types import LayoutResult
from reaxfig.painter.card_theme import CardTheme
from reaxfig.painter.registry import Theme, get_theme_class, register_theme
from reaxfig.schema import PathwaySpec

register_theme("card", CardTheme)


def render_svg(spec, layout, assets):
    try:
        theme_cls = get_theme_class(spec.theme.name)
    except ValueError as e:
        raise PaintError(str(e), hint="检查 spec.theme.name 字段") from e
    theme = theme_cls()
    return theme.render(spec, layout, assets)


__all__ = ["Theme", "register_theme", "get_theme_class", "render_svg"]
```

- [ ] **Step 4: 跑 import smoke**

```bash
cd /home/gakki/workspace
python -c "from reaxfig.painter import render_svg; print('OK')"
```

预期：打印 `OK`。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/painter/
git commit -m "feat(painter): add registry + theme protocol + card_theme stub"
```

---

## Task 5.2: painter/svg_builder.py — 原语函数（TDD）

**Files:**
- Create: `reaxfig/painter/svg_builder.py`
- Create: `tests/unit/test_painter.py`

- [ ] **Step 1: 写 svg_builder.py**

```python
# reaxfig/painter/svg_builder.py
from __future__ import annotations

import base64
import mimetypes
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape


def embed_png_b64(path):
    p = Path(path)
    mime, _ = mimetypes.guess_type(str(p))
    mime = mime or "image/png"
    data = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def make_marker(color, marker_id):
    return (
        f'<marker id="{marker_id}" markerWidth="10" markerHeight="10" '
        f'refX="8" refY="3" orient="auto" markerUnits="strokeWidth">'
        f'<path d="M0,0 L0,6 L9,3 z" fill="{xml_escape(color)}"/>'
        f'</marker>'
    )


def make_defs(palette):
    parts = [
        '<defs>',
        '<filter id="card-shadow" x="-10%" y="-10%" width="120%" height="120%">',
        '<feGaussianBlur stdDeviation="1.2"/>',
        '<feOffset dx="0" dy="1" result="offsetblur"/>',
        '<feComponentTransfer><feFuncA type="linear" slope="0.25"/></feComponentTransfer>',
        '<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>',
        '</filter>',
    ]
    for i, color in enumerate(palette):
        parts.append(make_marker(color, f"arrow-main-{i}"))
    parts.append('</defs>')
    return "\n".join(parts)


def make_molecule_card(*, mol_id, x, y, width, height, asset_b64, color, label, formula=None):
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
        f'{xml_escape(label)}</text>'
    )
    parts.append('</g>')
    return "\n".join(parts)


def make_edge(*, edge_id, svg_path_d, color, kind, color_index, label=None, label_anchor=None):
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
    parts.append('</g>')
    return "\n".join(parts)


def make_step_mark(*, x, y, number, color):
    return (
        f'<g id="step-{number}">'
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="13" font-weight="bold" '
        f'fill="{xml_escape(color)}">Step {number}</text>'
        f'</g>'
    )


def make_title(title, canvas_width):
    return (
        f'<text x="{canvas_width / 2:.1f}" y="34" font-size="20" '
        f'font-weight="bold" text-anchor="middle" fill="#111">'
        f'{xml_escape(title)}</text>'
    )
```

- [ ] **Step 2: 写测试**

```python
# tests/unit/test_painter.py
from reaxfig.painter.svg_builder import (
    embed_png_b64, make_defs, make_edge, make_molecule_card,
    make_step_mark, make_title,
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
```

- [ ] **Step 3: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_painter.py -v
```

预期：6 passed。

- [ ] **Step 4: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/painter/svg_builder.py tests/unit/test_painter.py
git commit -m "feat(painter): add svg_builder primitives (defs, card, edge, step, title)"
```

---

## Task 5.3: painter/card_theme.py — 完整实现

**Files:**
- Modify: `reaxfig/painter/card_theme.py`
- Modify: `tests/unit/test_painter.py`

- [ ] **Step 1: 替换 card_theme.py**

```python
# reaxfig/painter/card_theme.py
from __future__ import annotations

from reaxfig.layout.types import EdgePath, LayoutResult, NodeBox, StepMark
from reaxfig.painter import svg_builder as sb
from reaxfig.painter.registry import Theme
from reaxfig.schema import Molecule, PathwaySpec


class CardTheme:
    name = "card"

    def render(self, spec, layout, assets):
        w, h = spec.canvas.width, spec.canvas.height
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
            sb.make_defs(spec.theme.palette),
            f'<rect width="100%" height="100%" fill="{spec.canvas.background}"/>',
        ]
        if spec.canvas.show_title:
            parts.append(sb.make_title(spec.title, w))
        parts.append('<g class="cards">')
        for node in layout.nodes:
            mol = spec.molecules[node.mol_id]
            color = spec.theme.palette[node.color_index % len(spec.theme.palette)]
            parts.append(sb.make_molecule_card(
                mol_id=node.mol_id, x=node.x, y=node.y,
                width=node.width, height=node.height,
                asset_b64=assets.get(node.mol_id, ""),
                color=color, label=mol.display_label, formula=mol.formula,
            ))
        parts.append('</g>')
        parts.append('<g class="edges">')
        for edge in layout.edges:
            color = spec.theme.palette[edge.color_index % len(spec.theme.palette)]
            parts.append(sb.make_edge(
                edge_id=f"{edge.from_id}-{edge.to_id}",
                svg_path_d=edge.svg_path_d, color=color,
                kind=edge.kind, color_index=edge.color_index,
                label=edge.label, label_anchor=edge.label_anchor,
            ))
        parts.append('</g>')
        parts.append('<g class="step-marks">')
        for step in layout.steps:
            color = spec.theme.palette[step.color_index % len(spec.theme.palette)]
            parts.append(sb.make_step_mark(x=step.x, y=step.y, number=step.number, color=color))
        parts.append('</g>')
        parts.append('</svg>')
        return "\n".join(parts)

    def render_defs(self):
        return sb.make_defs([])

    def render_molecule_card(self, node, mol, asset_b64, color):
        return sb.make_molecule_card(
            mol_id=node.mol_id, x=node.x, y=node.y,
            width=node.width, height=node.height,
            asset_b64=asset_b64, color=color,
            label=mol.display_label, formula=mol.formula,
        )

    def render_edge(self, edge, color):
        return sb.make_edge(
            edge_id=f"{edge.from_id}-{edge.to_id}",
            svg_path_d=edge.svg_path_d, color=color, kind=edge.kind,
            color_index=edge.color_index,
            label=edge.label, label_anchor=edge.label_anchor,
        )

    def render_step_mark(self, step, color):
        return sb.make_step_mark(x=step.x, y=step.y, number=step.number, color=color)

    def render_title(self, spec):
        return sb.make_title(spec.title, spec.canvas.width)
```

- [ ] **Step 2: 追加测试**

```python
# tests/unit/test_painter.py 末尾追加
from reaxfig.layout import compute_layout
from reaxfig.painter import render_svg
from reaxfig.painter.svg_builder import embed_png_b64
from reaxfig.schema import Molecule, PathwaySpec, ReactionEdge, Theme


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
```

- [ ] **Step 3: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_painter.py -v
```

预期：9 passed。

- [ ] **Step 4: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/painter/card_theme.py tests/unit/test_painter.py
git commit -m "feat(painter): implement CardTheme rendering full SVG"
```

---

## Task 5.4: re-export painter

**Files:**
- Modify: `reaxfig/__init__.py`

- [ ] **Step 1: 追加**

```python
from reaxfig.painter import render_svg
```

更新 `__all__`。

- [ ] **Step 2: 跑全测 + 静态**

```bash
cd /home/gakki/workspace
pytest tests/unit -v
ruff check reaxfig/
mypy reaxfig/
```

- [ ] **Step 3: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/__init__.py
git commit -m "feat(painter): re-export render_svg in public API"
```

---

# Phase 5 完成

**验证 Phase 5**：
```bash
cd /home/gakki/workspace
pytest tests/unit -v
```

---

# Phase 6: pipeline + CLI

> 目标：`reaxfig build spec.yaml` 一行出 SVG；`reaxfig render / validate / info` 全可用。

## Task 6.1: pipeline.py — `build_pathway`（TDD）

**Files:**
- Create: `reaxfig/pipeline.py`
- Create: `tests/unit/test_pipeline.py`

- [ ] **Step 1: 写测试**

```python
# tests/unit/test_pipeline.py
import json
from pathlib import Path

import pytest
import yaml

from reaxfig.errors import RenderError
from reaxfig.pipeline import build_pathway


def _spec_with_assets(tmp_path, ids):
    spec = {
        "title": "T",
        "molecules": [
            {"id": i, "asset_path": str(tmp_path / f"{i}.png"), "formula": i}
            for i in ids
        ],
        "reactions": [{"from": [ids[0]], "to": [ids[1]]}],
        "main_chain": list(ids),
    }
    p = tmp_path / "spec.yaml"
    p.write_text(yaml.safe_dump(spec), encoding="utf-8")
    for i in ids:
        from PIL import Image
        Image.new("RGBA", (1, 1), (0, 0, 0, 255)).save(tmp_path / f"{i}.png")
    return p


def test_build_pathway_creates_svg_and_manifest(tmp_path):
    spec = _spec_with_assets(tmp_path, ["A", "B"])
    out = tmp_path / "out"
    svg = build_pathway(spec, out, do_render=False)
    assert svg == out / "pathway.svg"
    assert svg.exists()
    assert (out / "manifest.json").exists()


def test_build_pathway_no_render_missing_asset_raises(tmp_path):
    from PIL import Image
    Image.new("RGBA", (1, 1)).save(tmp_path / "A.png")
    spec = {
        "title": "T",
        "molecules": [
            {"id": "A", "asset_path": str(tmp_path / "A.png")},
            {"id": "B", "smiles": "C"},
        ],
        "reactions": [{"from": ["A"], "to": ["B"]}],
        "main_chain": ["A", "B"],
    }
    p = tmp_path / "s.yaml"
    p.write_text(yaml.safe_dump(spec), encoding="utf-8")
    with pytest.raises(RenderError, match="无可用缓存或 asset_path"):
        build_pathway(p, tmp_path / "out", do_render=False)


def test_manifest_json_has_required_keys(tmp_path):
    spec = _spec_with_assets(tmp_path, ["A", "B"])
    out = tmp_path / "out"
    build_pathway(spec, out, do_render=False)
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["title"] == "T"
    assert "A" in manifest["molecules"]
    assert "pathway.svg" in manifest["artifacts"]["pathway_svg"]
```

- [ ] **Step 2: 实现 pipeline.py**

```python
# reaxfig/pipeline.py
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from reaxfig.layout import compute_layout
from reaxfig.painter import render_svg
from reaxfig.render import cached_or_render
from reaxfig.spec_loader import load_spec


def build_pathway(spec_path, output_dir, *, do_render=True, write_manifest=True):
    spec = load_spec(spec_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    assets_dir = out / "molecules"
    assets_dir.mkdir(exist_ok=True)
    assets = {}
    for mol_id, mol in spec.molecules.items():
        png = cached_or_render(mol, assets_dir, do_render=do_render)
        assets[mol_id] = str(png)
    layout = compute_layout(spec)
    svg = render_svg(spec, layout, assets)
    svg_path = out / "pathway.svg"
    svg_path.write_text(svg, encoding="utf-8")
    if write_manifest:
        _write_manifest(spec, layout, assets, svg_path, out)
    return svg_path


def _write_manifest(spec, layout, assets, svg_path, out_dir):
    manifest = {
        "title": spec.title,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "layout_mode": spec.layout or "auto",
        "molecules": {
            mol_id: {"asset": assets[mol_id], "smiles": mol.smiles, "formula": mol.formula}
            for mol_id, mol in spec.molecules.items()
        },
        "reactions": [
            {
                "from": list(e.sources), "to": list(e.targets),
                "side_products": list(e.side_products), "label": e.label,
            }
            for e in spec.reactions
        ],
        "layout": {
            "nodes": [
                {
                    "mol_id": n.mol_id, "x": n.x, "y": n.y,
                    "width": n.width, "height": n.height, "role": n.role_in_layout,
                }
                for n in layout.nodes
            ],
            "edges": [
                {"from": e.from_id, "to": e.to_id, "kind": e.kind, "d": e.svg_path_d}
                for e in layout.edges
            ],
            "canvas_used": list(layout.canvas_used),
        },
        "artifacts": {"pathway_svg": str(svg_path.relative_to(out_dir))},
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
```

- [ ] **Step 3: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_pipeline.py -v
```

预期：3 passed。

- [ ] **Step 4: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/pipeline.py tests/unit/test_pipeline.py
git commit -m "feat(pipeline): add build_pathway with manifest.json"
```

---

## Task 6.2: cli.py — argparse + 4 子命令（TDD）

**Files:**
- Create: `reaxfig/cli.py`
- Create: `tests/unit/test_cli.py`

- [ ] **Step 1: 写测试**

```python
# tests/unit/test_cli.py
import shutil
from pathlib import Path

import pytest
import yaml

from reaxfig.cli import main


def test_cli_build_no_render(tmp_path, tmp_png):
    from PIL import Image
    Image.new("RGBA", (1, 1)).save(tmp_path / "A.png")
    Image.new("RGBA", (1, 1)).save(tmp_path / "B.png")
    spec = {
        "title": "t",
        "molecules": [
            {"id": "A", "asset_path": str(tmp_path / "A.png")},
            {"id": "B", "asset_path": str(tmp_path / "B.png")},
        ],
        "reactions": [{"from": ["A"], "to": ["B"]}],
        "main_chain": ["A", "B"],
    }
    sp = tmp_path / "s.yaml"
    sp.write_text(yaml.safe_dump(spec), encoding="utf-8")
    rc = main(["build", str(sp), "-o", str(tmp_path / "out"), "--no-render"])
    assert rc == 0
    assert (tmp_path / "out" / "pathway.svg").exists()


def test_cli_validate_ok(tmp_path, capsys):
    spec = {
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}],
        "reactions": [{"from": ["A"], "to": ["A"]}],
        "main_chain": ["A"],
    }
    sp = tmp_path / "s.yaml"
    sp.write_text(yaml.safe_dump(spec), encoding="utf-8")
    rc = main(["validate", str(sp)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "OK" in out


def test_cli_validate_failure_returns_1(tmp_path, capsys):
    spec = {
        "title": "t",
        "molecules": [{"id": "BAD ID", "smiles": "C"}],
        "reactions": [{"from": ["BAD ID"], "to": ["BAD ID"]}],
        "main_chain": ["BAD ID"],
    }
    sp = tmp_path / "s.yaml"
    sp.write_text(yaml.safe_dump(spec), encoding="utf-8")
    rc = main(["validate", str(sp)])
    assert rc == 1
    err = capsys.readouterr().err
    assert "ERROR [spec]" in err
    assert "id 不合法" in err


def test_cli_info_prints_summary(tmp_path, capsys):
    spec = {
        "title": "MyPath",
        "molecules": [{"id": "A", "smiles": "C"}, {"id": "B", "smiles": "CC"}],
        "reactions": [{"from": ["A"], "to": ["B"]}],
    }
    sp = tmp_path / "s.yaml"
    sp.write_text(yaml.safe_dump(spec), encoding="utf-8")
    rc = main(["info", str(sp)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MyPath" in out
    assert "molecules: 2" in out
    assert "reactions: 1" in out


def test_cli_missing_spec_returns_1(tmp_path, capsys):
    rc = main(["build", str(tmp_path / "missing.yaml")])
    assert rc == 1
    err = capsys.readouterr().err
    assert "ERROR [spec]" in err
```

- [ ] **Step 2: 实现 cli.py**

```python
# reaxfig/cli.py
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from reaxfig.errors import ReaxfigError
from reaxfig.layout import compute_layout
from reaxfig.pipeline import build_pathway
from reaxfig.render import render_molecule
from reaxfig.spec_loader import load_spec, validate_spec

log = logging.getLogger("reaxfig")


def main(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "log_level"):
        args.log_level = "info"
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(levelname)s %(message)s",
    )
    try:
        return args.func(args)
    except ReaxfigError as e:
        print(e.format(), file=sys.stderr)
        return e.exit_code
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    except Exception as e:
        if getattr(args, "log_level", "info") == "debug":
            raise
        print(f"INTERNAL ERROR [{type(e).__name__}]: {e}", file=sys.stderr)
        print("  提示: 用 --log-level=debug 获取堆栈", file=sys.stderr)
        return 99


def _build_parser():
    p = argparse.ArgumentParser(prog="reaxfig", description="Reaction pathway SVG generator")
    p.add_argument("--log-level", choices=["debug", "info", "warn", "error"], default="info")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_build = sub.add_parser("build", help="Build pathway SVG from spec")
    p_build.add_argument("spec", type=Path)
    p_build.add_argument("-o", "--output-dir", type=Path, default=None)
    p_build.add_argument("--no-render", dest="do_render", action="store_false")
    p_build.add_argument("--no-manifest", dest="write_manifest", action="store_false")
    p_build.set_defaults(func=_cmd_build)

    p_render = sub.add_parser("render", help="Render SMILES to PNG")
    p_render.add_argument("smiles", nargs="+")
    p_render.add_argument("-o", "--output", type=Path, required=True)
    p_render.add_argument("--size", type=int, default=480)
    p_render.set_defaults(func=_cmd_render)

    p_validate = sub.add_parser("validate", help="Validate spec without rendering")
    p_validate.add_argument("spec", type=Path)
    p_validate.set_defaults(func=_cmd_validate)

    p_info = sub.add_parser("info", help="Print spec summary")
    p_info.add_argument("spec", type=Path)
    p_info.set_defaults(func=_cmd_info)

    return p


def _cmd_build(args):
    out_dir = args.output_dir or Path("out") / args.spec.stem
    svg_path = build_pathway(
        args.spec, out_dir, do_render=args.do_render, write_manifest=args.write_manifest
    )
    print(f"✓ wrote {svg_path}")
    return 0


def _cmd_render(args):
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    for i, smi in enumerate(args.smiles):
        target = out / (f"mol_{i:04d}.png" if len(args.smiles) > 1 else "mol.png")
        render_molecule(smi, target, size=args.size)
        print(f"✓ wrote {target}")
    return 0


def _cmd_validate(args):
    spec = load_spec(args.spec)
    validate_spec(spec)
    print("OK")
    return 0


def _cmd_info(args):
    spec = load_spec(args.spec)
    layout = compute_layout(spec)
    print(f"title: {spec.title}")
    print(f"molecules: {len(spec.molecules)}")
    print(f"reactions: {len(spec.reactions)}")
    print(f"layout: {spec.layout or 'auto'}")
    print(f"canvas_used: {layout.canvas_used[0]:.0f} x {layout.canvas_used[1]:.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 3: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_cli.py -v
```

预期：5 passed。

- [ ] **Step 4: 手动 smoke**

```bash
cd /home/gakki/workspace
python -c "from PIL import Image; Image.new('RGBA', (1,1)).save('/tmp/x.png')"
cat > /tmp/s.yaml <<'YAML'
title: t
molecules:
  - {id: A, asset_path: /tmp/x.png}
  - {id: B, asset_path: /tmp/x.png}
reactions:
  - {from: [A], to: [B]}
main_chain: [A, B]
YAML
reaxfig build /tmp/s.yaml -o /tmp/out --no-render
ls /tmp/out/
```

预期：`pathway.svg` 和 `manifest.json`。

- [ ] **Step 5: 跑全测 + 静态**

```bash
cd /home/gakki/workspace
pytest tests/unit -v
ruff check reaxfig/
mypy reaxfig/
```

- [ ] **Step 6: Commit**

```bash
cd /home/gakki/workspace
git add reaxfig/cli.py tests/unit/test_cli.py
git commit -m "feat(cli): add argparse with build / render / validate / info subcommands"
```

---

# Phase 6 完成

**验证 Phase 6**：
```bash
cd /home/gakki/workspace
pytest tests/unit -v
ruff check reaxfig/
mypy reaxfig/
```

---

# Phase 7: 测试金字塔 + CI 绿

> 目标：集成测试 4 个 example 全跑通；CI 绿；覆盖率 ≥ 85%。

## Task 7.1: 集成测试骨架 + 第一个 example

**Files:**
- Create: `tests/integration/test_end_to_end.py`
- Create: `examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml`
- Create: `examples/openclaw_reacnet/HMF_Formaldehyde_Path/assets/*.png`（占位）

- [ ] **Step 1: 写 HMF spec**

`examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml`：

```yaml
title: "HMF → Formaldehyde Pathway"
molecules:
  - id: HMF
    asset_path: assets/HMF.png
    formula: C₆H₆O₃
    role: reactant
  - id: C3H5O2
    asset_path: assets/C3H5O2.png
    formula: C₃H₅O₂
    role: intermediate
  - id: CH2O
    asset_path: assets/CH2O.png
    formula: CH₂O
    role: product
  - id: C3HO
    asset_path: assets/C3HO.png
    formula: C₃HO
    role: side
  - id: C2H3O
    asset_path: assets/C2H3O.png
    formula: C₂H₃O
    role: side
reactions:
  - from: [HMF]
    to: [C3H5O2]
    side_products: [C3HO]
    label: "+ C₃HO"
  - from: [C3H5O2]
    to: [CH2O]
    side_products: [C2H3O]
    label: "+ C₂H₃O"
main_chain: [HMF, C3H5O2, CH2O]
layout: linear
```

- [ ] **Step 2: 生成占位 PNG 资源（先用 PIL，Phase 8 用 PyMOL 替换）**

```bash
cd /home/gakki/workspace
mkdir -p examples/openclaw_reacnet/HMF_Formaldehyde_Path/assets
python3 -c "
from PIL import Image
for mol_id in ['HMF', 'C3H5O2', 'CH2O', 'C3HO', 'C2H3O']:
    Image.new('RGBA', (200, 200), (255, 255, 255, 255)).save(
        f'examples/openclaw_reacnet/HMF_Formaldehyde_Path/assets/{mol_id}.png'
    )
"
```

- [ ] **Step 3: 写集成测试**

```python
# tests/integration/test_end_to_end.py
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from reaxfig.cli import main

EXAMPLES = [
    "examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml",
]


@pytest.mark.parametrize("spec_rel", EXAMPLES)
def test_build_with_assets_no_pymol(repo_root, tmp_path, spec_rel):
    spec_path = repo_root / spec_rel
    if not spec_path.exists():
        pytest.skip(f"Example not yet migrated: {spec_rel}")
    rc = main(["build", str(spec_path), "-o", str(tmp_path), "--no-render"])
    assert rc == 0, f"build failed for {spec_rel}"
    svg = tmp_path / "pathway.svg"
    assert svg.exists()
    manifest = tmp_path / "manifest.json"
    assert manifest.exists()
    root = ET.fromstring(svg.read_text())
    assert root.tag.endswith("svg")
```

- [ ] **Step 4: 跑测试**

```bash
cd /home/gakki/workspace
pytest tests/integration -v
```

预期：1 passed。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add tests/integration/ examples/openclaw_reacnet/HMF_Formaldehyde_Path/
git commit -m "test(examples): add HMF example with integration test"
```

---

## Task 7.2: snapshot 测试

**Files:**
- Create: `tests/unit/test_snapshots.py`
- Create: `tests/snapshot/__init__.py`

- [ ] **Step 1: 写测试**

```python
# tests/unit/test_snapshots.py
import re
from pathlib import Path

import pytest

from reaxfig.layout import compute_layout
from reaxfig.painter import render_svg
from reaxfig.spec_loader import load_spec

EXAMPLES = [
    "examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml",
]


@pytest.fixture
def fake_png_b64():
    return "data:image/png;base64,PLACEHOLDER"


@pytest.mark.parametrize("spec_rel", EXAMPLES)
def test_layout_snapshot(repo_root, snapshot, spec_rel):
    spec_path = repo_root / spec_rel
    if not spec_path.exists():
        pytest.skip(f"Example missing: {spec_rel}")
    spec = load_spec(spec_path)
    layout = compute_layout(spec)
    data = {
        "nodes": [
            {"id": n.mol_id, "x": round(n.x, 1), "y": round(n.y, 1),
             "w": round(n.width, 1), "h": round(n.height, 1),
             "role": n.role_in_layout, "ci": n.color_index}
            for n in layout.nodes
        ],
        "edges": [
            {"from": e.from_id, "to": e.to_id, "kind": e.kind, "ci": e.color_index}
            for e in layout.edges
        ],
    }
    assert data == snapshot(spec_path.stem + "_layout.json")


@pytest.mark.parametrize("spec_rel", EXAMPLES)
def test_svg_snapshot(repo_root, snapshot, spec_rel, fake_png_b64):
    spec_path = repo_root / spec_rel
    if not spec_path.exists():
        pytest.skip(f"Example missing: {spec_rel}")
    spec = load_spec(spec_path)
    layout = compute_layout(spec)
    assets = {m: fake_png_b64 for m in spec.molecules}
    svg = render_svg(spec, layout, assets)
    normalized = re.sub(
        r"data:image/png;base64,[A-Za-z0-9+/=]+", "data:PNG_BLOB", svg
    )
    assert normalized == snapshot(spec_path.stem + ".svg")
```

- [ ] **Step 2: 创建 snapshot 目录**

```bash
mkdir -p /home/gakki/workspace/tests/snapshot
touch /home/gakki/workspace/tests/snapshot/__init__.py
```

- [ ] **Step 3: 跑测试（生成首版 snapshot）**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_snapshots.py -v --snapshot-update
```

预期：测试通过，生成 `tests/snapshot/*` 文件。

- [ ] **Step 4: 不带 --snapshot-update 再跑一次**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_snapshots.py -v
```

预期：所有测试 PASS。

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add tests/unit/test_snapshots.py tests/snapshot/
git commit -m "test(snapshot): add layout + svg snapshot tests with syrupy"
```

---

## Task 7.3: smoke 测试

**Files:**
- Create: `tests/smoke/test_pymol_render.py`

- [ ] **Step 1: 写测试**

```python
# tests/smoke/test_pymol_render.py
import shutil
import subprocess
from pathlib import Path

import pytest

from reaxfig.cli import main

pymol_available = shutil.which("pymol") is not None
needs_pymol = pytest.mark.skipif(
    not pymol_available, reason="PyMOL not installed"
)


@needs_pymol
def test_render_real_smiles(tmp_path):
    rc = main(["render", "c1ccccc1", "-o", str(tmp_path)])
    assert rc == 0
    pngs = list(tmp_path.glob("*.png"))
    assert len(pngs) == 1
    assert pngs[0].stat().st_size > 16_000


@needs_pymol
def test_cli_invocation_via_subprocess(tmp_path):
    r = subprocess.run(
        ["reaxfig", "build",
         "examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml",
         "-o", str(tmp_path)],
        capture_output=True, text=True, cwd="/home/gakki/workspace",
    )
    assert r.returncode == 0
    assert (tmp_path / "pathway.svg").exists()
```

- [ ] **Step 2: Commit**

```bash
cd /home/gakki/workspace
git add tests/smoke/
git commit -m "test(smoke): add PyMOL-dependent smoke tests"
```

---

## Task 7.4: 跑全测 + 检查覆盖率

- [ ] **Step 1: 跑全测**

```bash
cd /home/gakki/workspace
pytest tests/unit tests/integration --cov=reaxfig --cov-report=term-missing
```

预期：所有测试 PASS；覆盖率 ≥ 85%。

- [ ] **Step 2: 跑静态检查**

```bash
cd /home/gakki/workspace
ruff check reaxfig/ tests/
ruff format --check reaxfig/ tests/
mypy reaxfig/
```

- [ ] **Step 3: 强制覆盖率门**

```bash
cd /home/gakki/workspace
pytest tests/unit tests/integration --cov=reaxfig --cov-fail-under=85
```

预期：通过（≥ 85%）。

- [ ] **Step 4: Commit（如有格式调整）**

```bash
cd /home/gakki/workspace
ruff format reaxfig/ tests/
git add reaxfig/ tests/
git diff --cached --stat
git commit -m "style: apply ruff formatting" || echo "nothing to format"
```

- [ ] **Step 5: 推送到 GitHub 触发 CI**

```bash
cd /home/gakki/workspace
git push
```

预期：CI unit+integration job 通过。smoke job 仅 main 分支触发，可能尚未跑（正常）。

---

# Phase 7 完成

**验证 Phase 7**：
```bash
cd /home/gakki/workspace
pytest tests/unit tests/integration -v --cov=reaxfig --cov-fail-under=85
```

---

# Phase 8: examples 完整迁移 + docs

> 目标：4 个 example 都迁移 + 真实 PyMOL 渲染 + 各 example README + batch 脚本 + faq + changelog。

## Task 8.1: 迁移 3 个其余 example（结构 + 占位 PNG）

**Files:**
- Create: `examples/openclaw_reacnet/HMF_to_Formaldehyde/spec.yaml` + assets/
- Create: `examples/openclaw_reacnet/Acetone_Pathway/spec.yaml` + assets/
- Create: `examples/openclaw_reacnet/Glycolaldehyde_Pathway/spec.yaml` + assets/

- [ ] **Step 1: 写 HMF_to_Formaldehyde spec**

`examples/openclaw_reacnet/HMF_to_Formaldehyde/spec.yaml`：

```yaml
title: "HMF → Formaldehyde (linear chain)"
molecules:
  - {id: HMF, asset_path: assets/HMF.png, formula: C₆H₆O₃, role: reactant}
  - {id: HMFH, asset_path: assets/HMFH.png, formula: C₆H₇O₃, role: intermediate}
  - {id: C4H4O2, asset_path: assets/C4H4O2.png, formula: C₄H₄O₂, role: intermediate}
  - {id: C3H5O2, asset_path: assets/C3H5O2.png, formula: C₃H₅O₂, role: intermediate}
  - {id: CH2O, asset_path: assets/CH2O.png, formula: CH₂O, role: product}
  - {id: H2, asset_path: assets/H2.png, formula: H₂, role: side}
reactions:
  - {from: [HMF], to: [HMFH], side_products: [H2], label: "+ H₂"}
  - {from: [HMFH], to: [C4H4O2]}
  - {from: [C4H4O2], to: [C3H5O2]}
  - {from: [C3H5O2], to: [CH2O]}
main_chain: [HMF, HMFH, C4H4O2, C3H5O2, CH2O]
layout: linear
```

- [ ] **Step 2: 写 Acetone_Pathway spec**

`examples/openclaw_reacnet/Acetone_Pathway/spec.yaml`：

```yaml
title: "Acetone formation pathway"
molecules:
  - {id: C3H6, asset_path: assets/C3H6.png, formula: C₃H₆, role: reactant}
  - {id: C3H6O, asset_path: assets/C3H6O.png, formula: C₃H₆O, role: intermediate}
  - {id: C3H6O2, asset_path: assets/C3H6O2.png, formula: C₃H₆O₂, role: intermediate}
  - {id: C3H6O3, asset_path: assets/C3H6O3.png, formula: C₃H₆O₃, role: product}
  - {id: O2, asset_path: assets/O2.png, formula: O₂, role: side}
  - {id: H2O, asset_path: assets/H2O.png, formula: H₂O, role: side}
reactions:
  - {from: [C3H6], to: [C3H6O], side_products: [O2], label: "+ ½O₂"}
  - {from: [C3H6O], to: [C3H6O2]}
  - {from: [C3H6O2], to: [C3H6O3], side_products: [H2O], label: "+ H₂O"}
main_chain: [C3H6, C3H6O, C3H6O2, C3H6O3]
layout: linear
```

- [ ] **Step 3: 写 Glycolaldehyde_Pathway spec（用 convergent 测一遍）**

`examples/openclaw_reacnet/Glycolaldehyde_Pathway/spec.yaml`：

```yaml
title: "Glycolaldehyde formation (convergent)"
molecules:
  - {id: CH2O, asset_path: assets/CH2O.png, formula: CH₂O, role: reactant}
  - {id: CH3OH, asset_path: assets/CH3OH.png, formula: CH₃OH, role: reactant}
  - {id: HOCH2CH2OH, asset_path: assets/HOCH2CH2OH.png, formula: C₂H₆O₂, role: side}
  - {id: C2H4O2, asset_path: assets/C2H4O2.png, formula: C₂H₄O₂, role: product}
  - {id: H2O, asset_path: assets/H2O.png, formula: H₂O, role: side}
reactions:
  - {from: [CH2O], to: [HOCH2CH2OH]}
  - {from: [CH3OH], to: [HOCH2CH2OH]}
  - {from: [HOCH2CH2OH], to: [C2H4O2], side_products: [H2O], label: "− H₂O"}
main_chain: [CH2O, HOCH2CH2OH, C2H4O2]
layout: convergent
```

- [ ] **Step 4: 生成所有占位 PNG**

```bash
cd /home/gakki/workspace
python3 <<'PY'
from pathlib import Path
from PIL import Image

molecules = {
    "HMF_to_Formaldehyde": ["HMF", "HMFH", "C4H4O2", "C3H5O2", "CH2O", "H2"],
    "Acetone_Pathway": ["C3H6", "C3H6O", "C3H6O2", "C3H6O3", "O2", "H2O"],
    "Glycolaldehyde_Pathway": ["CH2O", "CH3OH", "HOCH2CH2OH", "C2H4O2", "H2O"],
}
for ex, ids in molecules.items():
    d = Path(f"examples/openclaw_reacnet/{ex}/assets")
    d.mkdir(parents=True, exist_ok=True)
    for i in ids:
        Image.new("RGBA", (200, 200), (255, 255, 255, 255)).save(d / f"{i}.png")
PY
```

- [ ] **Step 5: 把 3 个新 example 加到集成测试**

修改 `tests/integration/test_end_to_end.py`：

```python
EXAMPLES = [
    "examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml",
    "examples/openclaw_reacnet/HMF_to_Formaldehyde/spec.yaml",
    "examples/openclaw_reacnet/Acetone_Pathway/spec.yaml",
    "examples/openclaw_reacnet/Glycolaldehyde_Pathway/spec.yaml",
]
```

- [ ] **Step 6: 跑集成测试**

```bash
cd /home/gakki/workspace
pytest tests/integration -v
```

预期：4 passed。

- [ ] **Step 7: 跑 snapshot**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_snapshots.py -v --snapshot-update
pytest tests/unit/test_snapshots.py -v
```

- [ ] **Step 8: Commit**

```bash
cd /home/gakki/workspace
git add examples/openclaw_reacnet/ tests/integration/ tests/snapshot/ tests/unit/test_snapshots.py
git commit -m "test(examples): migrate 3 more openclaw examples + update snapshots"
```

---

## Task 8.2: 真实 PyMOL 渲染替换占位 PNG

**Files:**
- Modify: `examples/openclaw_reacnet/*/assets/*.png`（重生成）

- [ ] **Step 1: 写批量 PyMOL 渲染脚本**

```bash
cd /home/gakki/workspace
cat > scripts/render_all_examples.py <<'PY'
#!/usr/bin/env python3
"""Re-render all example PNGs using real PyMOL.

Run from repo root:
    python scripts/render_all_examples.py
"""
from pathlib import Path
import sys

from reaxfig.render import render_molecule

EXAMPLES = Path("examples/openclaw_reacnet")
ALL_MOLS = {
    "HMF_Formaldehyde_Path": [
        ("HMF", "OCc1ccc(C=O)o1"),
        ("C3H5O2", "CC(=O)CO"),
        ("CH2O", "C=O"),
        ("C3HO", "C#CC=O"),
        ("C2H3O", "CC=O"),
    ],
    "HMF_to_Formaldehyde": [
        ("HMF", "OCc1ccc(C=O)o1"),
        ("HMFH", "OCc1ccc(CO)o1"),
        ("C4H4O2", "O=Cc1ccoc1"),
        ("C3H5O2", "CC(=O)CO"),
        ("CH2O", "C=O"),
        ("H2", "[H][H]"),
    ],
    "Acetone_Pathway": [
        ("C3H6", "CC=C"),
        ("C3H6O", "CC(=O)C"),
        ("C3H6O2", "CC(=O)CO"),
        ("C3H6O3", "OCC(O)CO"),
        ("O2", "O=O"),
        ("H2O", "O"),
    ],
    "Glycolaldehyde_Pathway": [
        ("CH2O", "C=O"),
        ("CH3OH", "CO"),
        ("HOCH2CH2OH", "OCCO"),
        ("C2H4O2", "OCC=O"),
        ("H2O", "O"),
    ],
}


def main():
    for ex, mols in ALL_MOLS.items():
        d = EXAMPLES / ex / "assets"
        d.mkdir(parents=True, exist_ok=True)
        for mol_id, smi in mols:
            target = d / f"{mol_id}.png"
            print(f"rendering {ex}/{mol_id}...", end=" ", flush=True)
            try:
                render_molecule(smi, target, size=300)
                print("ok")
            except Exception as e:
                print(f"FAIL: {e}")
                sys.exit(1)


if __name__ == "__main__":
    main()
PY
chmod +x scripts/render_all_examples.py
```

- [ ] **Step 2: 跑脚本（需要 PyMOL）**

```bash
cd /home/gakki/workspace
which pymol && python scripts/render_all_examples.py
```

预期：所有 PNG 重生成；产物 ≥ 16KB。

- [ ] **Step 3: 跑集成测试**

```bash
cd /home/gakki/workspace
pytest tests/integration -v
```

- [ ] **Step 4: 跑 snapshot（PyMOL 产出尺寸差异不影响 base64 段，snapshot 应仍稳定）**

```bash
cd /home/gakki/workspace
pytest tests/unit/test_snapshots.py -v
```

- [ ] **Step 5: Commit**

```bash
cd /home/gakki/workspace
git add scripts/render_all_examples.py examples/openclaw_reacnet/*/assets/
git commit -m "chore(examples): replace placeholder PNGs with real PyMOL renders"
```

---

## Task 8.3: example README

**Files:**
- Create: `examples/openclaw_reacnet/HMF_Formaldehyde_Path/README.md`
- Create: `examples/openclaw_reacnet/HMF_to_Formaldehyde/README.md`
- Create: `examples/openclaw_reacnet/Acetone_Pathway/README.md`
- Create: `examples/openclaw_reacnet/Glycolaldehyde_Pathway/README.md`

- [ ] **Step 1: 写 HMF README**

`examples/openclaw_reacnet/HMF_Formaldehyde_Path/README.md`：

````markdown
# HMF → Formaldehyde Pathway

Linear pathway: HMF → C3H5O2 → CH2O, with side products C3HO and C2H3O.

## Build

```bash
reaxfig build spec.yaml -o ../../out/HMF_Formaldehyde_Path
```

## Input

See [spec.yaml](spec.yaml). 5 molecules, 2 main-chain steps.

## Output

- `../../out/HMF_Formaldehyde_Path/pathway.svg` — self-contained SVG with base64-embedded PNG
- `../../out/HMF_Formaldehyde_Path/manifest.json` — metadata
````

- [ ] **Step 2: 其他 3 个 example 写类似 README（变化 title + 简介）**

`HMF_to_Formaldehyde/README.md` 主题"4-step linear chain with H2 side product"。  
`Acetone_Pathway/README.md` 主题"3-step oxidation with O2 and H2O side products"。  
`Glycolaldehyde_Pathway/README.md` 主题"2-branch convergent into glycolaldehyde"。

- [ ] **Step 3: 写总 examples README**

`examples/openclaw_reacnet/README.md`：

````markdown
# OpenClaw Reaction Network Examples

Four example pathways demonstrating `reaxfig` features.

| Example | Layout | Steps | Features |
|---------|--------|-------|----------|
| HMF_Formaldehyde_Path | linear | 2 | side_products |
| HMF_to_Formaldehyde | linear | 4 | long chain, H₂ side |
| Acetone_Pathway | linear | 3 | oxidation chain, O₂ + H₂O side |
| Glycolaldehyde_Pathway | convergent | 1 | single merge, 2 branches |

## Re-render all

```bash
python scripts/render_all_examples.py
```

## Build all

```bash
reaxfig build HMF_Formaldehyde_Path/spec.yaml -o /tmp/out/hmf
reaxfig build HMF_to_Formaldehyde/spec.yaml -o /tmp/out/hmf_chain
reaxfig build Acetone_Pathway/spec.yaml -o /tmp/out/acetone
reaxfig build Glycolaldehyde_Pathway/spec.yaml -o /tmp/out/glycol
```
````

- [ ] **Step 4: Commit**

```bash
cd /home/gakki/workspace
git add examples/openclaw_reacnet/
git commit -m "docs(examples): add per-example README and overview"
```

---

## Task 8.4: docs/spec-format.md

**Files:**
- Create: `docs/spec-format.md`

- [ ] **Step 1: 写 spec-format.md**

````markdown
# Pathway Spec Format

A `reaxfig` spec is a YAML or JSON file describing molecules + reactions for one pathway figure.

## Minimal example

```yaml
title: "A → B reaction"
molecules:
  - id: A
    smiles: C
  - id: B
    smiles: CC
reactions:
  - from: [A]
    to: [B]
main_chain: [A, B]
```

Run:

```bash
reaxfig build spec.yaml -o ./out
```

## Field reference

### Top-level

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `title` | string | yes | Shown at top of figure |
| `molecules` | list | yes | All molecules in the pathway |
| `reactions` | list | no | Explicit reactions (skip if using `equation`) |
| `equation` | string | no | Auto-infer reactions |
| `main_chain` | list | no | Ordered IDs of the main chain |
| `layout` | `linear` \| `convergent` | no | Default: auto-detect |
| `canvas` | object | no | Width/height/background/title |
| `theme` | object | no | Visual theme |
| `note` | string | no | Free-form, ignored |

### Molecule

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `id` | string | yes | Must match `^[A-Za-z][A-Za-z0-9_]*$` |
| `smiles` | string | one of | Rendered via RDKit+PyMOL |
| `asset_path` | string | one of | Pre-rendered PNG |
| `label` | string | no | Defaults to `id` |
| `formula` | string | no | Shown as pill |
| `role` | enum | no | Visual hint only |

### Reaction

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `from` | list[string] | yes | Source id(s); len≥2 → convergent |
| `to` | list[string] | yes | Target id(s) |
| `side_products` | list[string] | no | Side cards |
| `label` | string | no | On the arrow |
| `conditions` | string | no | Below arrow |
| `kind` | `main` \| `branch` | no | Default `main` |

### Canvas

```yaml
canvas:
  width: 1456
  height: 1024
  background: "#fbfbf9"
  show_title: true
```

### Theme

```yaml
theme:
  name: card
  molecule_width: 190
  molecule_height: 145
  palette: ["#087b78", "#6652a1", "#9b6616", "#c4554a", "#4d8f8a", "#7a678f"]
```

## Equation

If `reactions` is omitted and `equation` is given, reaxfig infers reactions:

```yaml
equation: "A -> B + C"
# = {from: [A], to: [B], side_products: [C]}
```

```yaml
equation: "A + B -> C"
# = {from: [A, B], to: [C]}  # convergent
```

## Validation

`reaxfig validate spec.yaml` runs `PathwaySpec.validate()`.

Common errors:
- `id 不合法` — use `[A-Za-z][A-Za-z0-9_]+`
- `smiles 或 asset_path` — every molecule needs one
- `引用了未定义` — reaction refs must be in molecules
- `未参与任何反应` — orphan molecule
- `theme.name` — only `card` registered in v0.1
````

- [ ] **Step 2: Commit**

```bash
cd /home/gakki/workspace
git add docs/spec-format.md
git commit -m "docs(spec): add spec-format guide"
```

---

## Task 8.5: docs/architecture.md

**Files:**
- Create: `docs/architecture.md`

- [ ] **Step 1: 写 architecture.md**

````markdown
# Architecture

`reaxfig` is built in 5 loosely-coupled layers.

```
spec.yaml → spec_loader → PathwaySpec → render → {mol_id: PNG}
                                    ↘
                                     layout → LayoutResult → painter → SVG
```

## Layers

| Layer | Module | Input | Output |
|-------|--------|-------|--------|
| spec_loader | `reaxfig/spec_loader.py` | YAML/JSON path | `PathwaySpec` |
| render | `reaxfig/render.py` | `PathwaySpec` | `{mol_id: PNG path}` |
| layout | `reaxfig/layout/` | `PathwaySpec` | `LayoutResult` (pure data) |
| painter | `reaxfig/painter/` | `PathwaySpec` + `LayoutResult` + assets | SVG string |
| pipeline | `reaxfig/pipeline.py` | spec path + output dir | SVG path |
| cli | `reaxfig/cli.py` | argv | exit code |

## Contracts

- **spec_loader** does NOT call RDKit or PyMOL, and does NOT write SVG.
- **render** does NOT compute coordinates, and does NOT write SVG.
- **layout** does NOT touch SVG strings, PNG bytes, or files. Output is pure data.
- **painter** does NOT compute positions, and does NOT parse spec.
- **cli** is thin: argparse + dispatch to `pipeline.build_pathway` or render helpers.

## Public API

```python
from reaxfig import (
    PathwaySpec, Molecule, ReactionEdge, Canvas, Theme,
    build_pathway, load_spec, validate_spec,
    render_molecule, batch_render, cached_or_render,
    compute_layout, render_svg,
    ReaxfigError, SpecError, RenderError, LayoutError, PaintError, IOIssue,
)
```

## Theme extension

```python
from reaxfig.painter import register_theme
from reaxfig.painter.registry import Theme

class MyTheme:
    name = "my"
    def render(self, spec, layout, assets): ...
    # see Theme protocol

register_theme("my", MyTheme)
```

## Error model

```python
from reaxfig.errors import ReaxfigError
class ReaxfigError(Exception):
    stage: str       # "spec" | "render" | "layout" | "paint" | "io" | "general"
    exit_code: int
    message: str
    hint: str | None
```

CLI prints `format()` to stderr and returns `exit_code`. Unknown exceptions → exit 99.
````

- [ ] **Step 2: Commit**

```bash
cd /home/gakki/workspace
git add docs/architecture.md
git commit -m "docs(arch): add architecture overview"
```

---

## Task 8.6: docs/faq.md + docs/CHANGELOG.md

**Files:**
- Create: `docs/faq.md`
- Create: `docs/CHANGELOG.md`

- [ ] **Step 1: 写 faq.md**

````markdown
# FAQ

## Q: PyMOL is required?

Only if you want to render new molecules. For pre-rendered PNGs (via `asset_path` in spec), PyMOL is not needed.

```bash
conda install -c conda-forge pymol-open-source
```

## Q: How do I use a custom color palette?

```yaml
theme:
  palette: ["#ff0000", "#00ff00", "#0000ff"]
```

Colors cycle: card 1 uses palette[0], card 2 uses palette[1], etc.

## Q: How do I do multi-convergent pathways?

Not supported in v0.1. Split your spec into multiple `reaxfig build` runs and stitch the SVGs externally (e.g. with Inkscape or `svgcombine`).

## Q: Can I get JSON instead of YAML?

Yes. Use `.json` extension:

```json
{
  "title": "t",
  "molecules": [{"id": "A", "smiles": "C"}],
  "reactions": [{"from": ["A"], "to": ["A"]}]
}
```

## Q: The output SVG doesn't show in my browser — why?

The SVG is self-contained. Open it directly in any browser (drag-and-drop). If it shows as text, your browser is missing SVG support (rare).

## Q: How do I cite reaxfig in a paper?

See [CITATION.cff](../CITATION.cff) (to be added in v0.2).
````

- [ ] **Step 2: 写 CHANGELOG.md**

````markdown
# Changelog

## 0.1.0-merge (2026-06)

Initial merge of `mako-star/smiles-to-3d` and `mako-star/reaction-pathway-svg-workflow` into single product `reaxfig`.

**Breaking changes from previous repos:**

- `pip install smiles-to-3d` → `pip install reaxfig`
- `from smiles_to_3d import smiles_to_png` → `from reaxfig import render_molecule`
- `smiles-render render <smiles>` → `reaxfig render <smiles>`
- `smiles-render pathway spec.yaml` → `reaxfig build spec.yaml`
- `python -m reaction_pathway` → `reaxfig build spec.yaml` (no more 3 entry points)

**New:**

- Layered architecture: `spec_loader` / `render` / `layout` / `painter`
- `layout` algorithm: `linear` (default) and `convergent` (auto-detected)
- Single CLI: `build` / `render` / `validate` / `info`
- Theme registry: only `card` in v0.1, but extensible
- `equation` field in spec: auto-infer reactions
- Snapshot tests for layout and SVG
- PyMOL 16KB silent-failure detection
- Error model: stage-specific exception classes with hint messages

**Removed (from previous repos):**

- `pathway_mpl.py` (matplotlib output)
- `pathway_pptx.py` (PowerPoint output)
- `unified_card_template.py` / `vertical_template.py` / `styled_template.py` (4 hard-coded templates)
- `hydroxyacetone_convergent.py` (replaced by general `convergent` algorithm)
- `sam_roboflow.py` (output `boxlib_roboflow.json` had no consumer)
- 3 thin wrapper scripts (`stitch_*.py`, `generate_reaction_pathway.py`)
- `validate_unified_svgs.py` (merged into CLI)
- README's "三件套核心规则" (the "three-piece" claim was a fiction — no consumer for the template image input)
- `examples/reaction_pathway_equation_only.json` (contradicting spec that README itself warned about)
````

- [ ] **Step 3: Commit**

```bash
cd /home/gakki/workspace
git add docs/faq.md docs/CHANGELOG.md
git commit -m "docs: add FAQ and initial CHANGELOG"
```

---

# Phase 8 完成

**验证 Phase 8**：
```bash
cd /home/gakki/workspace
pytest tests/integration -v
pytest tests/unit/test_snapshots.py -v
```

---

# Phase 9: 旧仓库归档 + 弃用公告

> 目标：旧仓库加 README 顶部弃用公告，PyPI 占位（不实际发布），archive 通知。

## Task 9.1: 旧 smiles-to-3d README 顶部加弃用公告

**Files:**
- Modify: `/tmp/opencode/smiles-to-3d/README.md`

- [ ] **Step 1: 注入弃用块**

在 README 顶部（第 1 行 `# smiles-to-3d` 之后）插入：

```markdown

> **⚠️ This repository is archived as of 2026-06-02.**
>
> The active project is now [`mako-star/reaxfig`](https://github.com/mako-star/reaxfig).
> `pip install reaxfig` replaces `pip install smiles-to-3d`. See
> [migration guide](https://github.com/mako-star/reaxfig/blob/main/docs/CHANGELOG.md#breaking-changes-from-previous-repos)
> for the full API map.
>
> The old `smiles-render` CLI is replaced by `reaxfig` (same: `render` / `build` / `validate` / `info`).
> No `smiles-to-3d` package will be released; the PyPI name will be reserved for a deprecation stub.

```

- [ ] **Step 2: Commit 到原仓库（手动）**

```bash
cd /tmp/opencode/smiles-to-3d
git add README.md
git commit -m "docs: add deprecation notice pointing to reaxfig"
git push origin main
```

- [ ] **Step 3: 在 GitHub 上 archive（手动）**

Settings → General → Danger Zone → Archive this repository.

---

## Task 9.2: 旧 reaction-pathway-svg-workflow README 顶部加弃用公告

**Files:**
- Modify: `/tmp/opencode/reaction-pathway-svg-workflow/README.md`

- [ ] **Step 1: 注入弃用块**

README 顶部插入：

```markdown

> **⚠️ This repository is archived as of 2026-06-02.**
>
> The active project is now [`mako-star/reaxfig`](https://github.com/mako-star/reaxfig).
> All functionality is in `reaxfig build spec.yaml`. The old `reaction_pathway.cli` is gone.
> See [migration guide](https://github.com/mako-star/reaxfig/blob/main/docs/CHANGELOG.md).

```

- [ ] **Step 2: Commit + archive（同 9.1 Step 2-3）**

```bash
cd /tmp/opencode/reaction-pathway-svg-workflow
git add README.md
git commit -m "docs: add deprecation notice pointing to reaxfig"
git push origin main
```

GitHub Settings → Archive.

---

## Task 9.3: reaxfig 主仓库 0.1.0-merge tag

**Files:**
- Create: `docs/superpowers/specs/`（已经存在）
- Modify: `reaxfig/pyproject.toml`（把版本号从 dev0 升到 0.1.0）

- [ ] **Step 1: 改版本**

`pyproject.toml`：

```toml
version = "0.1.0"
```

- [ ] **Step 2: 跑全测**

```bash
cd /home/gakki/workspace
pytest tests/unit tests/integration --cov=reaxfig --cov-fail-under=85
```

- [ ] **Step 3: Commit + tag**

```bash
cd /home/gakki/workspace
git add pyproject.toml
git commit -m "chore(release): bump to 0.1.0-merge"
git tag -a v0.1.0-merge -m "Initial merge release"
git push origin main --tags
```

预期：GitHub 上看到 v0.1.0-merge tag。

---

## Task 9.4: 写设计 spec 链接 + Issue 模板

**Files:**
- Create: `.github/ISSUE_TEMPLATE/bug_report.md`
- Create: `.github/ISSUE_TEMPLATE/feature_request.md`

- [ ] **Step 1: bug 模板**

```markdown
---
name: Bug report
about: Something doesn't work
title: "[bug] "
labels: bug
---

## reaxfig version

`reaxfig --version` output:

## Environment

- OS:
- Python:
- PyMOL version (if relevant):

## Spec (or minimal repro)

```yaml
# your spec here
```

## Command

```bash
reaxfig build ... --log-level=debug
```

## Expected

## Actual

## Stack trace (if any)
```

- [ ] **Step 2: feature 模板**

```markdown
---
name: Feature request
about: Suggest a new feature
title: "[feature] "
labels: enhancement
---

## Problem

What pain point does this solve?

## Proposal

How should it work?

## Alternatives considered

What else did you think about?

## Additional context

Links, screenshots, related issues.
```

- [ ] **Step 3: Commit**

```bash
cd /home/gakki/workspace
git add .github/ISSUE_TEMPLATE/
git commit -m "ci(repo): add GitHub issue templates"
git push
```

---

# Phase 9 完成

---

# 计划完成

10 phases × 8-9 tasks/phase ≈ 70 tasks. 全部按 TDD 顺序排好；每个 task 自带 Files / Steps / Commit。

## 执行前的最后检查

```bash
cd /home/gakki/workspace
ls -la                    # 应有 pyproject.toml / LICENSE / README.md / reaxfig/ / tests/ / docs/
git status                # 工作树应干净
git log --oneline | head  # 看到 phase 0 提交
```

## 接下来

1. **选执行方式**（subagent-driven 推荐）
2. 从 Task 0.1 开始
3. 每个 Task 跑完 `pytest` 确认绿才 commit
4. 卡住时回查 spec `docs/superpowers/specs/2026-06-02-reaxfig-merge-design.md`
