import shutil  # noqa: F401
from pathlib import Path  # noqa: F401

import pytest
import yaml

from reaxfig.cli import main


def test_cli_build_no_render(tmp_path, tmp_png):
    from PIL import Image

    Image.new("RGBA", (1, 1)).save(tmp_path / "A.png")
    Image.new("RGBA", (1, 1)).save(tmp_path / "B.png")
    spec = {
        "title": "t",
        "molecules": [
            {"id": "A", "asset_path": str(tmp_path / "A.png")},
            {"id": "B", "asset_path": str(tmp_path / "B.png")},
        ],
        "reactions": [{"from": ["A"], "to": ["B"]}],
        "main_chain": ["A", "B"],
    }
    sp = tmp_path / "s.yaml"
    sp.write_text(yaml.safe_dump(spec), encoding="utf-8")
    rc = main(["build", str(sp), "-o", str(tmp_path / "out"), "--no-render"])
    assert rc == 0
    assert (tmp_path / "out" / "pathway.svg").exists()


def test_cli_validate_ok(tmp_path, capsys):
    spec = {
        "title": "t",
        "molecules": [{"id": "A", "smiles": "C"}],
        "reactions": [{"from": ["A"], "to": ["A"]}],
        "main_chain": ["A"],
    }
    sp = tmp_path / "s.yaml"
    sp.write_text(yaml.safe_dump(spec), encoding="utf-8")
    rc = main(["validate", str(sp)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "OK" in out


def test_cli_validate_failure_returns_1(tmp_path, capsys):
    spec = {
        "title": "t",
        "molecules": [{"id": "BAD ID", "smiles": "C"}],
        "reactions": [{"from": ["BAD ID"], "to": ["BAD ID"]}],
        "main_chain": ["BAD ID"],
    }
    sp = tmp_path / "s.yaml"
    sp.write_text(yaml.safe_dump(spec), encoding="utf-8")
    rc = main(["validate", str(sp)])
    assert rc == 1
    err = capsys.readouterr().err
    assert "ERROR [spec]" in err
    assert "id 不合法" in err


def test_cli_info_prints_summary(tmp_path, capsys):
    spec = {
        "title": "MyPath",
        "molecules": [{"id": "A", "smiles": "C"}, {"id": "B", "smiles": "CC"}],
        "reactions": [{"from": ["A"], "to": ["B"]}],
    }
    sp = tmp_path / "s.yaml"
    sp.write_text(yaml.safe_dump(spec), encoding="utf-8")
    rc = main(["info", str(sp)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MyPath" in out
    assert "molecules: 2" in out
    assert "reactions: 1" in out


def test_cli_missing_spec_returns_1(tmp_path, capsys):
    rc = main(["build", str(tmp_path / "missing.yaml")])
    assert rc == 1
    err = capsys.readouterr().err
    assert "ERROR [spec]" in err


def test_cli_render_writes_files(tmp_path, monkeypatch, capsys):
    from PIL import Image

    def fake_render(smiles, output, **_):
        Image.new("RGB", (10, 10), (0, 0, 0)).save(str(output))
        return output

    monkeypatch.setattr("reaxfig.cli.render_molecule", fake_render)
    rc = main(["render", "C", "CC", "-o", str(tmp_path / "out")])
    assert rc == 0
    out = capsys.readouterr().out
    assert "wrote" in out
    assert (tmp_path / "out" / "mol_0000.png").exists()
    assert (tmp_path / "out" / "mol_0001.png").exists()


def test_cli_keyboard_interrupt_returns_130(tmp_path, capsys, monkeypatch):
    def boom(args):
        raise KeyboardInterrupt

    monkeypatch.setattr("reaxfig.cli._cmd_validate", boom)
    sp = tmp_path / "s.yaml"
    sp.write_text("title: t\nmolecules: []\nreactions: []\n", encoding="utf-8")
    rc = main(["validate", str(sp)])
    assert rc == 130
    err = capsys.readouterr().err
    assert "interrupted" in err


def test_cli_generic_exception_returns_99(tmp_path, capsys, monkeypatch):
    def boom(args):
        raise RuntimeError("boom")

    monkeypatch.setattr("reaxfig.cli._cmd_validate", boom)
    sp = tmp_path / "s.yaml"
    sp.write_text("title: t\nmolecules: []\nreactions: []\n", encoding="utf-8")
    rc = main(["validate", str(sp)])
    assert rc == 99
    err = capsys.readouterr().err
    assert "INTERNAL ERROR" in err
    assert "RuntimeError" in err


def test_cli_debug_re_raises_exception(tmp_path, monkeypatch):
    def boom(args):
        raise RuntimeError("boom")

    monkeypatch.setattr("reaxfig.cli._cmd_validate", boom)
    sp = tmp_path / "s.yaml"
    sp.write_text("title: t\nmolecules: []\nreactions: []\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="boom"):
        main(["--log-level", "debug", "validate", str(sp)])
