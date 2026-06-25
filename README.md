# style_material_generator

Analyse a reference image and automatically generate **molecular-visualisation
material / style packs** for **VMD**, **PyMOL** and **UCSF Chimera**, plus an
HTML preview of everything it extracted.

It is pure computer vision — **no ML model, no GPU, no network calls**. Point it
at any rendered molecule (or any image at all) and it will reverse-engineer a
palette, a material feel, and a lighting rig, then write copy-paste-ready
scripts for each program.

```
image  ──►  CV analysis  ──►  8 style presets  ──►  VMD .tcl
                                                 ├─►  PyMOL .py
                                                 ├─►  Chimera .py
                                                 └─►  preview.html
```

---

## Install

Python 3.10+.

```bash
cd style_material_generator
pip install -r requirements.txt        # numpy, Pillow, scikit-learn
# optional: install as a command
pip install -e .
```

`scikit-learn` is used for k-means palette extraction. If it is missing the tool
automatically falls back to a built-in NumPy k-means, so it still runs in
minimal environments.

> On this machine the `base` and `devops` conda envs already have all three
> dependencies: `conda run -n base python -m style_material_generator ...`

---

## Usage

```bash
python -m style_material_generator \
    --image sample_images/wm_1GZX_Haemoglobin.png \
    --output examples/haemoglobin \
    --tools all \
    --preview \
    --validate
```

### Arguments

| Flag           | Default                | Meaning |
|----------------|------------------------|---------|
| `--image`      | *(required)*           | Input reference image (PNG / JPG / TIFF / GIF). |
| `--output`     | `smg_output`           | Output directory (created if missing). |
| `--tools`      | `all`                  | Comma list of `vmd,pymol,chimera`. |
| `--preview`    | off                    | Also write `preview.html`. |
| `--style-name` | derived from filename  | Base name used for the materials and output files. |
| `--colors`     | `6`                    | Number of dominant palette colours to extract. |
| `--validate`   | off                    | Syntax-check every generated script and print a report. |

### Output files

For `--style-name foo`:

```
foo_vmd.tcl        # source from the VMD Tk console
foo_pymol.py       # run from the PyMOL command line
foo_chimera.py     # chimera --script foo_chimera.py
preview.html       # open in any browser (only with --preview)
```

---

## How the image is analysed

All scalars are normalised to `0..1`. Material/lighting statistics are computed
on the **foreground** (the subject), after masking out a flat background, so a
big black field does not swamp a dark molecule.

| Property        | How it is estimated |
|-----------------|---------------------|
| **palette**     | k-means clustering of foreground pixels (most populous clusters first). |
| **brightness**  | mean luma of the subject. |
| **contrast**    | luma standard deviation. |
| **saturation**  | mean HSV saturation. |
| **specularity** | fraction of near-white, low-saturation pixels (glints). |
| **shininess**   | how *tight / concentrated* those highlights are. |
| **roughness**   | inverse of shininess + high-frequency micro-texture. |
| **metallic**    | bright specular combined with low colour in the highlights. |
| **ambient**     | luminance of the subject's shadow side (10th percentile). |
| **diffuse**     | mid-tone body illumination (55th percentile). |
| **specular**    | peak brightness above the diffuse body. |
| **light dir.**  | vector from frame centre to the brightest foreground centroid. |
| **texture**     | smooth / matte / glossy / translucent / crystalline. |
| **background**  | dark field / light field / gradient, plus a base colour. |

---

## The eight style presets

Every run produces these named variants (each a full material + palette):

| Preset            | Character |
|-------------------|-----------|
| `Photorealistic`  | Closest match to the input image's lighting and material. |
| `Schematic`       | Flat, evenly lit, minimal specular — publication figures. |
| `Neon`            | Emissive, fully saturated colours on a near-black field. |
| `Matte`           | Pure Lambertian, zero gloss — clay-like. |
| `Metallic`        | Sharp tight highlights, strong mirror reflection. |
| `Watercolor`      | Pastel tones, soft edges, gentle transparency. |
| `Toon`            | Cel-shaded — flat colour bands, bold silhouettes. |
| `Crystallographic`| Transparent, faceted, glass-like with bright glints. |

---

## Drawing methods covered

Each preset is expanded into per-representation settings for **all** standard
molecular drawing methods, and the normalised method is mapped onto each
program's native command:

