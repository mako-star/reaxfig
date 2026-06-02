import shutil  # noqa: F401
from pathlib import Path  # noqa: F401

import pytest  # noqa: F401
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
