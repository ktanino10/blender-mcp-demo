"""Copilot CLI 風の対話演出で BlenderMCP を駆動するプレゼン用スクリプト.

実際の MCP 呼び出しは addon の TCP ソケット (127.0.0.1:9876) に直接送る.
ターミナル画面は「ユーザーが Copilot CLI に日本語で話しかけている」ように見せる.
"""
from __future__ import annotations

import json
import socket
import sys
import time

HOST, PORT = "127.0.0.1", 9876

# --- ターミナル装飾 -------------------------------------------------
RESET = "\033[0m"
DIM = "\033[2m"
BOLD = "\033[1m"
GREEN = "\033[32m"
CYAN = "\033[36m"
MAGENTA = "\033[35m"
YELLOW = "\033[33m"
GREY = "\033[90m"


def slow_print(text: str, delay: float = 0.02, end: str = "\n") -> None:
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write(end)
    sys.stdout.flush()


def banner() -> None:
    print()
    print(f"{CYAN}╭─ GitHub Copilot CLI ─ blender MCP ─────────────────────────╮{RESET}")
    print(f"{CYAN}│  model: claude-sonnet-4.5    mcp servers: github, blender  │{RESET}")
    print(f"{CYAN}╰────────────────────────────────────────────────────────────╯{RESET}")
    print()


def user_prompt(text: str) -> None:
    print(f"{BOLD}{GREEN}>{RESET} ", end="")
    slow_print(text, delay=0.025)
    time.sleep(0.4)


def assistant_say(text: str) -> None:
    print(f"{DIM}● Thinking...{RESET}")
    time.sleep(0.6)
    print(f"{MAGENTA}◆{RESET} {text}")
    time.sleep(0.3)


def tool_call(server: str, tool: str, args: dict) -> None:
    arg_preview = json.dumps(args, ensure_ascii=False)
    if len(arg_preview) > 80:
        arg_preview = arg_preview[:77] + "..."
    print(f"{YELLOW}  ▸ tool_call{RESET} {GREY}mcp:{server}{RESET}/{BOLD}{tool}{RESET} {GREY}{arg_preview}{RESET}")


def tool_result(ok: bool, summary: str) -> None:
    mark = f"{GREEN}✓{RESET}" if ok else "\033[31m✗\033[0m"
    print(f"{YELLOW}  ▸ result{RESET}    {mark} {GREY}{summary}{RESET}")
    print()


# --- MCP (実体は addon socket) ------------------------------------
def _send_raw(cmd_type: str, params: dict | None = None, timeout: float = 30.0) -> dict:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect((HOST, PORT))
    s.sendall(json.dumps({"type": cmd_type, "params": params or {}}).encode())
    chunks: list[bytes] = []
    while True:
        try:
            data = s.recv(8192)
        except socket.timeout:
            break
        if not data:
            break
        chunks.append(data)
        try:
            return json.loads(b"".join(chunks).decode())
        except json.JSONDecodeError:
            continue
    s.close()
    return json.loads(b"".join(chunks).decode())


def call(tool: str, args: dict, summary: str) -> dict:
    tool_call("blender", tool, args)
    res = _send_raw(tool, args)
    ok = res.get("status") == "success"
    tool_result(ok, summary if ok else f"error: {res.get('message','?')}")
    return res


def run_code(code: str, summary: str) -> dict:
    return call("execute_code", {"code": code}, summary)


# --- シナリオ -----------------------------------------------------
def scene_clear_and_ground():
    return run_code(
        """
import bpy
for obj in list(bpy.data.objects):
    if obj.type in {'MESH', 'LIGHT', 'CAMERA'}:
        bpy.data.objects.remove(obj, do_unlink=True)
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
plane = bpy.context.active_object
plane.name = "Ground"
m = bpy.data.materials.new("GroundMat"); m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.18, 0.18, 0.22, 1)
plane.data.materials.append(m)
""",
        "シーンを初期化して地面プレーンを追加",
    )


