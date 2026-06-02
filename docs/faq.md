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
