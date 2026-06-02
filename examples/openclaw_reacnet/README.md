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

(Requires PyMOL on PATH; replaces placeholder PNGs with real molecular renders.)

## Build all

```bash
reaxfig build HMF_Formaldehyde_Path/spec.yaml -o /tmp/out/hmf
reaxfig build HMF_to_Formaldehyde/spec.yaml -o /tmp/out/hmf_chain
reaxfig build Acetone_Pathway/spec.yaml -o /tmp/out/acetone
reaxfig build Glycolaldehyde_Pathway/spec.yaml -o /tmp/out/glycol
```