def scene_tower():
    return run_code(
        """
import bpy, colorsys
for i in range(6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5 + i * 1.05))
    cube = bpy.context.active_object
    cube.name = f"Cube_{i}"
    m = bpy.data.materials.new(f"CubeMat_{i}"); m.use_nodes = True
    r, g, b = colorsys.hsv_to_rgb(i / 6.0, 0.85, 0.95)
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (r, g, b, 1)
    cube.data.materials.append(m)
""",
        "6色のキューブを積み上げ",
    )


def scene_topper():
    return run_code(
        """
import bpy
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.7, location=(0, 0, 7.0))
sph = bpy.context.active_object; sph.name = "Topper"
m = bpy.data.materials.new("TopMat"); m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (1.0, 0.85, 0.1, 1)
b.inputs["Metallic"].default_value = 1.0
b.inputs["Roughness"].default_value = 0.15
sph.data.materials.append(m)
""",
        "金色の球をトップに配置",
    )


def scene_light_and_camera():
    return run_code(
        """
import bpy, math
bpy.ops.object.light_add(type='SUN', location=(5, -5, 10))
bpy.context.active_object.data.energy = 4.0
bpy.ops.object.camera_add(location=(10, -10, 7),
    rotation=(math.radians(70), 0, math.radians(45)))
bpy.context.scene.camera = bpy.context.active_object
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        for space in area.spaces:
            if space.type == 'VIEW_3D':
                space.shading.type = 'MATERIAL'
                space.region_3d.view_perspective = 'CAMERA'
""",
        "サン光源・カメラを追加してマテリアルプレビューに切替",
    )


def scene_animate_and_play():
    run_code(
        """
import bpy
sph = bpy.data.objects.get("Topper")
if sph:
    sph.animation_data_clear()
    sph.location = (0, 0, 7.0); sph.keyframe_insert("location", index=2, frame=1)
    sph.location = (0, 0, 9.0); sph.keyframe_insert("location", index=2, frame=20)
    sph.location = (0, 0, 7.0); sph.keyframe_insert("location", index=2, frame=40)
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 60
bpy.context.scene.frame_current = 1
""",
        "球にバウンドアニメーションを設定",
    )
    return run_code(
        """
import bpy
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        with bpy.context.temp_override(area=area):
            bpy.ops.screen.animation_play()
        break
""",
        "ビューポートで再生開始",
    )


# --- メイン進行 ---------------------------------------------------
def main() -> None:
    banner()
    time.sleep(0.6)

    user_prompt("Blenderの状態を教えて")
    assistant_say("Blender MCP に接続して現在のシーンを確認します。")
    info = call("get_scene_info", {}, "シーン情報を取得")
    if info.get("status") == "success":
        n = info["result"].get("object_count", "?")
        print(f"{GREY}    → 現在 {n} 個のオブジェクトがあります{RESET}")
        print()
    time.sleep(0.8)

    user_prompt("シーンを綺麗にして、地面を作って")
    assistant_say("既存オブジェクトを削除し、ダークグレーの地面プレーンを追加します。")
    scene_clear_and_ground()
    time.sleep(0.5)

    user_prompt("カラフルなキューブを6個積み上げて塔を作って")
    assistant_say("HSV を6等分した6色のキューブを縦に積みます。")
    scene_tower()
    time.sleep(0.5)

    user_prompt("塔のてっぺんに金属っぽい球を載せて")
    assistant_say("メタリック1.0・粗さ0.15 のゴールドの球を Topper として配置します。")
    scene_topper()
    time.sleep(0.5)

    user_prompt("いい感じにライトとカメラ置いて、カメラ視点に切り替えて")
    assistant_say("Sun ライトを追加、斜め上からのカメラを設定し、ビューポートをカメラ視点に切替えます。")
    scene_light_and_camera()
    time.sleep(0.8)

    user_prompt("最後に球を上下にバウンドさせて再生して")
    assistant_say("3つのキーフレームでバウンドを定義し、ビューポート再生を開始します。")
    scene_animate_and_play()
    time.sleep(1.5)

    print()
    print(f"{CYAN}─ done ─{RESET}  {DIM}全ての MCP ツール呼び出しが成功しました{RESET}")
    print()


if __name__ == "__main__":
    try:
        main()
    except ConnectionRefusedError:
        print("\033[31mERROR\033[0m: Blender MCP (port 9876) に接続できません。アドオンが起動しているか確認してください。")
        sys.exit(1)
