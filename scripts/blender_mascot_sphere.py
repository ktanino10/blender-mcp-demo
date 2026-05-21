"""E002 — Blender side: build a *generic* spherical mascot mock-up.

This script is intentionally character-agnostic. It builds:
- a smooth UV sphere as the main body (green Principled BSDF),
- a thin equator torus as the parting-line hint,
- upper / lower meridian guide lines using Bezier curves with `bevel_depth`
  (more reliable than the Skin modifier, which silently disappears unless
  a root vertex is marked),
- a 3-light setup (Key / Fill / Rim),
- a camera parented to an Empty pivot with a TRACK_TO constraint, plus a
  120-frame 360° rotation animation so the viewport orbits the mock-up.

Face features (eyes, mouth) are deliberately omitted — add your own when
you adapt this to your own original mascot.

Run from inside Blender (Text Editor → Run, or via blender-mcp's
`execute_code`). Also works from the command line:

    /Applications/Blender.app/Contents/MacOS/Blender \
        --python scripts/blender_mascot_sphere.py
"""

from __future__ import annotations

import math

import bpy


# ----- tunables -------------------------------------------------------------
BODY_RADIUS = 1.0
BODY_CENTER = (0.0, 0.0, 1.0)
BODY_COLOR = (0.55, 0.95, 0.45, 1.0)          # lime green
LINE_COLOR = (0.08, 0.20, 0.08, 1.0)          # dark green
PANEL_COUNT = 6                                # meridian guide lines per hemi
LINE_THICKNESS = 0.025                         # bevel_depth for meridians
EQUATOR_MINOR = 0.025
ORBIT_FRAMES = 120
# ---------------------------------------------------------------------------


def clear_meshes_and_empties() -> None:
    for obj in list(bpy.data.objects):
        if obj.type in {"MESH", "EMPTY", "CURVE"}:
            bpy.data.objects.remove(obj, do_unlink=True)


def ensure_world(color=(0.05, 0.06, 0.08, 1.0)) -> None:
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = color
        bg.inputs[1].default_value = 1.0


def set_engine_and_viewport() -> None:
    # Blender 5.x ships EEVEE as 'BLENDER_EEVEE' (not 'BLENDER_EEVEE_NEXT').
    bpy.context.scene.render.engine = "BLENDER_EEVEE"
    for area in bpy.context.screen.areas:
        if area.type != "VIEW_3D":
            continue
        for space in area.spaces:
            if space.type == "VIEW_3D":
                space.shading.type = "MATERIAL"
                space.shading.use_scene_lights = True
                space.shading.use_scene_world = True
                for region in area.regions:
                    if region.type == "WINDOW":
                        with bpy.context.temp_override(area=area, region=region):
                            bpy.ops.view3d.view_camera()
                        break


def make_principled_material(name: str, base_color, roughness: float = 0.4):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build_body() -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=64, ring_count=32,
        radius=BODY_RADIUS, location=BODY_CENTER,
    )
    body = bpy.context.active_object
    body.name = "Mascot_Body"
    bpy.ops.object.shade_smooth()
    body.data.materials.append(make_principled_material(
        "Mascot_Body_Green", BODY_COLOR, roughness=0.35))
    return body


def build_equator() -> bpy.types.Object:
    bpy.ops.mesh.primitive_torus_add(
        location=BODY_CENTER, rotation=(0, 0, 0),
        major_radius=BODY_RADIUS + 0.005,
        minor_radius=EQUATOR_MINOR,
        major_segments=96, minor_segments=8,
    )
    eq = bpy.context.active_object
    eq.name = "Mascot_EquatorLine"
    bpy.ops.object.shade_smooth()
    eq.data.materials.append(make_principled_material(
        "Mascot_LineDark", LINE_COLOR, roughness=0.5))
    return eq


