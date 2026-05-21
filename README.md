# 🧪 Copilot CLI × Blender 検証リポジトリ

> **「GitHub Copilot CLI と Blender を MCP でつないだとき、実際どこまでできるのか？」**
> を実験単位で検証・記録していく作業ログです。

このリポジトリは"How-to"ではなく **"What works / what doesn't"** をためる場所です。
新しい使い方を試したら `experiments/` に 1 ファイル足し、結果（ログ・動画・気付き）を残していきます。

---

## 🎯 目的

GitHub Copilot CLI に [`blender-mcp`](https://github.com/ahujasid/blender-mcp) を接続し、
**自然言語の指示だけで Blender をどこまで操れるか** を継続的に検証する。

具体的に答えたい問い:

- Copilot CLI から Blender の `bpy` API はどれくらい安定して呼べるか？
- どんなタスクが「一発」で通り、どんなタスクが「人間の介在」を要するか？
- MCP サーバー側（`blender-mcp`）のツール粒度は実用に足るか？
- アーティスト/エンジニアの日常ワークフローを置き換える/拡張できる箇所はどこか？

---

## 🧩 検証対象スタック

```mermaid
flowchart LR
    User["👤 検証者（自然言語）"]
    CLI["🤖 GitHub Copilot CLI"]
    Cfg["~/.copilot/mcp-config.json"]
    MCP["🔌 blender-mcp (uvx)"]
    Addon["🧱 Blender アドオン<br/>TCP 9876"]
    Blender["🎨 Blender 5.x"]

    User --> CLI
    Cfg -. 設定 .-> CLI
    CLI -- MCP tool call --> MCP
    MCP -- JSON/TCP --> Addon
    Addon -- bpy --> Blender
```

`blender-mcp` が公開しているツール（抜粋）:

| ツール | 概要 | 検証ステータス |
| --- | --- | --- |
| `get_scene_info` | シーン内オブジェクト一覧 | ✅ E001 で確認 |
| `get_object_info` | 個別オブジェクト詳細 | ⏳ |
| `get_viewport_screenshot` | ビューポート画像取得 | ✅ E002 で確認 |
| `execute_code` | 任意 `bpy` コード実行 | ✅ E001 で確認 |
| `get_polyhaven_*` / `set_texture` | PolyHaven 連携 | ⏳ |
| `create_rodin_job` ほか | Hyper3D / Rodin 連携 | ⏳ |
| `search_sketchfab_models` ほか | Sketchfab 連携 | ⏳ |
| `create_hunyuan_job` ほか | Hunyuan3D 連携 | ⏳ |

---

## 📚 実験一覧

検証は `experiments/EXXX-*.md` に 1 件ずつ記録します。

| ID | タイトル | プロンプト要約 | 結果 |
| --- | --- | --- | --- |
| [E001](experiments/E001-basic-scene.md) | 基本シーン構築 | 「キューブ塔を作って金属球を載せてバウンドさせて」 | ✅ ほぼ一発成功 / 1 件カメラ視点切替で `temp_override` 起因のエラー |
| [E002](experiments/E002-bathbomb-mold-2d.md) | 球体マスコット 3D モック + バスボム成形モールド 2D 図面 | 「球体マスコット作って → やっぱり 2D 設計図ほしい」 | ✅ 3D / 2D とも到達 / 4 つの罠（EEVEE 名称・Skin modifier 不可視・Action API 変更・アニメ停止後ビュー） |

> 新しい実験を追加するときは [`experiments/_TEMPLATE.md`](experiments/_TEMPLATE.md) をコピーしてください。

---

## 📊 これまでの主な気付き

- **`execute_code` は強力だが両刃の剣**: 任意 Python が走るので「とりあえず何でもできる」反面、
  ツール粒度が荒く、何が起きたかがログから追いづらい。粒度の細かいツール
  （`get_scene_info` など）と組み合わせるとデバッグが楽。
- **コンテキスト依存 API は要注意**: `bpy.ops.view3d.view_camera()` のように
  「特定エリアのコンテキスト」を要求する API は `temp_override` でも失敗するケースあり。
  Copilot に「area/region を明示して」と指示するとリトライで通ることが多い。
- **アドオン側の起動はやや時間がかかる**: 起動～`127.0.0.1:9876` リッスンまで
  数十秒のオーダー。CI 化する場合はリトライ前提のヘルスチェック推奨。
- **Blender バージョン差で `enum` / API がちょいちょい折れる** (E002):
  `BLENDER_EEVEE_NEXT` は 5.x で `BLENDER_EEVEE` に戻り、`Action.fcurves` は
  layered actions API 経由に変更。`bpy` を叩く execute_code は defensive に
  try/except で両 API を見ておくと安定する。
- **Skin modifier はデモ自動操作に向かない** (E002):
  ルート頂点未指定だとコード成功なのに表示が空、という最悪パターン。
  経線/輪郭は Bezier (POLY) curve + `bevel_depth` の方が一発で安定。
- **Blender ⇄ matplotlib のピボットは AI 側で判断可能** (E002):
  「3D モック」から「2D 設計図」へ要件が折れた瞬間、Blender シーンは破棄せず
  別出力として matplotlib に振り直すと、Blender に 2D 製図させるより圧倒的に速い。

---

## 🚀 検証環境を立ち上げる

検証者向けの最低限のセットアップ:

```bash
# 1. 必要ツール
brew install --cask blender
brew install uv

# 2. Copilot CLI に MCP 登録（~/.copilot/mcp-config.json）
mkdir -p ~/.copilot
cat > ~/.copilot/mcp-config.json <<'JSON'
{
  "mcpServers": {
    "blender": {
      "type": "local",
      "command": "uvx",
      "args": ["blender-mcp"],
      "tools": ["*"]
    }
  }
}
JSON

# 3. このリポジトリをクローン
git clone https://github.com/ktanino10/blender-mcp-demo.git
cd blender-mcp-demo

# 4. Blender を MCP 受信モードで立ち上げる
/Applications/Blender.app/Contents/MacOS/Blender --python blender_startup.py
```

これで Blender が立ち上がり、別ターミナルから `copilot` を起動すれば
そのまま Blender に指示が飛ばせます。

> 実験の **再現** に動画ではなくスクリプトを用意してあります。
> `experiments/EXXX-*.md` 内の "再現" セクションから対応する `.py` を実行してください。
> 録画手順そのものは [`docs/recording.md`](docs/recording.md) にまとめています（あくまで証跡用途）。

---

## 📁 リポジトリ構成

```
.
├── README.md                ← 検証の目的・サマリ・気付き
├── experiments/             ← 1 実験 1 ファイル
│   ├── _TEMPLATE.md
│   ├── E001-basic-scene.md
│   └── E002-bathbomb-mold-2d.md
├── scripts/                 ← 各実験で使うクライアントコード
│   ├── presenter.py         ← Copilot CLI 風の対話演出版
│   ├── basic_scene.py       ← E001 の素のクライアント
│   ├── blender_mascot_sphere.py  ← E002 の Blender 側 3D モック
│   └── mascot_mold_2d.py    ← E002 の 2D モールド設計図ジェネレータ
├── addon.py                 ← blender-mcp アドオン（vendored）
├── blender_startup.py       ← Blender 側で MCP サーバーを起動するスクリプト
├── run_demo.sh              ← 録画付きで実験を流すオーケストレータ
├── docs/
│   └── recording.md         ← 画面収録のやり方（証跡が必要なときだけ）
└── results/                 ← 実験ごとのログ・動画・スクリーンショット
```

---

## 🤝 検証への参加

新しい使い方を思い付いたら:

1. `experiments/_TEMPLATE.md` をコピーして `EXXX-...md` を作る
2. プロンプト・期待結果・実行手順・観察を書く
3. 実行ログ／スクリーンショット／動画を `results/EXXX/` に置く
4. README の「実験一覧」と「気付き」を更新して PR

レポートが集まるほど **「Copilot CLI × Blender の現在地」のリファレンス** になります。

---

## 🪪 ライセンス

- 本リポジトリのコード: MIT
- `addon.py`: 上流 [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp) (MIT) を vendored
