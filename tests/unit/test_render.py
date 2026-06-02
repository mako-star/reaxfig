import shutil
from pathlib import Path

import pytest
from PIL import Image

from reaxfig.errors import RenderError
from reaxfig.render import _build_pml, render_molecule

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


def test_cached_or_render_no_smiles_no_asset_raises(tmp_path: Path):
    from reaxfig.render import cached_or_render
    from reaxfig.schema import Molecule

    mol = Molecule(id="X", smiles=None, asset_path=None)
    with pytest.raises(RenderError, match="无 asset_path 也无 smiles"):
        cached_or_render(mol, tmp_path / "cache", do_render=False)


def test_cached_or_render_uses_existing_cache(tmp_path: Path, monkeypatch):
    import hashlib

    from reaxfig.render import cached_or_render
    from reaxfig.schema import Molecule

    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    smiles = "C"
    cache_key = hashlib.sha1(smiles.encode("utf-8")).hexdigest()[:12]
    cache_key_path = cache_dir / f"{cache_key}.png"
    cache_key_path.write_bytes(b"\x89PNG" + b"x" * 20_000)
    assert cache_key_path.stat().st_size >= 16_000

    calls = []

    def fake_render(smiles, output, **_):
        calls.append(smiles)
        return output

    monkeypatch.setattr("reaxfig.render.render_molecule", fake_render)
    mol = Molecule(id="X", smiles=smiles)
    out = cached_or_render(mol, cache_dir, do_render=True)
    assert out == cache_key_path
    assert calls == []


def test_build_pml_label_false_omits_label_block(tmp_path: Path):
    pml = _build_pml(tmp_path / "x.png", tmp_path / "x.sdf", size=100, label=False)
    assert "set label_size" not in pml
    assert "util.cbaw" in pml
    assert "load " in pml
    assert "quit" in pml


def test_build_pml_label_true_includes_label_block(tmp_path: Path):
    pml = _build_pml(tmp_path / "x.png", tmp_path / "x.sdf", size=200, label=True)
    assert "set label_size, -0.6" in pml
    assert "ray 200, 200" in pml


def test_batch_render_mixed_success_and_failure(tmp_path: Path, monkeypatch):
    from reaxfig.errors import RenderError
    from reaxfig.render import batch_render

    def fake_render(smiles, output, **_):
        if smiles == "bad":
            raise RenderError("bad smiles", hint="x")
        Image.new("RGB", (10, 10), (0, 0, 0)).save(str(output))
        return output

    monkeypatch.setattr("reaxfig.render.render_molecule", fake_render)
    result = batch_render(["C", "bad", "CC"], tmp_path / "out")
    assert set(result.keys()) == {"0", "1", "2"}
    assert isinstance(result["0"], Path)
    assert isinstance(result["1"], RenderError)
    assert isinstance(result["2"], Path)


def test_batch_render_skip_existing(tmp_path: Path):
    from reaxfig.render import batch_render

    existing = tmp_path / "mol_0000.png"
    existing.write_bytes(b"\x89PNG" + b"x" * 20_000)
    result = batch_render(["C"], tmp_path)
    assert result["0"] == existing
