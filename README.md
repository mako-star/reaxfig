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
