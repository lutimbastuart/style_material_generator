"""
presets.py
==========

Maps an :class:`ImageAnalysis` onto concrete, tool-agnostic material
definitions.  Two layers are produced:

  1. **Style presets** -- the eight named variants requested in the brief
     (Photorealistic, Schematic, Neon, Matte, Metallic, Watercolor, Toon,
     Crystallographic).  Each is a :class:`Material` describing normalised
     shading coefficients plus a representative palette.

  2. **Drawing-method overrides** -- per-representation tweaks (surface,
     cartoon, licorice, VDW, ...) layered on top of a chosen preset, because a
     transparent surface and an opaque stick obviously need different opacity.

All numbers are normalised 0..1.  The individual generators
(:mod:`generators.vmd` etc.) are responsible for re-scaling them into each
program's native parameter ranges.
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .image_analysis import RGB, ImageAnalysis

# Canonical list of molecular drawing methods we emit settings for.
DRAWING_METHODS: List[str] = [
    "solid_surface",
    "transparent_surface",
    "mesh_surface",
    "dot_surface",
    "gaussian_surface",
    "new_cartoon",
    "cartoon_ribbon",
    "stick",
    "ball_and_stick",
    "sphere_vdw",
    "line_wireframe",
    "licorice",
]

PRESET_NAMES: List[str] = [
    "Photorealistic",
    "Schematic",
    "Neon",
    "Matte",
    "Metallic",
    "Watercolor",
    "Toon",
    "Crystallographic",
]


@dataclass
class Material:
    """Normalised, tool-agnostic material description (all scalars 0..1)."""

    name: str
    ambient: float = 0.3
    diffuse: float = 0.65
    specular: float = 0.4
    shininess: float = 0.5          # 0 = broad, 1 = tight highlight
    mirror: float = 0.0             # reflectivity
    opacity: float = 1.0
    outline: float = 0.0            # silhouette/edge strength
    emission: float = 0.0           # self-illumination (neon)
    color: RGB = (200, 200, 200)    # representative colour
    palette: List[RGB] = field(default_factory=list)
    background: RGB = (0, 0, 0)
    notes: str = ""


# --------------------------------------------------------------------------- #
#  Colour utilities
# --------------------------------------------------------------------------- #


def _adjust(rgb: RGB, sat_mul=1.0, val_mul=1.0, sat_set=None, val_set=None) -> RGB:
    """Tweak a colour in HSV space and clamp back to 0..255 RGB."""
    r, g, b = (v / 255.0 for v in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    s = sat_set if sat_set is not None else s * sat_mul
    v = val_set if val_set is not None else v * val_mul
    s = min(1.0, max(0.0, s))
    v = min(1.0, max(0.0, v))
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def _pastelize(palette: List[RGB]) -> List[RGB]:
    return [_adjust(c, sat_mul=0.45, val_mul=1.15) for c in palette]


def _saturate(palette: List[RGB]) -> List[RGB]:
    return [_adjust(c, sat_set=1.0, val_mul=1.1) for c in palette]


def _desaturate(palette: List[RGB]) -> List[RGB]:
    return [_adjust(c, sat_mul=0.25) for c in palette]


# --------------------------------------------------------------------------- #
#  Preset construction
# --------------------------------------------------------------------------- #


def build_presets(a: ImageAnalysis) -> Dict[str, Material]:
    """Return the eight named style presets derived from the analysis."""
    pal = a.palette or [(200, 200, 200)]
    base_color = pal[0]
    accent = a.accent_color
    dark_bg: RGB = (8, 8, 12)
    light_bg: RGB = (245, 245, 245)

    presets: Dict[str, Material] = {}

    # 1. Photorealistic -- mirror the extracted numbers as closely as possible.
    presets["Photorealistic"] = Material(
        name="Photorealistic",
        ambient=round(a.ambient, 3),
        diffuse=round(a.diffuse, 3),
        specular=round(a.specular, 3),
        shininess=round(a.shininess, 3),
        mirror=round(a.metallic * 0.4, 3),
        opacity=1.0,
        outline=0.0,
        color=base_color,
        palette=pal,
        background=a.background_color,
        notes="Closest match to the reference image's lighting and material.",
    )

    # 2. Schematic -- clean, even, publication ready.
    presets["Schematic"] = Material(
        name="Schematic",
        ambient=0.55, diffuse=0.75, specular=0.15, shininess=0.25,
        mirror=0.0, opacity=1.0, outline=0.1,
        color=_adjust(base_color, sat_mul=0.85, val_mul=1.05),
        palette=[_adjust(c, sat_mul=0.85, val_mul=1.05) for c in pal],
        background=light_bg,
        notes="Flat, evenly lit, minimal specular -- ideal for figures.",
    )

    # 3. Neon / Fluorescent -- emissive on a dark field.
    presets["Neon"] = Material(
        name="Neon",
        ambient=0.15, diffuse=0.45, specular=0.85, shininess=0.85,
        mirror=0.1, opacity=1.0, outline=0.0, emission=0.7,
        color=_adjust(accent, sat_set=1.0, val_set=1.0),
        palette=_saturate(pal),
        background=dark_bg,
        notes="Glowing, fully saturated colours against a near-black field.",
    )

    # 4. Matte -- no specular highlights at all.
    presets["Matte"] = Material(
        name="Matte",
        ambient=0.4, diffuse=0.85, specular=0.0, shininess=0.0,
        mirror=0.0, opacity=1.0, outline=0.0,
        color=_adjust(base_color, sat_mul=0.9),
        palette=[_adjust(c, sat_mul=0.9) for c in pal],
        background=a.background_color,
        notes="Pure Lambertian shading, zero gloss -- clay-like surfaces.",
    )

    # 5. Metallic -- high specularity, low roughness, reflective.
    presets["Metallic"] = Material(
        name="Metallic",
        ambient=0.2, diffuse=0.35, specular=1.0, shininess=0.95,
        mirror=0.7, opacity=1.0, outline=0.0,
        color=_adjust(base_color, sat_mul=0.4, val_mul=1.1),
        palette=_desaturate(pal),
        background=dark_bg,
        notes="Sharp, tight highlights with strong mirror reflection.",
    )

    # 6. Watercolor -- soft, pastel, slightly transparent.
    presets["Watercolor"] = Material(
        name="Watercolor",
        ambient=0.5, diffuse=0.7, specular=0.1, shininess=0.2,
        mirror=0.0, opacity=0.75, outline=0.15,
        color=_pastelize([base_color])[0],
        palette=_pastelize(pal),
        background=(250, 248, 244),
        notes="Pastel tones, soft edges, gentle transparency.",
    )

    # 7. Toon -- flat shading with strong outlines.
    presets["Toon"] = Material(
        name="Toon",
        ambient=0.6, diffuse=0.7, specular=0.0, shininess=0.0,
        mirror=0.0, opacity=1.0, outline=0.95,
        color=_adjust(base_color, sat_mul=1.1, val_mul=1.05),
        palette=_saturate(pal),
        background=light_bg,
        notes="Cel-shaded look: flat colour bands and bold silhouettes.",
    )

    # 8. Crystallographic -- glass-like, highly transparent.
    presets["Crystallographic"] = Material(
        name="Crystallographic",
        ambient=0.25, diffuse=0.4, specular=0.9, shininess=0.9,
        mirror=0.35, opacity=0.35, outline=0.05,
        color=_adjust(base_color, sat_mul=0.6, val_mul=1.15),
        palette=[_adjust(c, sat_mul=0.6, val_mul=1.15) for c in pal],
        background=dark_bg,
        notes="Transparent, faceted, glass-like surfaces with bright glints.",
    )

    return presets


# --------------------------------------------------------------------------- #
#  Per-drawing-method overrides
# --------------------------------------------------------------------------- #

# Multipliers / overrides applied on top of a preset for each representation.
# Keys map to attributes of Material; opacity/outline are absolute when given.
_METHOD_OVERRIDES: Dict[str, Dict[str, float]] = {
    "solid_surface":        {"opacity_min": 1.0,  "specular_mul": 1.0},
    "transparent_surface":  {"opacity_abs": 0.45, "specular_mul": 1.1},
    "mesh_surface":         {"opacity_abs": 0.85, "specular_mul": 0.6, "outline_add": 0.1},
    "dot_surface":          {"opacity_abs": 0.9,  "specular_mul": 0.5},
    "gaussian_surface":     {"opacity_min": 0.95, "specular_mul": 1.0},
    "new_cartoon":          {"specular_mul": 0.9},
    "cartoon_ribbon":       {"specular_mul": 0.8},
    "stick":                {"specular_mul": 1.05, "shininess_mul": 1.05},
    "ball_and_stick":       {"specular_mul": 1.05},
    "sphere_vdw":           {"specular_mul": 1.1,  "shininess_mul": 1.1},
    "line_wireframe":       {"specular_mul": 0.0,  "shininess_mul": 0.0},
    "licorice":             {"specular_mul": 1.05, "shininess_mul": 1.05},
}


def material_for_method(base: Material, method: str) -> Material:
    """Layer a drawing-method override on top of a preset Material."""
    o = _METHOD_OVERRIDES.get(method, {})
    m = Material(**{**base.__dict__})
    m.name = f"{base.name}_{method}"

    if "specular_mul" in o:
        m.specular = round(min(1.0, base.specular * o["specular_mul"]), 3)
    if "shininess_mul" in o:
        m.shininess = round(min(1.0, base.shininess * o["shininess_mul"]), 3)
    if "outline_add" in o:
        m.outline = round(min(1.0, base.outline + o["outline_add"]), 3)
    if "opacity_abs" in o:
        # only force more transparency than the preset already has
        m.opacity = round(min(base.opacity, o["opacity_abs"]), 3)
    if "opacity_min" in o:
        m.opacity = round(max(base.opacity, o["opacity_min"]), 3)
    return m


def all_methods(base: Material) -> Dict[str, Material]:
    """Return a {method: Material} mapping for every drawing method."""
    return {meth: material_for_method(base, meth) for meth in DRAWING_METHODS}