| Normalised method      | VMD          | PyMOL              | Chimera |
|------------------------|--------------|--------------------|---------|
| solid_surface          | `Surf`       | `surface`          | `surface` |
| transparent_surface    | `Surf`       | `surface`+transp.  | `surface`+transp. |
| mesh_surface           | `MSMS`       | `mesh`             | `surfrepr mesh` |
| dot_surface            | `Dotted`     | `dots`             | `surfrepr dot` |
| gaussian_surface       | `QuickSurf`  | `surface`          | `molmap` |
| new_cartoon            | `NewCartoon` | `cartoon`          | `ribbon supersmooth` |
| cartoon_ribbon         | `Cartoon`    | `ribbon`           | `ribbon rounded` |
| stick                  | `Bonds`      | `sticks`           | `represent stick` |
| ball_and_stick         | `CPK`        | `sticks`+spheres   | `represent bs` |
| sphere_vdw             | `VDW`        | `spheres`          | `represent sphere` |
| line_wireframe         | `Lines`      | `lines`            | `represent wire` |
| licorice               | `Licorice`   | `sticks` (fat)     | `represent stick` |

---

## Using the generated scripts

**VMD** — in the Tk console (Extensions ▸ Tk Console):
```tcl
source foo_vmd.tcl
```
This sets the background/lighting, creates one material per preset
(`Photorealistic`, `Neon`, …), prints ready `mol representation` blocks, and maps
the palette onto editable colour IDs.

**PyMOL** — at the command line:
```python
run foo_pymol.py
apply_Photorealistic()      # or apply_Neon(), apply_Metallic(), ...
set_method_sphere_vdw()     # optional per-representation helpers
```

**Chimera** — `chimera --script foo_chimera.py`, or in the Python shell:
```python
execfile("foo_chimera.py")
apply_Photorealistic()
set_method_transparent_surface()
```
The Chimera script is written in Python-2/3-compatible syntax and drives Chimera
via `runCommand`; off-Chimera it falls back to printing the commands (so
`--validate` works without Chimera installed).

---

## `--validate`

- **`.py`** scripts (PyMOL, Chimera) are checked with `ast.parse` — every Python
  syntax error is caught, fully offline (the PyMOL/Chimera modules are never
  imported).
- **`.tcl`** scripts get a structural check: brace/bracket balance plus a sanity
  check on `material change` / `mol representation` argument counts.

Example report:
```
  [PASS] foo_vmd.tcl       OK (195 lines, braces/brackets balanced)
  [PASS] foo_pymol.py      OK (ast.parse clean, 370 lines)
  [PASS] foo_chimera.py    OK (ast.parse clean, 420 lines)
```

---

## Project layout

```
style_material_generator/
├── style_material_generator/
│   ├── __init__.py          # public API
│   ├── __main__.py          # python -m entry point
│   ├── cli.py               # argument parsing + orchestration
│   ├── image_analysis.py    # CV pipeline -> ImageAnalysis
│   ├── presets.py           # ImageAnalysis -> 8 presets + per-method overrides
│   ├── preview.py           # preview.html builder
│   ├── validate.py          # --validate (.py ast + .tcl structural)
│   └── generators/
│       ├── vmd.py           # -> .tcl
│       ├── pymol.py         # -> .py
│       └── chimera.py       # -> .py
├── sample_images/           # Wikimedia molecular renders (test inputs)
├── examples/                # pre-generated output packs
├── requirements.txt
├── setup.py
└── README.md
```

---

## Programmatic API

```python
from style_material_generator import analyze_image, build_presets
from style_material_generator.generators import vmd

a = analyze_image("sample_images/wm_Caffeine-3D-balls.png")
print(a.summary())
presets = build_presets(a)
tcl = vmd.generate(a, presets, style_name="caffeine")
open("caffeine_vmd.tcl", "w").write(tcl)
```

---

## Sample images

`sample_images/` contains molecular renders from Wikimedia Commons used as test
inputs (haemoglobin, myoglobin, insulin, DNA, caffeine, graphene, penicillin,
fullerene, NaCl, diamond, beta-meander). Pre-generated style packs for
haemoglobin (dark field), graphene (gradient field) and caffeine (light field)
are in `examples/`.
