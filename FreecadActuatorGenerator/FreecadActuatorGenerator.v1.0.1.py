"""
Code-Driven Engineering Visualization
Phase 1: Parametric linear actuator generator (FreeCAD)

Author: Ariel Robles
Workflow: Python -> FreeCAD -> STEP/mesh export -> Blender

HOW TO RUN
----------
Option A (inside FreeCAD GUI):
    1. Open FreeCAD.
    2. View > Panels > Python console.
    3. exec(open("freecad_actuator_generator.py").read())

Option B (headless, from terminal):
    freecadcmd freecad_actuator_generator.py
    (or FreeCADCmd.exe on Windows)

Changing any value in PARAMS and re-running regenerates the full model —
this is the "parametric" requirement from the project spec.
"""

import FreeCAD as App
import Part
import os

# ---------------------------------------------------------------------------
# 1. PARAMETERS  (mirrors [freecad.parameters] in the project config)
# ---------------------------------------------------------------------------
PARAMS = {
    # Core dimensions from project TOML
    "rail_length": 400.0,
    "carriage_width": 80.0,
    "screw_length": 350.0,
    "stroke": 250.0,

    # Derived / supporting dimensions
    "base_height": 15.0,
    "base_margin": 40.0,       # extra base length/width beyond rail
    "rail_height": 10.0,
    "rail_width": 12.0,
    "rail_gap": 60.0,          # distance between the two parallel rails

    "carriage_length": 70.0,
    "carriage_height": 30.0,
    "carriage_position": 0.35,  # 0.0-1.0 fraction along the stroke (for the static "hero" pose)

    "screw_diameter": 10.0,
    "screw_support_diameter": 18.0,
    "screw_support_height": 25.0,

    "motor_diameter": 42.0,
    "motor_length": 60.0,
    "motor_mount_size": 60.0,
    "motor_mount_thickness": 8.0,

    "bracket_size": 20.0,
    "bracket_height": 25.0,
    "bracket_thickness": 6.0,
}

OUTPUT_DIR = os.path.join(os.path.expanduser("~"), "cde_actuator_output")
DOC_NAME = "LinearActuator"


# ---------------------------------------------------------------------------
# 2. COMPONENT BUILDERS  (each returns a Part.Shape, positioned in world space)
# ---------------------------------------------------------------------------

def create_base(p):
    """Flat mounting plate the whole mechanism sits on."""
    length = p["rail_length"] + p["base_margin"]
    width = p["rail_gap"] + p["base_margin"]
    box = Part.makeBox(length, width, p["base_height"])
    box.translate(App.Vector(-p["base_margin"] / 2, -width / 2, 0))
    return box


def create_rails(p):
    """Two parallel linear guide rails on top of the base."""
    z = p["base_height"]
    rail_a = Part.makeBox(p["rail_length"], p["rail_width"], p["rail_height"])
    rail_a.translate(App.Vector(0, p["rail_gap"] / 2 - p["rail_width"] / 2, z))

    rail_b = Part.makeBox(p["rail_length"], p["rail_width"], p["rail_height"])
    rail_b.translate(App.Vector(0, -p["rail_gap"] / 2 - p["rail_width"] / 2, z))

    return rail_a.fuse(rail_b)


def create_carriage(p, position_fraction=None):
    """
    Carriage block that rides the rails.
    position_fraction (0-1) lets Blender/animation code move it later;
    here it just sets the static pose used for the hero CAD view.
    """
    if position_fraction is None:
        position_fraction = p["carriage_position"]

    z = p["base_height"] + p["rail_height"]
    x_travel = p["rail_length"] - p["carriage_length"]
    x = x_travel * position_fraction

    width = p["rail_gap"] + p["rail_width"] * 2
    box = Part.makeBox(p["carriage_length"], width, p["carriage_height"])
    box.translate(App.Vector(x, -width / 2, z))
    return box, x  # return x so the lead screw nut / labels can reference it


def create_lead_screw(p):
    """Threaded rod represented as a plain cylinder (thread profile can be
    added later with Part.makeHelix + sweep if higher fidelity is needed)."""
    z = p["base_height"] + p["rail_height"] / 2
    cyl = Part.makeCylinder(p["screw_diameter"] / 2, p["screw_length"],
                             App.Vector(0, 0, z), App.Vector(1, 0, 0))
    return cyl


def create_screw_supports(p):
    """Bearing blocks at each end of the lead screw."""
    z = p["base_height"]
    d = p["screw_support_diameter"]
    h = p["screw_support_height"]

    near = Part.makeCylinder(d / 2, h, App.Vector(0, 0, z), App.Vector(0, 0, 1))
    far = Part.makeCylinder(d / 2, h,
                             App.Vector(p["screw_length"], 0, z), App.Vector(0, 0, 1))
    return near.fuse(far)


