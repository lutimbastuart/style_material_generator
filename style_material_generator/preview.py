"""
preview.py
==========

Build a self-contained ``preview.html`` (no external assets, no JS frameworks)
showing:

  * the extracted dominant colour palette as swatches
  * material-property bars (roughness/shininess/specularity/metallic/...)
  * an estimated lighting diagram (inline SVG) with the light-direction vector
  * one card per named style preset, rendered with its own colours/material feel
"""

from __future__ import annotations

from typing import Dict

from .image_analysis import ImageAnalysis
from .presets import Material


def _hex(rgb):
    return "#%02x%02x%02x" % (rgb[0], rgb[1], rgb[2])


def _bar(label: str, value: float) -> str:
    pct = int(round(max(0.0, min(1.0, value)) * 100))
    return f"""
      <div class="bar">
        <span class="bar-label">{label}</span>
        <span class="bar-track"><span class="bar-fill" style="width:{pct}%"></span></span>
        <span class="bar-val">{value:0.2f}</span>
      </div>"""


def _lighting_svg(a: ImageAnalysis) -> str:
    """Inline SVG: sphere lit from the estimated light direction."""
    dx, dy, dz = a.light_direction
    # place the light marker on a 200x200 canvas (origin = sphere centre 100,100)
    lx = 100 + dx * 80
    ly = 100 - dy * 80          # SVG y grows downward
    # specular highlight position on the sphere (toward the light)
    hx = 100 + dx * 45
    hy = 100 - dy * 45
    hi = 0.3 + a.specular * 0.7
    return f"""
    <svg width="220" height="220" viewBox="0 0 200 200">
      <defs>
        <radialGradient id="lit" cx="{hx/2:0.0f}%" cy="{hy/2:0.0f}%" r="75%">
          <stop offset="0%" stop-color="rgba(255,255,255,{hi:0.2f})"/>
          <stop offset="35%" stop-color="rgba(180,180,190,1)"/>
          <stop offset="100%" stop-color="rgba(20,20,30,1)"/>
        </radialGradient>
      </defs>
      <rect x="0" y="0" width="200" height="200" rx="10"
            fill="{_hex(a.background_color)}"/>
      <circle cx="100" cy="100" r="70" fill="url(#lit)"/>
      <circle cx="{hx:0.0f}" cy="{hy:0.0f}" r="{4+a.specular*8:0.0f}"
              fill="rgba(255,255,255,{hi:0.2f})"/>
      <line x1="100" y1="100" x2="{lx:0.0f}" y2="{ly:0.0f}"
            stroke="#ffcc33" stroke-width="2" stroke-dasharray="4 3"/>
      <circle cx="{lx:0.0f}" cy="{ly:0.0f}" r="8" fill="#ffcc33"/>
      <text x="{lx:0.0f}" y="{ly-12:0.0f}" font-size="11" fill="#ffcc33"
            text-anchor="middle">light</text>
    </svg>"""


def _preset_card(m: Material) -> str:
    swatches = "".join(
        f'<span class="mini" style="background:{_hex(c)}"></span>'
        for c in m.palette[:6]
    )
    # fake a lit sample using the preset's representative colour + shininess
    hi = int(round(m.specular * 100))
    return f"""
    <div class="card" style="background:{_hex(m.background)}">
      <div class="card-title">{m.name}</div>
      <div class="sample"
           style="background:radial-gradient(circle at 35% 30%,
                  rgba(255,255,255,{0.2 + m.specular*0.6:0.2f}) 0%,
                  {_hex(m.color)} {30 + m.shininess*30:0.0f}%,
                  rgba(0,0,0,{0.5*(1-m.emission):0.2f}) 100%);
                  opacity:{m.opacity:0.2f};
                  box-shadow:0 0 {m.emission*30:0.0f}px {_hex(m.color)};"></div>
      <div class="mini-row">{swatches}</div>
      <div class="card-meta">
        spec {m.specular:0.2f} · shine {m.shininess:0.2f} ·
        opac {m.opacity:0.2f} · out {m.outline:0.2f}
      </div>
      <div class="card-notes">{m.notes}</div>
    </div>"""


