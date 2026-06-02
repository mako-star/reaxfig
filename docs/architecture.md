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
