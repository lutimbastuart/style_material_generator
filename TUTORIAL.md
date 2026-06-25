# style_material_generator — Tutorial

A hands-on, step-by-step walkthrough. By the end you will have taken a reference
image, generated VMD / PyMOL / Chimera style packs from it, opened the preview,
and applied the styles to a real molecule in each program.

This is the *teaching* document. For the reference-style overview (every flag,
every mapping table) see [README.md](README.md).

---

## 0. What this tool actually does

You give it a picture. It looks at the picture — colours, highlights, how shiny
or matte things are, where the light is coming from, whether the background is
dark or light — and it writes ready-to-run scripts that make your molecule in
VMD / PyMOL / Chimera *look like that picture's style*.

```
   reference.png  ──►  [ CV analysis ]  ──►  8 named styles  ──►  *.tcl  (VMD)
                                                              ──►  *.py   (PyMOL)
                                                              ──►  *.py   (Chimera)
                                                              ──►  preview.html
```

No machine-learning model, no GPU, no internet. Just NumPy + Pillow + (optional)
scikit-learn.

---

## 1. Setup (one minute)

The tool needs `numpy`, `Pillow`, and ideally `scikit-learn`.

On this machine the `base` and `devops` conda environments already have all
three, so you can run it immediately:

```bash
cd /home/kyeswa/style_material_generator
conda run -n base python -m style_material_generator --version
```

If you ever set it up elsewhere:

```bash
pip install -r requirements.txt
# optionally make it a real command:
pip install -e .          # then: style-material-generator --help
```

> **Note on scikit-learn:** it is only used for the k-means palette step. If it
> is not installed, the tool silently falls back to a built-in NumPy k-means and
> still works (verified in the `drug` env, which has no scikit-learn).

Check the help:

```bash
conda run -n base python -m style_material_generator --help
```

---

## 2. Your first run

Let's analyse the haemoglobin render that ships in `sample_images/`.

```bash
conda run -n base python -m style_material_generator \
    --image sample_images/wm_1GZX_Haemoglobin.png \
    --output examples/haemoglobin \
    --preview \
    --validate
```

You'll see something like:

```
Image analysis summary
----------------------
  brightness   : 0.19
  contrast     : 0.19
  saturation   : 0.98
  roughness    : 0.30
  shininess    : 0.60
  specularity  : 0.00
  ...
  texture      : smooth
  background   : dark field  rgb(0, 0, 0)
  accent color : rgb(199, 1, 1)
  palette      : #6f0103, #02016f, #c70101, #0606cb, #f92c2b, #1f891f

  wrote examples/haemoglobin/wm_1GZX_Haemoglobin_vmd.tcl
  wrote examples/haemoglobin/wm_1GZX_Haemoglobin_pymol.py
  wrote examples/haemoglobin/wm_1GZX_Haemoglobin_chimera.py
  wrote examples/haemoglobin/preview.html

Validation report
-----------------
  [PASS] wm_1GZX_Haemoglobin_vmd.tcl   OK (195 lines, braces/brackets balanced)
  [PASS] wm_1GZX_Haemoglobin_pymol.py  OK (ast.parse clean, 370 lines)
  [PASS] wm_1GZX_Haemoglobin_chimera.py OK (ast.parse clean, 420 lines)
  result: ALL PASSED
```

That's it — four files written, all three scripts syntax-checked.

### What just happened, line by line

| You typed              | What it did |
|------------------------|-------------|
| `--image ...Haemo.png` | The picture to learn the style from. |
| `--output examples/haemoglobin` | Where to write the four files (folder auto-created). |
| `--preview`            | Also write `preview.html`. |
| `--validate`           | Syntax-check every generated script and print the PASS/FAIL report. |

---

## 3. Look at the preview first

Before touching VMD/PyMOL/Chimera, open the preview to *see* what the tool
extracted:

```bash
xdg-open examples/haemoglobin/preview.html      # or just double-click it
```

You get three sections:

