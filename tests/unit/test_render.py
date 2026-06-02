import shutil
from pathlib import Path

import pytest
from PIL import Image

from reaxfig.errors import RenderError
from reaxfig.render import render_molecule

pymol_available = shutil.which("pymol") is not None
skip_no_pymol = pytest.mark.skipif(
    not pymol_available, reason="PyMOL not installed (skip in unit test env)"
)


def test_render_molecule_invalid_smiles(tmp_path: Path):
    out = tmp_path / "x.png"
    with pytest.raises(RenderError, match="无法解析 SMILES"):
        render_molecule("not_a_smiles_xyz", out)


@skip_no_pymol
def test_render_molecule_writes_png(tmp_path: Path):
    out = tmp_path / "benzene.png"
    render_molecule("c1ccccc1", out, size=200)
    assert out.exists()
    img = Image.open(out)
    assert img.size[0] == 200 or img.size[1] == 200


@skip_no_pymol
def test_render_molecule_creates_parent_dir(tmp_path: Path):
    out = tmp_path / "sub" / "benzene.png"
    render_molecule("C", out, size=100)
    assert out.exists()


def test_cached_or_render_uses_asset_path(tmp_path: Path):
    from reaxfig.render import cached_or_render
    from reaxfig.schema import Molecule
    pre = tmp_path / "pre.png"
    Image.new("RGBA", (1, 1), (0, 0, 0, 255)).save(pre)
    mol = Molecule(id="X", smiles="C", asset_path=str(pre))
    out = cached_or_render(mol, tmp_path / "cache", do_render=False)
    assert out == pre


def test_cached_or_render_no_render_missing_asset_raises(tmp_path: Path):
    from reaxfig.render import cached_or_render
    from reaxfig.schema import Molecule
    mol = Molecule(id="X", smiles="C")
    with pytest.raises(RenderError, match="无可用缓存或 asset_path"):
        cached_or_render(mol, tmp_path / "cache", do_render=False)
