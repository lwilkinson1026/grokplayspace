#!/usr/bin/env python3
"""
Grok Playspace - Parametric Electric Motor CAD Generator
========================================================

Generates STEP (and STL/GLTF) files for a small electric motor using CadQuery.

This is the first "step part" in the grokplayspace repo:
- Stator (wound ring)
- Rotor end bell (6-spoke star shape)
- Mounting flange (white 4-hole plate)
- Colored assembly for visualization

Usage:
    python generate_motor.py
    python generate_motor.py --help
    python generate_motor.py --stator-od 92 --rotor-thickness 14 --output-dir ./my_motor

Requirements:
    pip install cadquery

Then open the .step files in FreeCAD, Fusion 360, Onshape, SolidWorks, or
view the .gltf in any modern web GLTF viewer or the official three.js viewer.

All dimensions in millimeters.
"""

import argparse
import os
from dataclasses import dataclass, asdict
from typing import Optional

import cadquery as cq
from cadquery import exporters


# ====================== DEFAULT PARAMETERS ======================
# Tweak these or override via CLI. All units = mm.

@dataclass
class MotorParams:
    # Overall motor envelope (reference)
    motor_od: float = 93.0
    motor_thickness: float = 35.0

    # Mounting flange (white plate with 4x holes)
    bolt_circle_dia: float = 30.0
    bolt_size: float = 5.0          # M5
    num_bolts: int = 4
    flange_thickness: float = 6.0
    flange_od: float = 55.0

    # Stator (the wound electromagnetic part)
    stator_od: float = 90.0
    stator_id: float = 48.0
    stator_thickness: float = 22.0

    # Rotor end bell (the black rotating star/spoke part)
    rotor_od: float = 88.0
    rotor_thickness: float = 12.0
    rotor_hub_dia: float = 35.0

    # Shaft (simplified cylinder)
    shaft_dia: float = 12.0
    shaft_length: float = 25.0


# ====================== PART BUILDERS ======================

def make_stator(p: MotorParams) -> cq.Workplane:
    """Stator pack - simplified as a thick annular cylinder with a locating groove."""
    r_o, r_i, t = p.stator_od / 2, p.stator_id / 2, p.stator_thickness

    s = (
        cq.Workplane("XY")
        .circle(r_o)
        .extrude(t)
        .faces(">Z")
        .workplane()
        .circle(r_i)
        .cutThruAll()
    )

    # Shallow annular groove near the outer diameter (winding pack / locating ring)
    s = (
        s.faces(">Z")
        .workplane()
        .circle(r_o - 3.5)
        .circle(r_o - 7.5)
        .cutBlind(-2.0)
    )
    return s


def make_rotor(p: MotorParams) -> cq.Workplane:
    """6-spoke star-shaped rotor end bell with raised hub and shaft hole."""
    r_o, r_h, t = p.rotor_od / 2, p.rotor_hub_dia / 2, p.rotor_thickness

    # Main disk
    r = cq.Workplane("XY").circle(r_o).extrude(t)

    # Central raised hub boss
    boss = cq.Workplane("XY").circle(r_h + 7).extrude(t * 0.60)
    r = r.union(boss)

    # Full-length shaft bore
    r = r.cut(cq.Workplane("XY").circle(p.shaft_dia / 2).extrude(t * 2.5))

    # Six radial ventilation slots / spokes (the "star" look)
    slot_w = 12.0
    for i in range(6):
        angle = i * 60.0
        cutter = (
            cq.Workplane("XY")
            .moveTo(r_h + 1.5, -slot_w / 2)
            .lineTo(r_o - 2.5, -slot_w * 0.72)
            .lineTo(r_o - 2.5, slot_w * 0.72)
            .lineTo(r_h + 1.5, slot_w / 2)
            .close()
            .extrude(t + 4)
            .rotate((0, 0, 0), (0, 0, 1), angle)
        )
        r = r.cut(cutter)

    return r


def make_mounting_flange(p: MotorParams) -> cq.Workplane:
    """Mounting flange / end plate with 4x M5 holes on a 30 mm bolt circle."""
    r_o = p.flange_od / 2
    r_cl = p.shaft_dia / 2 + 2.0
    t = p.flange_thickness

    f = cq.Workplane("XY").circle(r_o).extrude(t)

    # Large central clearance hole
    f = f.cut(cq.Workplane("XY").circle(r_cl).extrude(t + 2))

    # 4x mounting holes via polarArray (the key measured feature)
    f = (
        f.faces(">Z")
        .workplane()
        .polarArray(p.bolt_circle_dia / 2, 0, 360, p.num_bolts)
        .circle(p.bolt_size / 2 + 0.15)
        .cutThruAll()
    )

    # Small raised pilot/bearing boss in the center
    f = f.faces(">Z").workplane().circle(r_cl + 5).extrude(1.8)
    f = f.cut(cq.Workplane("XY").circle(r_cl).extrude(t + 4))

    return f