1. **Dominant palette** — the colours it pulled out, with hex codes and how much
   of the image each one covers.
2. **Material & lighting analysis** — bars for brightness / contrast / shininess
   / specularity / metallic / ambient / diffuse / specular, plus a little lit
   sphere showing the **estimated light direction** (the dashed yellow line).
3. **Style presets** — a card for each of the eight named styles, drawn with its
   own colours and material feel so you can eyeball which one you want.

Use this page to decide which preset to apply in step 5.

---

## 4. The eight styles you now have

Every run produces these. They are the same eight names in all three programs:

| Preset             | Use it when you want… |
|--------------------|------------------------|
| `Photorealistic`   | …to match the reference image as closely as possible. |
| `Schematic`        | …a clean, evenly-lit figure for a paper. |
| `Neon`             | …glowing saturated colours on a black background (talks/posters). |
| `Matte`            | …a flat, clay-like, no-shine look. |
| `Metallic`         | …sharp shiny highlights and reflections. |
| `Watercolor`       | …soft pastel tones with a little transparency. |
| `Toon`             | …cartoon cel-shading with bold outlines. |
| `Crystallographic` | …glass-like transparent surfaces. |

Each one is also expanded for **every drawing method** — surface, transparent
surface, mesh, dots, gaussian surface, new cartoon, ribbon, stick,
ball-and-stick, VDW spheres, lines, licorice.

---

## 5. Applying the styles in each program

### VMD

1. Open VMD and load a molecule (`File ▸ New Molecule…`, e.g. a PDB).
2. Open the Tk console: **Extensions ▸ Tk Console**.
3. Source the script (use the real path):

   ```tcl
   source examples/haemoglobin/wm_1GZX_Haemoglobin_vmd.tcl
   ```

This sets the background and lighting, creates one **material** per preset
(`Photorealistic`, `Neon`, `Metallic`, …), maps the palette onto editable colour
IDs, and prints ready-to-use representation blocks.

To apply a style to the current representation, in the **Graphics ▸
Representations** window pick the **Material** dropdown and choose e.g. `Neon`.
Or from the console:

```tcl
mol modmaterial 0 top Metallic
mol modstyle    0 top VDW
```

### PyMOL

1. Open PyMOL and `fetch 1gzx` (or load your own structure).
2. Run the script from the PyMOL command line:

   ```python
   run examples/haemoglobin/wm_1GZX_Haemoglobin_pymol.py
   ```

   On load it auto-applies `Photorealistic`. Switch styles by calling any
   `apply_*` function:

   ```python
   apply_Neon()
   apply_Metallic()
   apply_Crystallographic()
   ```

3. Optionally set a representation with the helper functions:

   ```python
   set_method_sphere_vdw()          # space-filling spheres
   set_method_transparent_surface() # glassy surface
   ray                              # render it
   ```

### UCSF Chimera

1. Open Chimera and load a structure (`open 1gzx`).
2. Run the script — easiest from the command line tool (**Tools ▸ General ▸
   Command Line**) or the Python shell:

   ```python
   execfile("examples/haemoglobin/wm_1GZX_Haemoglobin_chimera.py")
   apply_Photorealistic()
   set_method_transparent_surface()
   ```

   Or non-interactively:

   ```bash
   chimera --script examples/haemoglobin/wm_1GZX_Haemoglobin_chimera.py
   ```

The Chimera script is written in Python-2/3-compatible syntax and drives Chimera
through `runCommand`. Off Chimera it just prints the commands, which is why
`--validate` can check it without Chimera installed.

---

## 6. Customising your run

### Name your styles

By default the material names come from the image filename. Override it:

```bash
conda run -n base python -m style_material_generator \
    --image my_render.png --output out --style-name HemeGlow
```

Now the VMD materials are `HemeGlow … ` and the files are `HemeGlow_vmd.tcl` etc.

### Pick only some tools

```bash
--tools pymol            # just PyMOL
--tools vmd,chimera      # VMD + Chimera, skip PyMOL
--tools all              # default
```

