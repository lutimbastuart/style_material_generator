"""
image_analysis.py
=================

Pure computer-vision analysis of a reference image. No ML model, no network.

The module loads an image, then derives:
  * a dominant colour palette (k-means clustering)
  * material properties      (roughness, shininess, specularity, metallic)
  * lighting estimation      (ambient / diffuse / specular + light direction)
  * texture characteristics  (smooth / matte / glossy / translucent / crystalline)
  * background style          (dark field / light field / gradient)

Everything is expressed as plain Python floats in the range 0..1 (except colours
which are 0..255 RGB tuples) so that the downstream generators can map the same
numbers onto VMD, PyMOL and Chimera parameter spaces.

scikit-learn is used for k-means when available; a small NumPy implementation is
provided as an automatic fallback so the tool still runs in minimal environments.
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass, field
from typing import List, Tuple

import numpy as np
from PIL import Image

RGB = Tuple[int, int, int]

# --------------------------------------------------------------------------- #
#  Data container
# --------------------------------------------------------------------------- #


@dataclass
class ImageAnalysis:
    """Normalised description of the visual character of an image."""

    # palette -------------------------------------------------------------- #
    palette: List[RGB] = field(default_factory=list)          # dominant colours
    palette_weights: List[float] = field(default_factory=list)  # fraction 0..1
    accent_color: RGB = (255, 255, 255)                        # most saturated

    # global colour stats (0..1) ------------------------------------------- #
    brightness: float = 0.5
    contrast: float = 0.5
    saturation: float = 0.5

    # material properties (0..1) ------------------------------------------- #
    roughness: float = 0.5
    shininess: float = 0.5
    specularity: float = 0.5
    metallic: float = 0.5

    # lighting estimation (0..1 components) -------------------------------- #
    ambient: float = 0.3
    diffuse: float = 0.6
    specular: float = 0.4
    light_direction: Tuple[float, float, float] = (-0.5, 0.7, 0.5)

    # categorical descriptions --------------------------------------------- #
    texture: str = "smooth"          # smooth|matte|glossy|translucent|crystalline
    background: str = "dark field"   # dark field|light field|gradient
    background_color: RGB = (0, 0, 0)

    def summary(self) -> str:
        """Human readable one-screen summary (used by the CLI and README)."""
        lines = [
            "Image analysis summary",
            "----------------------",
            f"  brightness   : {self.brightness:.2f}",
            f"  contrast     : {self.contrast:.2f}",
            f"  saturation   : {self.saturation:.2f}",
            f"  roughness    : {self.roughness:.2f}",
            f"  shininess    : {self.shininess:.2f}",
            f"  specularity  : {self.specularity:.2f}",
            f"  metallic     : {self.metallic:.2f}",
            f"  ambient      : {self.ambient:.2f}",
            f"  diffuse      : {self.diffuse:.2f}",
            f"  specular     : {self.specular:.2f}",
            f"  light dir    : ({self.light_direction[0]:+.2f},"
            f" {self.light_direction[1]:+.2f}, {self.light_direction[2]:+.2f})",
            f"  texture      : {self.texture}",
            f"  background    : {self.background}  rgb{self.background_color}",
            f"  accent color : rgb{self.accent_color}",
            "  palette      : "
            + ", ".join(f"#{r:02x}{g:02x}{b:02x}" for r, g, b in self.palette),
        ]
        return "\n".join(lines)


# --------------------------------------------------------------------------- #
#  k-means (sklearn with NumPy fallback)
# --------------------------------------------------------------------------- #


def _kmeans(pixels: np.ndarray, k: int, seed: int = 0):
    """Return (centers Kx3 float, labels N).  Tries sklearn, else NumPy Lloyd."""
    try:
        from sklearn.cluster import KMeans

        km = KMeans(n_clusters=k, n_init=4, random_state=seed)
        labels = km.fit_predict(pixels)
        return km.cluster_centers_, labels
    except Exception:  # pragma: no cover - exercised only without sklearn
        return _kmeans_numpy(pixels, k, seed)


def _kmeans_numpy(pixels: np.ndarray, k: int, seed: int = 0, iters: int = 25):
    """Minimal Lloyd's algorithm with k-means++ style seeding."""
    rng = np.random.default_rng(seed)
    n = len(pixels)
    # k-means++ seeding
    centers = [pixels[rng.integers(n)]]
    for _ in range(1, k):
        d2 = np.min(
            ((pixels[:, None, :] - np.array(centers)[None, :, :]) ** 2).sum(-1),
            axis=1,
        )
        probs = d2 / max(d2.sum(), 1e-9)
        centers.append(pixels[rng.choice(n, p=probs)])
    centers = np.array(centers, dtype=float)

    labels = np.zeros(n, dtype=int)
    for _ in range(iters):
        dists = ((pixels[:, None, :] - centers[None, :, :]) ** 2).sum(-1)
        new_labels = dists.argmin(1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for j in range(k):
            members = pixels[labels == j]
            if len(members):
                centers[j] = members.mean(0)
    return centers, labels


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #


def _luminance(arr: np.ndarray) -> np.ndarray:
    """Rec. 601 luma from an HxWx3 uint8/float array, returned 0..1."""
    a = arr.astype(float) / 255.0
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.299 * a[..., 2]


def _saturation_map(arr: np.ndarray) -> np.ndarray:
    """HSV saturation per pixel, 0..1, from an HxWx3 array."""
    a = arr.astype(float) / 255.0
    mx = a.max(-1)
    mn = a.min(-1)
    return np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0.0)


