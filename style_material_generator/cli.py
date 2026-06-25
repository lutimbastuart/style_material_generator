"""
cli.py
======

Command-line entry point for style_material_generator.

    python -m style_material_generator --image ref.png --output out/ --preview

Arguments
    --image       input reference image (PNG/JPG/TIFF/GIF)
    --output      output directory (created if missing)
    --tools       comma list of vmd,pymol,chimera (default: all)
    --preview     also write preview.html
    --style-name  base name for the styles (default: from image filename)
    --colors      number of dominant palette colours (default 6)
    --validate    syntax-check the generated scripts and print a report
"""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .image_analysis import analyze_image
from .presets import build_presets
from .preview import generate as preview_generate
from .generators import chimera as gen_chimera
from .generators import pymol as gen_pymol
from .generators import vmd as gen_vmd
from .validate import validate_paths

ALL_TOOLS = ["vmd", "pymol", "chimera"]
_EXT = {"vmd": ".tcl", "pymol": ".py", "chimera": ".py"}
_GEN = {"vmd": gen_vmd, "pymol": gen_pymol, "chimera": gen_chimera}


def _parse_args(argv):
    p = argparse.ArgumentParser(
        prog="style_material_generator",
        description="Generate VMD/PyMOL/Chimera molecular style packs from an "
                    "image.",
    )
    p.add_argument("--image", required=True, help="input reference image path")
    p.add_argument("--output", default="smg_output", help="output directory")
    p.add_argument("--tools", default="all",
                   help="comma list: vmd,pymol,chimera (default all)")
    p.add_argument("--preview", action="store_true",
                   help="also generate preview.html")
    p.add_argument("--style-name", default=None,
                   help="base name for styles (default: from image filename)")
    p.add_argument("--colors", type=int, default=6,
                   help="number of dominant palette colours (default 6)")
    p.add_argument("--validate", action="store_true",
                   help="syntax-check generated scripts and print a report")
    p.add_argument("--version", action="version",
                   version="style_material_generator %s" % __version__)
    return p.parse_args(argv)


def _resolve_tools(spec: str):
    if spec.strip().lower() in ("all", ""):
        return list(ALL_TOOLS)
    tools = []
    for t in spec.split(","):
        t = t.strip().lower()
        if t and t not in ALL_TOOLS:
            raise SystemExit("Unknown tool '%s' (choose from %s)"
                             % (t, ", ".join(ALL_TOOLS)))
        if t:
            tools.append(t)
    return tools or list(ALL_TOOLS)


def main(argv=None):
    args = _parse_args(sys.argv[1:] if argv is None else argv)

    if not os.path.isfile(args.image):
        raise SystemExit("Image not found: %s" % args.image)

    tools = _resolve_tools(args.tools)
    style_name = args.style_name or _derive_name(args.image)
    os.makedirs(args.output, exist_ok=True)

    print("style_material_generator %s" % __version__)
    print("  image      : %s" % args.image)
    print("  output     : %s" % args.output)
    print("  tools      : %s" % ", ".join(tools))
    print("  style name : %s" % style_name)
    print()

    # 1. analyse
    analysis = analyze_image(args.image, n_colors=args.colors)
    print(analysis.summary())
    print()

    # 2. presets
    presets = build_presets(analysis)

    # 3. generate per-tool scripts
    written = []
    for tool in tools:
        text = _GEN[tool].generate(analysis, presets, style_name)
        fname = "%s_%s%s" % (style_name, tool, _EXT[tool])
        path = os.path.join(args.output, fname)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        written.append(path)
        print("  wrote %s" % path)

    # 4. preview
    if args.preview:
        html = preview_generate(analysis, presets, style_name,
                                image_name=os.path.basename(args.image))
        ppath = os.path.join(args.output, "preview.html")
        with open(ppath, "w", encoding="utf-8") as fh:
            fh.write(html)
        written.append(ppath)
        print("  wrote %s" % ppath)

    # 5. validate
    if args.validate:
        print()
        ok = validate_paths([p for p in written if not p.endswith(".html")])
        if not ok:
            return 1

    print("\nDone.")
    return 0


def _derive_name(image_path: str) -> str:
    base = os.path.splitext(os.path.basename(image_path))[0]
    cleaned = "".join(c if c.isalnum() else "_" for c in base).strip("_")
    return cleaned or "style"


if __name__ == "__main__":
    raise SystemExit(main())