### More or fewer palette colours

```bash
--colors 4               # extract 4 dominant colours
--colors 10              # extract 10
```

### Skip validation / preview

Just omit `--validate` / `--preview`. They're opt-in.

---

## 7. Try the other sample images

`sample_images/` has a spread of styles to experiment with:

```bash
# light background, ball-and-stick
conda run -n base python -m style_material_generator \
  --image sample_images/wm_Caffeine-3D-balls.png --output examples/caffeine --preview

# greyscale lattice -> detected as metallic / crystalline
conda run -n base python -m style_material_generator \
  --image sample_images/wm_Graphene_xyz.jpg --output examples/graphene --preview

# DNA, myoglobin, insulin, penicillin, fullerene, NaCl, diamond, beta-meander ...
ls sample_images/
```

Compare their `preview.html` files — notice how the palette, texture label, and
background classification change with each image.

---

## 8. Using it from Python instead of the CLI

Everything the CLI does is available as a small API:

```python
from style_material_generator import analyze_image, build_presets
from style_material_generator.generators import vmd, pymol, chimera

# 1. analyse
a = analyze_image("sample_images/wm_Caffeine-3D-balls.png", n_colors=6)
print(a.summary())            # the same block the CLI prints
print(a.palette, a.texture, a.light_direction)

# 2. build the eight presets
presets = build_presets(a)
print(list(presets))          # ['Photorealistic', 'Schematic', 'Neon', ...]
m = presets["Metallic"]
print(m.specular, m.shininess, m.opacity, m.color)

# 3. generate scripts as strings
open("caffeine_vmd.tcl",     "w").write(vmd.generate(a, presets, "caffeine"))
open("caffeine_pymol.py",    "w").write(pymol.generate(a, presets, "caffeine"))
open("caffeine_chimera.py",  "w").write(chimera.generate(a, presets, "caffeine"))
```

`ImageAnalysis` and `Material` are plain dataclasses — inspect or tweak any
field before generating.

---

## 9. Validating scripts on their own

You don't have to regenerate to re-check files:

```python
from style_material_generator.validate import validate_paths
validate_paths([
    "examples/haemoglobin/wm_1GZX_Haemoglobin_vmd.tcl",
    "examples/haemoglobin/wm_1GZX_Haemoglobin_pymol.py",
])
```

- `.py` files are checked with `ast.parse` (catches any Python syntax error,
  fully offline — PyMOL/Chimera are never imported).
- `.tcl` files get a structural check: brace/bracket balance plus argument-count
  sanity for `material change` and `mol representation`.

---

## 10. Troubleshooting

| Symptom | Fix |
|---------|-----|
| `ModuleNotFoundError: No module named 'sklearn'` | It still works (NumPy fallback). To silence it, `pip install scikit-learn` or run in the `base`/`devops` env. |
| `Image not found: ...` | Check the `--image` path; it must be a real file. |
| Colours look almost black / washed out | The reference image's subject genuinely is dark/desaturated — try a brighter reference, or use the `Schematic`/`Neon` preset instead of `Photorealistic`. |
| VMD: "material already exists" | You sourced the script twice in one session; restart VMD or ignore — `material add` is harmless on re-run. |
| Chimera: commands print but nothing changes | You're running it **outside** Chimera (the fallback just prints). Run it from within Chimera. |
| Want it on `/mnt/Disk_2` | That disk is currently mounted **read-only**. Remount first: `sudo mount -o remount,rw /mnt/Disk_2`, then copy the folder there. |

---

## 11. Recap

You now know how to:

- run the analyser on any image and read its summary,
- open and interpret `preview.html`,
- generate and **validate** VMD / PyMOL / Chimera scripts,
- apply the eight styles inside each program,
- customise names, tool selection, and palette size,
- and call the same pipeline from Python.

Next: point it at *your own* favourite molecular render and build a house style
you can reuse across every figure. Happy rendering.
