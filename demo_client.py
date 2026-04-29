"""Demo client: connect to the BlenderMCP socket on port 9876 and run a small scene."""
import json
import socket
import time
import sys

HOST, PORT = "127.0.0.1", 9876


def send(cmd_type: str, params: dict | None = None, timeout: float = 30.0) -> dict:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect((HOST, PORT))
    payload = json.dumps({"type": cmd_type, "params": params or {}}).encode()
    s.sendall(payload)

    chunks = []
    s.settimeout(timeout)
    while True:
        try:
            data = s.recv(8192)
        except socket.timeout:
            break
        if not data:
            break
        chunks.append(data)
        # Try to decode early — addon sends one JSON response then closes
        try:
            return json.loads(b"".join(chunks).decode())
        except json.JSONDecodeError:
            continue
    s.close()
    return json.loads(b"".join(chunks).decode())


def run_code(code: str) -> dict:
    print(f"\n>>> execute_code:\n{code}")
    res = send("execute_code", {"code": code})
    print(f"<<< {res}")
    return res


def main():
    # 1) Inspect scene
    print(">>> get_scene_info")
    print("<<<", send("get_scene_info"))
    time.sleep(1.0)

    # 2) Clear default scene and build something simple
    run_code("""
import bpy
# Clear existing mesh objects
for obj in list(bpy.data.objects):
    if obj.type in {'MESH', 'LIGHT', 'CAMERA'}:
        bpy.data.objects.remove(obj, do_unlink=True)
""")
    time.sleep(0.8)

    # 3) Add a ground plane
    run_code("""
import bpy
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
plane = bpy.context.active_object
plane.name = "Ground"
mat = bpy.data.materials.new(name="GroundMat")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.2, 0.25, 1)
plane.data.materials.append(mat)
""")
    time.sleep(0.8)

    # 4) Add a colorful tower of cubes
    run_code("""
import bpy, colorsys
for i in range(6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5 + i * 1.05))
    cube = bpy.context.active_object
    cube.name = f"Cube_{i}"
    mat = bpy.data.materials.new(name=f"CubeMat_{i}")
    mat.use_nodes = True
    r, g, b = colorsys.hsv_to_rgb(i / 6.0, 0.85, 0.95)
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (r, g, b, 1)
    cube.data.materials.append(mat)
""")
    time.sleep(0.8)

    # 5) Add a sphere on top
    run_code("""
import bpy
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.7, location=(0, 0, 7.0))
sph = bpy.context.active_object
sph.name = "Topper"
mat = bpy.data.materials.new(name="TopMat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (1.0, 0.85, 0.1, 1)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Roughness"].default_value = 0.15
sph.data.materials.append(mat)
""")
    time.sleep(0.8)

    # 6) Add a light + camera framing
    run_code("""
import bpy, math
bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))
bpy.context.active_object.data.energy = 4.0

bpy.ops.object.camera_add(location=(10, -10, 7), rotation=(math.radians(70), 0, math.radians(45)))
bpy.context.scene.camera = bpy.context.active_object

# Switch any 3D viewport to camera view & material preview shading
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        for space in area.spaces:
            if space.type == 'VIEW_3D':
                space.shading.type = 'MATERIAL'
                with bpy.context.temp_override(area=area):
                    bpy.ops.view3d.view_camera()
""")
    time.sleep(1.5)

    # 7) Animate the topper sphere bouncing up/down
    run_code("""
import bpy
sph = bpy.data.objects.get("Topper")
if sph:
    sph.animation_data_clear()
    sph.location = (0, 0, 7.0)
    sph.keyframe_insert(data_path="location", index=2, frame=1)
    sph.location = (0, 0, 9.0)
    sph.keyframe_insert(data_path="location", index=2, frame=20)
    sph.location = (0, 0, 7.0)
    sph.keyframe_insert(data_path="location", index=2, frame=40)
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 60
bpy.context.scene.frame_current = 1
""")
    time.sleep(0.8)

    # 8) Play the animation in the viewport
    run_code("""
import bpy
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        with bpy.context.temp_override(area=area):
            bpy.ops.screen.animation_play()
        break
""")
    print("\n[demo] sequence finished.")


if __name__ == "__main__":
    try:
        main()
    except ConnectionRefusedError:
        print("ERROR: Could not connect to Blender on port 9876 — is the addon server running?")
        sys.exit(1)
