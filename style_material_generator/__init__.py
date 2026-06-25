"""
style_material_generator
========================

Analyse a reference image and generate molecular-visualisation material/style
packs for VMD, PyMOL and UCSF Chimera, plus an HTML preview.

Public API
----------
    analyze_image(path)            -> ImageAnalysis
    build_presets(analysis)        -> {name: Material}
    generators.vmd.generate(...)   -> str  (.tcl)
    generators.pymol.generate(...) -> str  (.py)
    generators.chimera.generate(...) -> str (.py)
    preview.generate(...)          -> str  (.html)
"""

from __future__ import annotations

from .image_analysis import ImageAnalysis, analyze_image
from .presets import (DRAWING_METHODS, PRESET_NAMES, Material, build_presets,
                      all_methods, material_for_method)

__version__ = "1.0.0"

__all__ = [
    "ImageAnalysis",
    "analyze_image",
    "Material",
    "build_presets",
    "all_methods",
    "material_for_method",
    "DRAWING_METHODS",
    "PRESET_NAMES",
    "__version__",
]