def build_meridians(name: str, hemisphere: str) -> bpy.types.Object:
    """Build N meridian guide lines on the given hemisphere ('top' or 'bottom').

    Uses a Bezier (POLY) curve with `bevel_depth` rather than the Skin
    modifier, because Skin silently produces zero geometry unless a root
    vertex is explicitly marked.
    """
    assert hemisphere in {"top", "bottom"}
    sign = 1 if hemisphere == "top" else -1
    N = 48
    R = BODY_RADIUS + 0.005

    curve_data = bpy.data.curves.new(name + "_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = LINE_THICKNESS
    curve_data.bevel_resolution = 4
    curve_data.resolution_u = 6

    for i in range(PANEL_COUNT):
        az = 2 * math.pi * i / PANEL_COUNT
        spline = curve_data.splines.new("POLY")
        spline.points.add(N)                   # default has 1 point
        for k in range(N + 1):
            t = k / N
            theta = sign * (math.pi / 2) * t
            x = R * math.cos(theta) * math.cos(az)
            y = R * math.cos(theta) * math.sin(az)
            z = BODY_CENTER[2] + R * math.sin(theta)
            spline.points[k].co = (x, y, z, 1.0)

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_principled_material(
        "Mascot_LineDark", LINE_COLOR, roughness=0.5))
    return obj


def setup_lights() -> None:
    targets = [
        ("Key",  (3, -3, 4), 800),
        ("Fill", (-3, -2, 2), 300),
        ("Rim",  (0, 3, 3), 400),
    ]
    for name, loc, energy in targets:
        existing = bpy.data.objects.get(f"Mascot_{name}")
        if existing:
            bpy.data.objects.remove(existing, do_unlink=True)
        bpy.ops.object.light_add(type="AREA", location=loc)
        light = bpy.context.active_object
        light.name = f"Mascot_{name}"
        light.data.energy = energy
        light.data.size = 2.0


def setup_camera_orbit() -> None:
    scene = bpy.context.scene
    cam = bpy.data.objects.get("Camera")
    if cam is None:
        bpy.ops.object.camera_add(location=(0, -4.5, 2.0))
        cam = bpy.context.active_object
    else:
        cam.location = (0, -4.5, 2.0)
    scene.camera = cam

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=BODY_CENTER)
    pivot = bpy.context.active_object
    pivot.name = "Mascot_CamPivot"

    cam.parent = pivot
    cam.matrix_parent_inverse = pivot.matrix_world.inverted()

    for c in list(cam.constraints):
        cam.constraints.remove(c)
    trk = cam.constraints.new("TRACK_TO")
    trk.target = pivot
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    scene.frame_start = 1
    scene.frame_end = ORBIT_FRAMES
    scene.render.fps = 24
    pivot.rotation_euler = (0, 0, 0)
    pivot.keyframe_insert(data_path="rotation_euler", frame=1)
    pivot.rotation_euler = (0, 0, math.radians(360))
    pivot.keyframe_insert(data_path="rotation_euler", frame=ORBIT_FRAMES)

    # Force linear interpolation. The action API differs across Blender
    # versions (4.x exposes `Action.fcurves` directly; 5.x routes them
    # through layered actions). Both code paths are wrapped defensively.
    try:
        act = pivot.animation_data.action
        fcs = []
        if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])) > 0:
            fcs = list(act.fcurves)
        elif hasattr(act, "layers"):
            for layer in act.layers:
                for strip in layer.strips:
                    cb = strip.channelbag(act.slots[0]) if act.slots else None
                    if cb:
                        fcs.extend(cb.fcurves)
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    except Exception as exc:
        print(f"[mascot_sphere] linear interp skipped: {exc}")

    scene.frame_set(1)


def main() -> None:
    clear_meshes_and_empties()
    ensure_world()
    set_engine_and_viewport()
    build_body()
    build_equator()
    build_meridians("Mascot_TopMeridians", "top")
    build_meridians("Mascot_BottomMeridians", "bottom")
    setup_lights()
    setup_camera_orbit()
    print("[mascot_sphere] build complete — press space in viewport to orbit.")


if __name__ == "__main__":
    main()
