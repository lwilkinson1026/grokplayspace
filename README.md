# grokplayspace

> A personal CAD + code playground built with Grok.

This repository is where I (with heavy assistance from Grok) explore parametric 3D modeling, generate real manufacturing files, and experiment with modern CAD pipelines.

## Current Project: Parametric Electric Motor (First "Step Part")

The initial deliverable is a complete set of **parametric STEP models** for a small electric motor, reverse-engineered from measurements and a photo.

### Parts Generated

| File                    | Description                              | Approx. Volume |
|-------------------------|------------------------------------------|----------------|
| `stator.step`           | Wound stator pack (annular ring)         | 98 162 mm³    |
| `rotor.step`            | 6-spoke star-shaped rotor end bell       | 47 911 mm³    |
| `mounting_flange.step`  | White 4-hole mounting plate (M5 on 30 mm PCD) | 13 113 mm³ |
| `motor_assembly.step`   | Colored assembly of all three parts      | —             |
| `motor_assembly.gltf`   | Web-viewable 3D assembly (with colors)   | —             |

All files are generated from the single source of truth: `generate_motor.py`.

### Quick Start

```bash
# 1. Clone
git clone https://github.com/lwilkinson1026/grokplayspace.git
cd grokplayspace

# 2. Install CadQuery (heavy but worth it)
python3 -m pip install cadquery

# 3. Generate everything (STEP + STL + GLTF)
python3 generate_motor.py

# 4. (Optional) Tweak dimensions on the fly
python3 generate_motor.py \
    --stator-od 92 \
    --rotor-thickness 13.5 \
    --bolt-circle 28 \
    --output-dir my_custom_motor
```

Generated files land in `outputs/` (git-ignored).

### CLI Options

```
python3 generate_motor.py --help
```

- `--output-dir`, `-o` : where to write files (default: `outputs`)
- `--formats` : comma list of `step,stl,gltf`
- Individual parameter overrides (all in mm):
  - `--stator-od`, `--stator-id`, `--stator-thickness`
  - `--rotor-od`, `--rotor-thickness`
  - `--flange-od`, `--flange-thickness`
  - `--bolt-circle`
  - `--shaft-dia`

### Viewing the Models

**Best experience (colored assembly):**
1. Open `outputs/motor_assembly.gltf` in any GLTF viewer:
   - https://gltf-viewer.donmccurdy.com/
   - https://3dviewer.net/
   - Blender, Godot, etc.

**Professional CAD work:**
- FreeCAD (free)
- Autodesk Fusion 360
- Onshape (import STEP)
- SolidWorks, CATIA, etc.

**3D printing / slicing:**
- Use the `.stl` files directly in PrusaSlicer, Bambu Studio, Cura, etc.

### How the Geometry Was Built

- Pure **CadQuery 2.x** (OpenCASCADE under the hood)
- No external meshes or manual modeling
- All features are fully parametric and editable in the source script
- The 6-spoke rotor uses radial slot cutters that are rotated into position
- The 4-hole flange uses the correct `polarArray` API
- Assembly uses CadQuery's `Assembly` + colors for rich exports

### Next Steps (Playspace Ideas)

- [ ] Add more motor parts (second endbell, internal fan, terminal block...)
- [ ] Create a simple web UI (FastAPI + three.js) so you can tweak sliders and download fresh STEP files
- [ ] Parameterized winding simulation or weight/cost calculator
- [ ] Export to Onshape / Fusion 360 via API
- [ ] Add real photos + measurement log from the original motor
- [ ] Turn this into a reusable "motor library" for future projects

### Tech Stack

- Python 3.9+
- [CadQuery](https://github.com/CadQuery/cadquery)
- Git + GitHub

---

*Built live with Grok in a single session. The entire generator was written, debugged, and documented here.*

If you're reading this on GitHub and want to suggest improvements or new playspace projects, open an issue or PR!
