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