def generate(analysis: ImageAnalysis, presets: Dict[str, Material],
             style_name: str, image_name: str = "") -> str:
    swatches = "".join(
        f"""
      <div class="swatch">
        <span class="chip" style="background:{_hex(c)}"></span>
        <span class="chip-hex">{_hex(c)}</span>
        <span class="chip-w">{w*100:0.0f}%</span>
      </div>"""
        for c, w in zip(analysis.palette, analysis.palette_weights)
    )

    bars = "".join([
        _bar("brightness", analysis.brightness),
        _bar("contrast", analysis.contrast),
        _bar("saturation", analysis.saturation),
        _bar("roughness", analysis.roughness),
        _bar("shininess", analysis.shininess),
        _bar("specularity", analysis.specularity),
        _bar("metallic", analysis.metallic),
        _bar("ambient", analysis.ambient),
        _bar("diffuse", analysis.diffuse),
        _bar("specular", analysis.specular),
    ])

    cards = "".join(_preset_card(m) for m in presets.values())

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{style_name} — style preview</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif;
         margin: 0; background:#15171c; color:#e8e8ee; }}
  header {{ padding: 24px 32px; border-bottom:1px solid #2a2d36; }}
  h1 {{ margin:0 0 4px; font-size:22px; }}
  .sub {{ color:#9aa0ad; font-size:13px; }}
  section {{ padding: 24px 32px; border-bottom:1px solid #2a2d36; }}
  h2 {{ font-size:14px; text-transform:uppercase; letter-spacing:.08em;
        color:#9aa0ad; margin:0 0 16px; }}
  .palette {{ display:flex; flex-wrap:wrap; gap:14px; }}
  .swatch {{ display:flex; flex-direction:column; align-items:center; gap:4px; }}
  .chip {{ width:64px; height:64px; border-radius:10px;
           box-shadow:0 2px 8px rgba(0,0,0,.4); }}
  .chip-hex {{ font-family:monospace; font-size:11px; }}
  .chip-w {{ font-size:11px; color:#9aa0ad; }}
  .grid {{ display:grid; grid-template-columns: 1fr 260px; gap:32px;
           align-items:start; }}
  .bar {{ display:flex; align-items:center; gap:12px; margin-bottom:9px; }}
  .bar-label {{ width:96px; font-size:12px; color:#c4c8d2; }}
  .bar-track {{ flex:1; height:10px; background:#262a33; border-radius:6px;
                overflow:hidden; }}
  .bar-fill {{ display:block; height:100%;
               background:linear-gradient(90deg,#4f7cff,#8a5cff); }}
  .bar-val {{ width:40px; text-align:right; font-family:monospace; font-size:12px; }}
  .cards {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(190px,1fr));
            gap:18px; }}
  .card {{ border-radius:14px; padding:14px; border:1px solid #2a2d36; }}
  .card-title {{ font-weight:600; margin-bottom:10px; }}
  .sample {{ height:110px; border-radius:10px; margin-bottom:10px; }}
  .mini-row {{ display:flex; gap:4px; margin-bottom:8px; }}
  .mini {{ width:20px; height:20px; border-radius:4px; }}
  .card-meta {{ font-family:monospace; font-size:11px; color:#c4c8d2; }}
  .card-notes {{ font-size:11px; color:#9aa0ad; margin-top:6px; line-height:1.4; }}
  .tags span {{ display:inline-block; background:#262a33; border-radius:20px;
                padding:3px 10px; font-size:12px; margin:0 6px 6px 0; }}
</style>
</head>
<body>
<header>
  <h1>{style_name} — molecular style pack</h1>
  <div class="sub">Generated by style_material_generator
    {("· source: " + image_name) if image_name else ""}</div>
</header>

<section>
  <h2>Dominant palette</h2>
  <div class="palette">{swatches}</div>
</section>

<section>
  <h2>Material &amp; lighting analysis</h2>
  <div class="grid">
    <div>{bars}</div>
    <div>
      {_lighting_svg(analysis)}
      <div class="tags" style="margin-top:14px;">
        <span>texture: {analysis.texture}</span>
        <span>background: {analysis.background}</span>
      </div>
    </div>
  </div>
</section>

<section>
  <h2>Style presets</h2>
  <div class="cards">{cards}</div>
</section>

</body>
</html>
"""
