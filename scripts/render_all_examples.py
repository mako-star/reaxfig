#!/usr/bin/env python3
"""Re-render all example PNGs using real PyMOL.

Run from repo root:
    python scripts/render_all_examples.py

Requires PyMOL on PATH (e.g. `conda install -c conda-forge pymol-open-source`).
"""
import shutil
import sys
from pathlib import Path

from reaxfig.render import render_molecule

EXAMPLES = Path("examples/openclaw_reacnet")
ALL_MOLS = {
    "HMF_Formaldehyde_Path": [
        ("HMF", "OCc1ccc(C=O)o1"),
        ("C3H5O2", "CC(=O)CO"),
        ("CH2O", "C=O"),
        ("C3HO", "C#CC=O"),
        ("C2H3O", "CC=O"),
    ],
    "HMF_to_Formaldehyde": [
        ("HMF", "OCc1ccc(C=O)o1"),
        ("HMFH", "OCc1ccc(CO)o1"),
        ("C4H4O2", "O=Cc1ccoc1"),
        ("C3H5O2", "CC(=O)CO"),
        ("CH2O", "C=O"),
        ("H2", "[H][H]"),
    ],
    "Acetone_Pathway": [
        ("C3H6", "CC=C"),
        ("C3H6O", "CC(=O)C"),
        ("C3H6O2", "CC(=O)CO"),
        ("C3H6O3", "OCC(O)CO"),
        ("O2", "O=O"),
        ("H2O", "O"),
    ],
    "Glycolaldehyde_Pathway": [
        ("CH2O", "C=O"),
        ("CH3OH", "CO"),
        ("HOCH2CH2OH", "OCCO"),
        ("C2H4O2", "OCC=O"),
        ("H2O", "O"),
    ],
}


def main() -> int:
    if shutil.which("pymol") is None:
        print("ERROR: pymol not found on PATH.", file=sys.stderr)
        print("  Install via: conda install -c conda-forge pymol-open-source", file=sys.stderr)
        return 1

    failures: list[str] = []
    for ex, mols in ALL_MOLS.items():
        d = EXAMPLES / ex / "assets"
        d.mkdir(parents=True, exist_ok=True)
        for mol_id, smi in mols:
            target = d / f"{mol_id}.png"
            print(f"rendering {ex}/{mol_id}...", end=" ", flush=True)
            try:
                render_molecule(smi, target, size=300)
            except Exception as e:
                print(f"FAIL: {e}")
                failures.append(f"{ex}/{mol_id}: {e}")
                continue
            print("ok")

    if failures:
        print(f"\n{len(failures)} failure(s):", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    print(f"\nRendered {sum(len(m) for m in ALL_MOLS.values())} PNGs successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
