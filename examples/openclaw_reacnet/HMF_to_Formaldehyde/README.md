# HMF → Formaldehyde (4-step linear chain with H2 side product)

Longer linear pathway: HMF → HMFH → C4H4O2 → C3H5O2 → CH2O, with H₂ as a side product of the first reduction step.

## Build

```bash
reaxfig build spec.yaml -o ../../out/HMF_to_Formaldehyde
```

## Input

See [spec.yaml](spec.yaml). 6 molecules, 4 main-chain steps.

## Output

- `../../out/HMF_to_Formaldehyde/pathway.svg`
- `../../out/HMF_to_Formaldehyde/manifest.json`