# --------------------------------------------------------------------------- #
#  Main entry point
# --------------------------------------------------------------------------- #


def analyze_image(path: str, n_colors: int = 6, max_side: int = 320) -> ImageAnalysis:
    """Run the full analysis pipeline on the image at *path*."""
    img = Image.open(path)
    # GIFs / palette images / RGBA -> flat RGB on a representative frame
    if getattr(img, "is_animated", False):
        img.seek(0)
    img = img.convert("RGB")

    # downscale for speed (analysis is statistical, full res is unnecessary)
    w, h = img.size
    scale = max(w, h) / float(max_side)
    if scale > 1:
        img = img.resize((max(1, int(w / scale)), max(1, int(h / scale))))
    arr = np.asarray(img)                       # HxWx3 uint8
    H, W, _ = arr.shape
    flat = arr.reshape(-1, 3).astype(float)

    res = ImageAnalysis()

    # ---- per-pixel maps + foreground mask ------------------------------- #
    # Molecular renders are usually a subject on a flat field. Estimating
    # material/lighting from the *whole* frame lets a big black background
    # swamp the molecule, so we isolate the foreground (the actual subject)
    # and base most statistics on it.
    lum = _luminance(arr)
    sat = _saturation_map(arr)
    res.background, res.background_color = _classify_background(arr, lum)
    bg = np.array(res.background_color, dtype=float) / 255.0
    rgb01 = arr.astype(float) / 255.0
    bg_dist = np.linalg.norm(rgb01 - bg, axis=-1)        # colour distance to bg
    fg_mask = bg_dist > 0.18                              # subject pixels
    if fg_mask.mean() < 0.02:                             # almost no subject
        fg_mask = np.ones_like(fg_mask, dtype=bool)
    fg_flat = arr.reshape(-1, 3).astype(float)[fg_mask.reshape(-1)]
    fg_lum = lum[fg_mask]
    fg_sat = sat[fg_mask]

    # ---- palette (clustered on foreground only) ------------------------- #
    pal_src = fg_flat if len(fg_flat) > 16 else flat
    k = min(n_colors, len(np.unique(pal_src, axis=0)))
    k = max(1, k)
    centers, labels = _kmeans(pal_src, k)
    counts = np.bincount(labels, minlength=k).astype(float)
    order = np.argsort(counts)[::-1]
    res.palette = [tuple(int(round(c)) for c in centers[i]) for i in order]
    res.palette_weights = [float(counts[i] / counts.sum()) for i in order]

    # most saturated palette colour becomes the accent
    def _sat(rgb: RGB) -> float:
        r, g, b = (v / 255.0 for v in rgb)
        return colorsys.rgb_to_hsv(r, g, b)[1]

    res.accent_color = max(res.palette, key=_sat)

    # ---- colour stats (foreground) -------------------------------------- #
    res.brightness = float(np.clip(fg_lum.mean(), 0, 1))
    res.contrast = float(np.clip(fg_lum.std() * 2.0, 0, 1))     # *2 -> usable range
    res.saturation = float(np.clip(fg_sat.mean(), 0, 1))

    # ---- specular highlights (within the subject) ----------------------- #
    # Fraction of near-white, low-saturation foreground pixels => specular glints.
    highlight_mask = (fg_lum > 0.85) & (fg_sat < 0.25)
    highlight_frac = float(highlight_mask.mean())
    res.specularity = float(np.clip(highlight_frac * 6.0, 0, 1))

    # Shininess: how *concentrated* the highlights are. Tight, isolated glints
    # (small bright fraction but high peak luma) read as very shiny.
    peak = float(np.percentile(fg_lum, 99))
    tightness = peak * (1.0 - min(1.0, highlight_frac * 10))
    res.shininess = float(np.clip(0.35 * peak + 0.65 * tightness, 0, 1))

    # Roughness is the visual inverse of shininess, nudged by local texture
    # (high-frequency luminance variation = rough/grainy surface). Texture is
    # measured over the whole frame where neighbouring pixels are defined.
    gx = np.abs(np.diff(lum, axis=1)).mean()
    gy = np.abs(np.diff(lum, axis=0)).mean()
    micro_texture = float(np.clip((gx + gy) * 4.0, 0, 1))
    res.roughness = float(np.clip(0.6 * (1.0 - res.shininess) + 0.4 * micro_texture, 0, 1))

    # Metallic: bright specular + low saturation in the brightest regions.
    bright_sel = fg_lum > 0.7
    hi_sat = float(fg_sat[bright_sel].mean()) if np.any(bright_sel) else res.saturation
    res.metallic = float(np.clip(res.specularity * (1.0 - hi_sat), 0, 1))

    # ---- lighting estimation (foreground body) -------------------------- #
    # Ambient ~ how lit the subject's shadow side is (dark-but-not-black fill).
    res.ambient = float(np.clip(np.percentile(fg_lum, 10), 0, 1))
    # Diffuse ~ mid-tone body illumination of the subject.
    res.diffuse = float(np.clip(np.percentile(fg_lum, 55), 0.15, 1))
    # Specular ~ strength of the brightest glints above the diffuse body.
    res.specular = float(np.clip((peak - res.diffuse) * 2.0 + highlight_frac * 3, 0, 1))

    # Light direction: vector from image centre to the brightest subject
    # region (background is zeroed so it can't pull the centroid).
    ys, xs = np.mgrid[0:H, 0:W]
    lum_fg = lum * fg_mask
    wsum = lum_fg.sum() + 1e-9
    cx = (xs * lum_fg).sum() / wsum
    cy = (ys * lum_fg).sum() / wsum
    dx = (cx - W / 2.0) / (W / 2.0)         # +x = right
    dy = (H / 2.0 - cy) / (H / 2.0)         # +y = up (image y is flipped)
    dz = max(0.3, 1.0 - np.hypot(dx, dy))   # light always somewhat toward viewer
    norm = float(np.linalg.norm((dx, dy, dz))) or 1.0
    res.light_direction = (float(dx / norm), float(dy / norm), float(dz / norm))

    # ---- texture classification ----------------------------------------- #
    # (background was already classified above for the foreground mask)
    res.texture = _classify_texture(res, highlight_frac)

    return res


