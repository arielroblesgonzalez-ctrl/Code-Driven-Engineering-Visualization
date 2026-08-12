"""
Code-Driven Engineering Visualization
Phase 3: Blender scene builder (import + materials + camera + lights + animation)

Author: Ariel Robles
Workflow: FreeCAD (parts/*.stl) -> Blender (this script) -> render

HOW TO RUN
----------
1. Open Blender.
2. Switch the Layout/Scripting workspace tab to "Scripting" at the top.
3. Open this file (Open button in the text editor) or paste its contents.
4. Edit PARTS_DIR below to point at your exported "parts" folder.
5. Click the "Run Script" (play) button.

Re-running the script clears the scene and rebuilds it from scratch, so you
can tweak this file and re-run freely while iterating.
"""

import bpy
import os
import math

# ---------------------------------------------------------------------------
# 1. CONFIG
# ---------------------------------------------------------------------------
PARTS_DIR = "/home/engineer/cde_actuator_output/parts"  # <-- adjust to your path

# Maps FreeCAD object name -> material look
MATERIAL_MAP = {
    "Base": "steel_dark",
    "Rails": "steel_polished",
    "Carriage": "aluminum",
    "LeadScrew": "steel_polished",
    "ScrewSupports": "steel_dark",
    "Motor": "motor_housing",
    "MotorSupport": "steel_dark",
    "Brackets": "steel_dark",
}

ANIMATION = {
    "frame_start": 1,
    "frame_end": 120,
    "carriage_travel_mm": 250.0,   # matches [freecad.parameters].stroke
    "screw_rotations": 4.0,        # full turns over the animation
}


# ---------------------------------------------------------------------------
# 2. SCENE RESET
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block_type in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(block_type):
            if block.users == 0:
                block_type.remove(block)


# ---------------------------------------------------------------------------
# 3. IMPORT PARTS
# ---------------------------------------------------------------------------
def import_parts(parts_dir):
    """Imports every .stl in parts_dir as its own object, named after the file."""
    if not os.path.isdir(parts_dir):
        raise FileNotFoundError(
            f"PARTS_DIR not found: {parts_dir}\n"
            "Update PARTS_DIR at the top of this script to your export folder."
        )

    imported = {}
    for filename in sorted(os.listdir(parts_dir)):
        if not filename.lower().endswith(".stl"):
            continue
        part_name = os.path.splitext(filename)[0]
        filepath = os.path.join(parts_dir, filename)

        before = set(bpy.data.objects)
        try:
            bpy.ops.wm.stl_import(filepath=filepath)  # Blender 4.x+ native importer
        except AttributeError:
            bpy.ops.import_mesh.stl(filepath=filepath)  # fallback for older Blender
        after = set(bpy.data.objects)
        new_objs = list(after - before)

        if new_objs:
            obj = new_objs[0]
            obj.name = part_name
            # STL is in mm; FreeCAD units were mm too, so keep 1:1 scale.
            center_origin(obj)  # fixes rotation/translation pivot (see note below)
            imported[part_name] = obj
            print(f"[OK] Imported: {part_name}")
        else:
            print(f"[WARN] Import produced no object for: {filename}")

    return imported


def center_origin(obj):
    """
    STL import places the object origin at world (0,0,0), NOT at the part's
    own geometric center — the mesh vertices carry the real FreeCAD world
    position instead. Left uncorrected, this puts the rotation/translation
    pivot in the wrong place: the lead screw orbits around a distant point
    instead of spinning on its own axis, and any relative-motion animation
    (like the carriage sliding) gets offset by the part's absolute position.
    This recenters the origin to the part's own geometry so it becomes a
    correct local pivot, while keeping the part visually in the same place.
    """
    bpy.context.view_layer.objects.active = obj
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    obj.select_set(False)


# ---------------------------------------------------------------------------
# 4. MATERIALS
# ---------------------------------------------------------------------------
def make_material(name, base_color, metallic=0.9, roughness=0.35):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build_material_library():
    return {
        "steel_dark": make_material("steel_dark", (0.05, 0.05, 0.06), metallic=0.85, roughness=0.45),
        "steel_polished": make_material("steel_polished", (0.65, 0.66, 0.68), metallic=1.0, roughness=0.15),
        "aluminum": make_material("aluminum", (0.75, 0.77, 0.80), metallic=0.9, roughness=0.25),
        "motor_housing": make_material("motor_housing", (0.08, 0.08, 0.09), metallic=0.3, roughness=0.5),
    }


def assign_materials(objects, materials):
    for part_name, obj in objects.items():
        mat_key = MATERIAL_MAP.get(part_name)
        if mat_key and mat_key in materials:
            obj.data.materials.clear()
            obj.data.materials.append(materials[mat_key])
        else:
            print(f"[WARN] No material mapping for part: {part_name}")


