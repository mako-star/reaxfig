from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from reaxfig.errors import ReaxfigError
from reaxfig.layout import compute_layout
from reaxfig.pipeline import build_pathway
from reaxfig.render import render_molecule
from reaxfig.spec_loader import load_spec, validate_spec

log = logging.getLogger("reaxfig")


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "log_level"):
        args.log_level = "info"
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(levelname)s %(message)s",
    )
    try:
        rc: int = args.func(args)
        return rc
    except ReaxfigError as e:
        print(e.format(), file=sys.stderr)
        return e.exit_code
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    except Exception as e:
        if getattr(args, "log_level", "info") == "debug":
            raise
        print(f"INTERNAL ERROR [{type(e).__name__}]: {e}", file=sys.stderr)
        print("  提示: 用 --log-level=debug 获取堆栈", file=sys.stderr)
        return 99


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="reaxfig", description="Reaction pathway SVG generator")
    p.add_argument("--log-level", choices=["debug", "info", "warn", "error"], default="info")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_build = sub.add_parser("build", help="Build pathway SVG from spec")
    p_build.add_argument("spec", type=Path)
    p_build.add_argument("-o", "--output-dir", type=Path, default=None)
    p_build.add_argument("--no-render", dest="do_render", action="store_false")
    p_build.add_argument("--no-manifest", dest="write_manifest", action="store_false")
    p_build.set_defaults(func=_cmd_build)

    p_render = sub.add_parser("render", help="Render SMILES to PNG")
    p_render.add_argument("smiles", nargs="+")
    p_render.add_argument("-o", "--output", type=Path, required=True)
    p_render.add_argument("--size", type=int, default=480)
    p_render.set_defaults(func=_cmd_render)

    p_validate = sub.add_parser("validate", help="Validate spec without rendering")
    p_validate.add_argument("spec", type=Path)
    p_validate.set_defaults(func=_cmd_validate)

    p_info = sub.add_parser("info", help="Print spec summary")
    p_info.add_argument("spec", type=Path)
    p_info.set_defaults(func=_cmd_info)

    return p


def _cmd_build(args: argparse.Namespace) -> int:
    out_dir = args.output_dir or Path("out") / args.spec.stem
    svg_path = build_pathway(
        args.spec, out_dir, do_render=args.do_render, write_manifest=args.write_manifest
    )
    print(f"\u2713 wrote {svg_path}")
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    for i, smi in enumerate(args.smiles):
        target = out / (f"mol_{i:04d}.png" if len(args.smiles) > 1 else "mol.png")
        render_molecule(smi, target, size=args.size)
        print(f"\u2713 wrote {target}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    spec = load_spec(args.spec)
    validate_spec(spec)
    print("OK")
    return 0


def _cmd_info(args: argparse.Namespace) -> int:
    spec = load_spec(args.spec)
    layout = compute_layout(spec)
    print(f"title: {spec.title}")
    print(f"molecules: {len(spec.molecules)}")
    print(f"reactions: {len(spec.reactions)}")
    print(f"layout: {spec.layout or 'auto'}")
    print(f"canvas_used: {layout.canvas_used[0]:.0f} x {layout.canvas_used[1]:.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