def _classify_texture(a: ImageAnalysis, highlight_frac: float) -> str:
    """Pick the single best texture label from the extracted scalars."""
    # translucent: many soft mid-bright pixels, low contrast, moderate sat
    if a.contrast < 0.35 and a.brightness > 0.55 and a.specularity < 0.5:
        translucent = True
    else:
        translucent = False

    if a.specularity > 0.55 and a.contrast > 0.45:
        return "crystalline"          # sharp facets + strong glints
    if a.shininess > 0.6 and highlight_frac > 0.01:
        return "glossy"
    if a.metallic > 0.5:
        return "glossy"
    if translucent:
        return "translucent"
    if a.roughness > 0.55 and a.specularity < 0.35:
        return "matte"
    return "smooth"


def _classify_background(arr: np.ndarray, lum: np.ndarray):
    """Inspect the image border to decide dark/light/gradient + a base colour."""
    H, W, _ = arr.shape
    b = max(2, min(H, W) // 20)
    border = np.concatenate(
        [
            arr[:b, :, :].reshape(-1, 3),
            arr[-b:, :, :].reshape(-1, 3),
            arr[:, :b, :].reshape(-1, 3),
            arr[:, -b:, :].reshape(-1, 3),
        ]
    )
    bg_color = tuple(int(round(c)) for c in border.mean(0))
    bg_lum = float(np.mean(0.299 * border[:, 0] + 0.587 * border[:, 1]
                           + 0.299 * border[:, 2]) / 255.0)

    # gradient if the four edges differ a lot in luminance
    edge_lum = [
        float(lum[:b, :].mean()),
        float(lum[-b:, :].mean()),
        float(lum[:, :b].mean()),
        float(lum[:, -b:].mean()),
    ]
    if max(edge_lum) - min(edge_lum) > 0.18:
        return "gradient", bg_color
    if bg_lum < 0.4:
        return "dark field", bg_color
    return "light field", bg_color
