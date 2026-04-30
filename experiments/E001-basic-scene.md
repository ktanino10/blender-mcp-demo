# E001: 基本シーン構築（キューブ塔 + 金属球 + バウンドアニメ）

- **検証日**: 2026-04-30
- **検証者**: @ktanino10
- **環境**: Blender 5.1.1 / blender-mcp (uvx 最新) / macOS (Apple Silicon)
- **使用モデル**: 直接 MCP ソケットへスクリプト送信（Copilot CLI と同等のツール呼び出しを再現）

## 仮説 / 検証したいこと

`blender-mcp` の `execute_code` ツールに段階的な指示を流すだけで、
何もない状態から **見栄えのするミニシーン**（地面・色付き塔・金属球・ライト・カメラ・アニメ）
を一連の流れで構築できるか。

これが安定して通るなら、Copilot CLI に同じ意図を自然言語で渡しても
同種の結果に到達できる見込みが立つ。

## プロンプト

```text
> Blenderの状態を教えて
> シーンを綺麗にして、地面を作って
> カラフルなキューブを6個積み上げて塔を作って
> 塔のてっぺんに金属っぽい球を載せて
> いい感じにライトとカメラ置いて、カメラ視点に切り替えて
> 最後に球を上下にバウンドさせて再生して
```

各プロンプトと MCP ツール呼び出しの 1:1 対応:

| # | ユーザー発話 | MCP ツール |
| --- | --- | --- |
| 1 | 状態確認 | `blender / get_scene_info` |
| 2 | シーン初期化 + 地面 | `blender / execute_code` |
| 3 | キューブ塔 | `blender / execute_code` |
| 4 | 金属球 Topper | `blender / execute_code` |
| 5 | ライト + カメラ + ビュー切替 | `blender / execute_code` |
| 6 | バウンドアニメ + 再生 | `blender / execute_code` × 2 |

## 期待結果

- 6 色のキューブ塔・金色の Topper・地面・Sun ライト・斜めカメラが揃う
- ビューポートがカメラ視点 + Material Preview に切り替わる
- 球が Z 方向にバウンドするアニメが再生される

## 実行手順（再現方法）

```bash
# Blender を MCP サーバー起動状態で立ち上げる
/Applications/Blender.app/Contents/MacOS/Blender --python blender_startup.py

# 別ターミナルでスクリプトを流す
python3 scripts/basic_scene.py
# または、Copilot CLI 風の対話演出版:
python3 scripts/presenter.py
```

## 結果

- **6 ステップ中 5 ステップ成功 / 1 ステップ失敗** （`execute_code` 7 回中 6 回成功）
- 失敗箇所: ステップ 5 の `bpy.ops.view3d.view_camera()`
  - エラー: `Operator bpy.ops.view3d.view_camera.poll() failed, context is incorrect`
  - `with bpy.context.temp_override(area=area):` でラップしたが、
    エリア取得タイミング/region 不足で poll が通らなかった可能性
  - **回避策**: `space.region_3d.view_perspective = 'CAMERA'` を直接代入する方法に
    切り替えると安定（`scripts/presenter.py` ではこちらを採用済み）

## 観察 / 気付き

- **`execute_code` の自由度は高いが、コンテキスト依存 API は鬼門**。
  特に `bpy.ops.view3d.*` 系は area/region/space すべてが揃わないと poll が通らない。
- **段階を分ける効果は大きい**: 「全部一気に」より「シーン初期化 → 地面 → 塔 → …」と
  小ステップで投げる方が、途中失敗時の切り分けと再試行が圧倒的に楽。
- **マテリアルは Principled BSDF 直接設定で十分**: ノードグラフを組まずに
  `inputs["Base Color"].default_value = ...` だけで意図通りの見た目が得られる。
- **アニメ再生開始は `bpy.ops.screen.animation_play()` が動く**。
  Blender 起動直後の 3D ビューポート上で実行する分には context override 不要。

## 証跡

- 実行ログ（プレゼンタ）: [`results/E001/demo_20260430_003818.log`](../results/E001/demo_20260430_003818.log)
- Blender 側ログ: [`results/E001/blender_20260430_003818.log`](../results/E001/blender_20260430_003818.log)
- 動画: 後日追加予定（macOS の画面収録権限が必要）

## 次にやりたいこと

- **E002**: `get_viewport_screenshot` でビューポート画像を取得し、AI 側に
  「自分が作った絵を見せて」フィードバックループを回せるか
- **E003**: PolyHaven HDRi をライティングに使う（`download_polyhaven_asset` + `set_texture`）
- **E004**: Sketchfab から実モデルを引っ張ってシーンに配置
- **E005**: ヘッドレス Blender (`-b`) で同じスクリプトを CI 上で動かしてリグレッション化
- **E006**: Copilot CLI に直接プロンプトを投げて挙動を観察（ツール選択の癖を測る）
