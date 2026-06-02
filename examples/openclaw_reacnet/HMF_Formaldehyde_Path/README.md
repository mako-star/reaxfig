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
