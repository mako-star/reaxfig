# Acetone formation pathway

3-step oxidation chain: C3H6 → C3H6O → C3H6O2 → C3H6O3, with O₂ and H₂O as side products.

## Build

```bash
reaxfig build spec.yaml -o ../../out/Acetone_Pathway
```

## Input

See [spec.yaml](spec.yaml). 6 molecules, 3 main-chain steps.

## Output

- `../../out/Acetone_Pathway/pathway.svg`
- `../../out/Acetone_Pathway/manifest.json`
