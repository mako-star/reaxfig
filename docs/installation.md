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
