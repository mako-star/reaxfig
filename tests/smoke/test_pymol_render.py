import shutil
import subprocess

import pytest

from reaxfig.cli import main

pymol_available = shutil.which("pymol") is not None
needs_pymol = pytest.mark.skipif(not pymol_available, reason="PyMOL not installed")


@needs_pymol
def test_render_real_smiles(tmp_path):
    rc = main(["render", "c1ccccc1", "-o", str(tmp_path)])
    assert rc == 0
    pngs = list(tmp_path.glob("*.png"))
    assert len(pngs) == 1
    assert pngs[0].stat().st_size > 16_000


@needs_pymol
def test_cli_invocation_via_subprocess(tmp_path):
    r = subprocess.run(
        [
            "reaxfig",
            "build",
            "examples/openclaw_reacnet/HMF_Formaldehyde_Path/spec.yaml",
            "-o",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        cwd="/home/gakki/workspace",
    )
    assert r.returncode == 0
    assert (tmp_path / "pathway.svg").exists()