def create_motor(p):
    """Stepper/servo motor body mounted at the tail end of the screw."""
    z = p["base_height"] + p["rail_height"] / 2
    x = p["screw_length"] + p["motor_mount_thickness"]
    motor = Part.makeCylinder(p["motor_diameter"] / 2, p["motor_length"],
                               App.Vector(x, 0, z), App.Vector(1, 0, 0))
    return motor


def create_motor_support(p):
    """Bracket plate the motor bolts onto, anchored to the base."""
    x = p["screw_length"]
    size = p["motor_mount_size"]
    thick = p["motor_mount_thickness"]
    plate = Part.makeBox(thick, size, size)
    plate.translate(App.Vector(x, -size / 2, p["base_height"]))
    return plate


def create_end_brackets(p):
    """Small mechanical brackets fixing the rails to the base at both ends."""
    s = p["bracket_size"]
    h = p["bracket_height"]
    t = p["bracket_thickness"]
    z = p["base_height"]
    width = p["rail_gap"] + p["rail_width"] * 2

    def bracket_pair(x):
        b1 = Part.makeBox(t, s, h)
        b1.translate(App.Vector(x, width / 2 - s, z))
        b2 = Part.makeBox(t, s, h)
        b2.translate(App.Vector(x, -width / 2, z))
        return b1.fuse(b2)

    start = bracket_pair(-t / 2)
    end = bracket_pair(p["rail_length"] - t / 2)
    return start.fuse(end)


# ---------------------------------------------------------------------------
# 3. ASSEMBLY
# ---------------------------------------------------------------------------

def build_actuator(params=None, carriage_position=None):
    """
    Builds the full mechanism in a fresh FreeCAD document and returns it.
    Call this again with a modified `params` dict (or a different
    carriage_position) to regenerate the model with new dimensions —
    this is the parametric regeneration required by the project spec.
    """
    p = dict(PARAMS)
    if params:
        p.update(params)

    if App.ActiveDocument and App.ActiveDocument.Name == DOC_NAME:
        App.closeDocument(DOC_NAME)
    doc = App.newDocument(DOC_NAME)

    parts = {
        "Base": create_base(p),
        "Rails": create_rails(p),
        "LeadScrew": create_lead_screw(p),
        "ScrewSupports": create_screw_supports(p),
        "Motor": create_motor(p),
        "MotorSupport": create_motor_support(p),
        "Brackets": create_end_brackets(p),
    }
    carriage_shape, carriage_x = create_carriage(p, carriage_position)
    parts["Carriage"] = carriage_shape

    objects = {}
    for name, shape in parts.items():
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shape
        objects[name] = obj

    doc.recompute()
    return doc, objects, p, carriage_x


# ---------------------------------------------------------------------------
# 4. EXPORT  (feeds phase 2/3: geometry hand-off to Blender)
# ---------------------------------------------------------------------------

def export_model(doc, objects, output_dir=OUTPUT_DIR):
    os.makedirs(output_dir, exist_ok=True)
    obj_list = list(objects.values())

    step_path = os.path.join(output_dir, "linear_actuator.step")
    Part.export(obj_list, step_path)

    # Mesh export (STL) is usually the easiest clean path into Blender.
    import Mesh
    mesh_path = os.path.join(output_dir, "linear_actuator.stl")
    Mesh.export(obj_list, mesh_path)

    print(f"[OK] STEP exported: {step_path}")
    print(f"[OK] STL  exported: {mesh_path}")
    return step_path, mesh_path


def export_parts_separately(objects, output_dir=OUTPUT_DIR):
    """
    Exports each named component to its own STL file, preserving its
    absolute world position. This is what Blender needs so the carriage
    and lead screw can be animated as independent objects instead of
    being fused into one static mesh blob.
    """
    import Mesh
    parts_dir = os.path.join(output_dir, "parts")
    os.makedirs(parts_dir, exist_ok=True)

    exported = []
    for name, obj in objects.items():
        part_path = os.path.join(parts_dir, f"{name}.stl")
        Mesh.export([obj], part_path)
        exported.append(part_path)
        print(f"[OK] Part exported: {part_path}")

    return parts_dir, exported


# ---------------------------------------------------------------------------
# 5. RUN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    document, parts, used_params, carriage_x = build_actuator()
    print(f"Carriage center X position: {carriage_x:.1f} mm "
          f"(stroke range: 0 - {used_params['rail_length'] - used_params['carriage_length']:.1f} mm)")
    export_model(document, parts)
    export_parts_separately(parts)
    print("Model generated. Re-run with build_actuator(params={...}) to regenerate with new dimensions.")