def make_colored_assembly(p: MotorParams) -> cq.Assembly:
    """Position the three parts roughly as assembled and assign nice colors."""
    stator = make_stator(p).translate((0, 0, 7))
    rotor = make_rotor(p).translate((0, 0, 29))
    flange = make_mounting_flange(p)

    assy = cq.Assembly()
    assy.add(stator, name="stator", color=cq.Color(0.55, 0.58, 0.62))
    assy.add(rotor, name="rotor_endbell", color=cq.Color(0.12, 0.12, 0.14))
    assy.add(flange, name="mounting_flange", color=cq.Color(0.92, 0.93, 0.88))
    return assy


# ====================== EXPORT HELPERS ======================

def export_all(p: MotorParams, out_dir: str, formats: list[str]) -> None:
    os.makedirs(out_dir, exist_ok=True)

    stator = make_stator(p)
    rotor = make_rotor(p)
    flange = make_mounting_flange(p)
    assy = make_colored_assembly(p)

    print("\n=== Geometry Validation ===")
    for name, obj in [("stator", stator), ("rotor", rotor), ("flange", flange)]:
        vol = obj.val().Volume()
        print(f"  {name:15s} : {vol:8.1f} mm³")

    print(f"\nExporting to: {out_dir}")

    # Individual parts
    if "step" in formats:
        exporters.export(stator, os.path.join(out_dir, "stator.step"))
        exporters.export(rotor, os.path.join(out_dir, "rotor.step"))
        exporters.export(flange, os.path.join(out_dir, "mounting_flange.step"))
        print("  ✓ STEP files written")

    if "stl" in formats:
        exporters.export(stator, os.path.join(out_dir, "stator.stl"))
        exporters.export(rotor, os.path.join(out_dir, "rotor.stl"))
        exporters.export(flange, os.path.join(out_dir, "mounting_flange.stl"))
        print("  ✓ STL files written")

    # Assembly (the coolest deliverable)
    if "step" in formats:
        exporters.assembly.exportAssembly(assy, os.path.join(out_dir, "motor_assembly.step"))
        print("  ✓ motor_assembly.step (colored)")

    if "gltf" in formats:
        exporters.assembly.exportGLTF(assy, os.path.join(out_dir, "motor_assembly.gltf"))
        print("  ✓ motor_assembly.gltf + .bin (web-ready 3D)")

    print("\nDone! Open the STEP files in any CAD program.")
    print("For quick 3D viewing of the colored assembly, drag motor_assembly.gltf")
    print("into https://gltf-viewer.donmccurdy.com/ or https://3dviewer.net/")


# ====================== CLI ======================

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Generate parametric STEP/STL/GLTF models of the electric motor parts.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--output-dir", "-o", default="outputs", help="Directory for generated files")
    p.add_argument(
        "--formats",
        default="step,stl,gltf",
        help="Comma-separated list of formats to export (step,stl,gltf)",
    )

    # Parameter overrides (only the ones people most often want to tweak)
    g = p.add_argument_group("parameter overrides (mm)")
    g.add_argument("--stator-od", type=float, help="Stator outer diameter")
    g.add_argument("--stator-id", type=float, help="Stator inner bore diameter")
    g.add_argument("--stator-thickness", type=float, help="Stator axial thickness")
    g.add_argument("--rotor-od", type=float, help="Rotor outer diameter")
    g.add_argument("--rotor-thickness", type=float, help="Rotor disk thickness")
    g.add_argument("--flange-od", type=float, help="Mounting flange outer diameter")
    g.add_argument("--flange-thickness", type=float, help="Mounting flange thickness")
    g.add_argument("--bolt-circle", type=float, help="Bolt circle diameter for the 4 holes")
    g.add_argument("--shaft-dia", type=float, help="Shaft / bore diameter")

    return p.parse_args()


def main() -> None:
    args = parse_args()

    params = MotorParams()

    # Apply any CLI overrides
    if args.stator_od is not None:
        params.stator_od = args.stator_od
    if args.stator_id is not None:
        params.stator_id = args.stator_id
    if args.stator_thickness is not None:
        params.stator_thickness = args.stator_thickness
    if args.rotor_od is not None:
        params.rotor_od = args.rotor_od
    if args.rotor_thickness is not None:
        params.rotor_thickness = args.rotor_thickness
    if args.flange_od is not None:
        params.flange_od = args.flange_od
    if args.flange_thickness is not None:
        params.flange_thickness = args.flange_thickness
    if args.bolt_circle is not None:
        params.bolt_circle_dia = args.bolt_circle
    if args.shaft_dia is not None:
        params.shaft_dia = args.shaft_dia

    formats = [f.strip().lower() for f in args.formats.split(",") if f.strip()]

    export_all(params, args.output_dir, formats)


if __name__ == "__main__":
    main()
