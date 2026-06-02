# Glycolaldehyde formation (convergent)

2-branch convergent merge into glycolaldehyde: CH2O + CH3OH → HOCH2CH2OH → C2H4O2 (with H₂O side).

## Build

```bash
reaxfig build spec.yaml -o ../../out/Glycolaldehyde_Pathway
```

## Input

See [spec.yaml](spec.yaml). 5 molecules, 1 convergent merge + 1 linear step.

## Output

- `../../out/Glycolaldehyde_Pathway/pathway.svg`
- `../../out/Glycolaldehyde_Pathway/manifest.json`