# ---------------------------------------------------------------------------
# 5. CAMERA & LIGHTS
# ---------------------------------------------------------------------------
def build_camera(target_point=(200, 0, 40)):
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    bpy.context.collection.objects.link(cam_obj)

    cam_obj.location = (200, -550, 260)
    cam_data.lens = 50

    # Simple aim constraint so we don't hand-calculate rotation.
    constraint = cam_obj.constraints.new(type="TRACK_TO")
    empty = bpy.data.objects.new("CameraTarget", None)
    empty.location = target_point
    bpy.context.collection.objects.link(empty)
    constraint.target = empty
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"

    bpy.context.scene.camera = cam_obj
    return cam_obj


def build_lights():
    key = bpy.data.lights.new("KeyLight", type="AREA")
    key.energy = 3000
    key.size = 300
    key_obj = bpy.data.objects.new("KeyLight", key)
    key_obj.location = (150, -400, 400)
    bpy.context.collection.objects.link(key_obj)

    fill = bpy.data.lights.new("FillLight", type="AREA")
    fill.energy = 1200
    fill.size = 400
    fill_obj = bpy.data.objects.new("FillLight", fill)
    fill_obj.location = (-300, -200, 250)
    bpy.context.collection.objects.link(fill_obj)

    rim = bpy.data.lights.new("RimLight", type="AREA")
    rim.energy = 2000
    rim.size = 200
    rim_obj = bpy.data.objects.new("RimLight", rim)
    rim_obj.location = (300, 400, 200)
    bpy.context.collection.objects.link(rim_obj)

    return key_obj, fill_obj, rim_obj


# ---------------------------------------------------------------------------
# 6. ANIMATION
# ---------------------------------------------------------------------------
def animate_carriage(carriage_obj, travel_mm, frame_start, frame_end):
    """Keyframes the carriage sliding back and forth along X."""
    if carriage_obj is None:
        print("[WARN] No Carriage object found — skipping carriage animation.")
        return

    mid = (frame_start + frame_end) // 2
    start_x = carriage_obj.location.x

    carriage_obj.location.x = start_x
    carriage_obj.keyframe_insert(data_path="location", index=0, frame=frame_start)

    carriage_obj.location.x = start_x + travel_mm
    carriage_obj.keyframe_insert(data_path="location", index=0, frame=mid)

    carriage_obj.location.x = start_x
    carriage_obj.keyframe_insert(data_path="location", index=0, frame=frame_end)

    if carriage_obj.animation_data and carriage_obj.animation_data.action:
        for fcurve in carriage_obj.animation_data.action.fcurves:
            for kp in fcurve.keyframe_points:
                kp.interpolation = "SINE"


def animate_lead_screw(screw_obj, rotations, frame_start, frame_end):
    """Keyframes continuous rotation around the screw's own long (X) axis."""
    if screw_obj is None:
        print("[WARN] No LeadScrew object found — skipping screw rotation.")
        return

    screw_obj.rotation_mode = "XYZ"
    screw_obj.rotation_euler.x = 0
    screw_obj.keyframe_insert(data_path="rotation_euler", index=0, frame=frame_start)

    screw_obj.rotation_euler.x = rotations * 2 * math.pi
    screw_obj.keyframe_insert(data_path="rotation_euler", index=0, frame=frame_end)

    if screw_obj.animation_data and screw_obj.animation_data.action:
        for fcurve in screw_obj.animation_data.action.fcurves:
            for kp in fcurve.keyframe_points:
                kp.interpolation = "LINEAR"


# ---------------------------------------------------------------------------
# 7. MAIN
# ---------------------------------------------------------------------------
def build_scene():
    clear_scene()

    objects = import_parts(PARTS_DIR)
    materials = build_material_library()
    assign_materials(objects, materials)

    build_camera()
    build_lights()

    scene = bpy.context.scene
    scene.frame_start = ANIMATION["frame_start"]
    scene.frame_end = ANIMATION["frame_end"]

    animate_carriage(
        objects.get("Carriage"),
        ANIMATION["carriage_travel_mm"],
        ANIMATION["frame_start"],
        ANIMATION["frame_end"],
    )
    animate_lead_screw(
        objects.get("LeadScrew"),
        ANIMATION["screw_rotations"],
        ANIMATION["frame_start"],
        ANIMATION["frame_end"],
    )

    # Sensible default render settings — adjust before final export.
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.eevee.use_bloom = False if hasattr(scene, "eevee") else None

    print(f"[OK] Scene built with {len(objects)} parts.")
    print("Press Spacebar in the viewport (or the timeline play button) to preview the animation.")
    return objects


if __name__ == "__main__":
    build_scene()
