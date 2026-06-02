from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem

from reaxfig.errors import RenderError
from reaxfig.schema import Molecule

RDLogger.DisableLog("rdApp.*")  # type: ignore[attr-defined]

_PYMOL_BIN = "pymol"


def _pymol_binary() -> str:
    bin_ = shutil.which(_PYMOL_BIN)
    if bin_ is None:
        raise RenderError(
            f"PyMOL 二进制 '{_PYMOL_BIN}' 不在 PATH",
            hint=(
                "conda install -c conda-forge pymol-open-source"
                "  或在 spec.molecules.*.asset_path 提供预渲染 PNG"
            ),
        )
    return bin_


def _build_pml(png_path: Path, sdf_path: Path, *, size: int, label: bool) -> str:
    if label:
        label_block = (
            "set label_font_id, 5\n"
            "set label_size, -0.6\n"
            "util.cbaw\n"
            "bg_color white\n"
            "set ray_opaque_background, off\n"
        )
    else:
        label_block = "util.cbaw\nbg_color white\n"
    return (
        f"{label_block}"
        f"load {sdf_path}\n"
        f"hide everything\n"
        f"show sticks\n"
        f"show spheres\n"
        f"set stick_radius, 0.15\n"
        f"set sphere_scale, 0.22\n"
        f"zoom\n"
        f"ray {size}, {size}\n"
        f"png {png_path}, dpi=150\n"
        f"quit\n"
    )


def render_molecule(
    smiles: str,
    output: str | Path,
    size: int = 480,
    label: bool = True,
) -> Path:
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise RenderError(
            f"无法解析 SMILES '{smiles}'",
            hint="检查字符串是否含非 SMILES 字符（空格、中文标点、错位括号等）",  # noqa: RUF001
        )
    pml_path = out.with_suffix(".pml")
    sdf_path = out.with_suffix(".sdf")
    m3d = Chem.AddHs(mol)
    AllChem.EmbedMolecule(m3d, randomSeed=42)  # type: ignore[attr-defined]
    AllChem.MMFFOptimizeMolecule(m3d)  # type: ignore[attr-defined]
    sdf_path.write_text(Chem.MolToMolBlock(m3d), encoding="utf-8")
    pml_path.write_text(_build_pml(out, sdf_path, size=size, label=label), encoding="utf-8")
    bin_ = _pymol_binary()
    r = subprocess.run(
        [bin_, "-c", "-q", str(pml_path)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if r.returncode != 0:
        raise RenderError(
            f"PyMOL 退出码 {r.returncode}",
            hint="用 --log-level=debug 看 PyMOL 完整输出",
        )
    if not out.exists() or out.stat().st_size < 16_000:
        size_bytes = out.stat().st_size if out.exists() else 0
        raise RenderError(
            f"PyMOL 产出过小 ({size_bytes} bytes)，可能静默失败",  # noqa: RUF001
            hint="手动运行 pymol -c -q <pml> 排查；或换 asset_path 提供预渲染 PNG",  # noqa: RUF001
        )
    pml_path.unlink(missing_ok=True)
    sdf_path.unlink(missing_ok=True)
    return out


def cached_or_render(
    mol: Molecule,
    cache_dir: str | Path,
    *,
    do_render: bool = True,
) -> Path:
    if mol.asset_path:
        return Path(mol.asset_path)
    if not mol.smiles:
        raise RenderError(
            f"molecule '{mol.id}' 无 asset_path 也无 smiles",
            hint="二选一：填 smiles + 装 PyMOL，或填 asset_path 指向预渲染 PNG",  # noqa: RUF001
        )
    cache_dir_path = Path(cache_dir)
    cache_dir_path.mkdir(parents=True, exist_ok=True)
    cache_key = hashlib.sha1(mol.smiles.encode("utf-8")).hexdigest()[:12]
    cached = cache_dir_path / f"{cache_key}.png"
    if cached.exists() and cached.stat().st_size >= 16_000:
        return cached
    if not do_render:
        raise RenderError(
            f"--no-render 模式下 molecule '{mol.id}' 无可用缓存或 asset_path",
            hint="去掉 --no-render，或先在外部用 reaxfig render 跑一次预热缓存",  # noqa: RUF001
        )
    render_molecule(mol.smiles, cached)
    return cached


def batch_render(
    smiles_list: list[str],
    output_dir: str | Path,
    *,
    size: int = 480,
    skip_existing: bool = True,
) -> dict[str, Path | RenderError]:
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    result: dict[str, Path | RenderError] = {}
    for i, smi in enumerate(smiles_list):
        key = str(i)
        target = out_dir / f"mol_{i:04d}.png"
        if skip_existing and target.exists() and target.stat().st_size >= 16_000:
            result[key] = target
            continue
        try:
            render_molecule(smi, target, size=size)
            result[key] = target
        except RenderError as e:
            result[key] = e
    return result
