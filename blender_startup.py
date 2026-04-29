"""Blender startup script: install + enable blender-mcp addon and start the server."""
import bpy
import os
import sys

ADDON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "addon.py")
ADDON_NAME = "addon"  # module name when installed (filename without .py)


def setup():
    print(f"[startup] Installing addon from {ADDON_PATH}")
    bpy.ops.preferences.addon_install(overwrite=True, filepath=ADDON_PATH)
    bpy.ops.preferences.addon_enable(module=ADDON_NAME)
    bpy.ops.wm.save_userpref()

    # The addon registers a scene property and operator to start the server
    print("[startup] Starting BlenderMCP server on port 9876")
    try:
        bpy.ops.blendermcp.start_server()
    except Exception as e:
        print(f"[startup] start_server failed: {e}")

    print("[startup] Ready.")


# Defer until Blender's UI is ready
bpy.app.timers.register(lambda: (setup(), None)[1], first_interval=1.0)
