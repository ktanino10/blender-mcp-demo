# 🎬 Blender × GitHub Copilot CLI × MCP デモ

> **「話しかけるだけで Blender が動く」** — Copilot CLI が MCP（Model Context Protocol）で
> 外部ツールへ自然に拡張される様子をワンショットで見せるためのデモリポジトリです。

[![demo](results/poster.svg)](results/)

---

## 🪄 何が面白いのか

GitHub Copilot CLI は、ターミナルから自然言語で AI と対話して開発できるツールです。
そこに **MCP サーバー** を 1 つ追加するだけで、Copilot が扱えるツール群が一気に拡張されます。

このリポジトリでは、Copilot CLI に `blender-mcp` サーバーを繋ぎ、

> 「カラフルなキューブで塔を作って、てっぺんに金色の球を載せて、バウンドさせて」

といった日本語の指示だけで、実際に Blender 上で 3D シーンが組み上がっていく様子を録画しています。

これは Blender に限らず、**Figma / Notion / Slack / 自社 API / 自社プロダクト**…
社内に MCP サーバーを 1 本立てれば、Copilot CLI から「話しかけるだけ」で操作できる
**コラボレーションプラットフォーム**が手に入ることを意味します。

---

## 🧩 アーキテクチャ

```mermaid
flowchart LR
    User["👤 開発者<br/>（自然言語）"]
    CLI["🤖 GitHub Copilot CLI<br/>(claude / gpt-5)"]
    Cfg["~/.copilot/mcp-config.json<br/>1 行追加で MCP 拡張"]
    MCP["🔌 blender-mcp<br/>(uvx, stdio)"]
    Addon["🧱 Blender アドオン<br/>TCP 9876"]
    Blender["🎨 Blender<br/>(3D ビューポート)"]

    User -- "「塔を作って」" --> CLI
    Cfg -. 設定 .-> CLI
    CLI -- tool call --> MCP
    MCP -- JSON over TCP --> Addon
    Addon -- bpy API --> Blender
    Blender -- 結果 --> User
```

ポイントは **Copilot CLI 側の追加コストがほぼゼロ** であること。
ユーザーは `~/.copilot/mcp-config.json` に数行書くだけで、社内ツール／OSS／ハードウェアまで
Copilot から扱えるようになります。

---

## 🎥 実演動画

| ファイル | 内容 |
| --- | --- |
| [`results/blender_mcp_demo_latest.mov`](results/) | ターミナル（Copilot CLI 風プロンプト）と Blender ビューポートを並べた録画 |
| [`results/demo_*.log`](results/) | プレゼンタが出力したテキストログ（CI でも検証可能） |
| [`results/blender_*.log`](results/) | Blender 本体のログ |

> 🎞 動画ファイルは Git LFS を使わず直接コミットしています（数十秒・数 MB 程度）。
> 大きくなる場合は GitHub Releases へのアップロードに切り替える運用を推奨します。

---

## 🗣 デモシナリオ（プロンプト全文）

実際にユーザーが Copilot CLI で打つ想定のプロンプトは [`prompts.md`](prompts.md) に
まとめてあります。どんな日本語指示が、どの MCP ツール呼び出しに変換されるかを
1:1 で対応付けて掲載しています。

---

## 🚀 自分で再現する

### 必要なもの

- macOS
- [Blender](https://www.blender.org/) … `brew install --cask blender`
- [uv](https://github.com/astral-sh/uv) … `brew install uv`
- Python 3.10+
- ターミナルアプリに **画面収録** の権限（システム設定 → プライバシーとセキュリティ → 画面収録）

### 手順

```bash
# 1. クローン
git clone https://github.com/<your-org>/blender-mcp-demo.git
cd blender-mcp-demo

# 2. Copilot CLI に MCP サーバー登録（ホームディレクトリ）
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

# 3. 録画つきデモを実行
./run_demo.sh           # デフォルト 45 秒
DURATION=60 ./run_demo.sh   # 長さを変えたい時
```

実行すると、

1. Blender を起動してアドオンを自動インストール／有効化
2. アドオン内で TCP サーバーを起動（127.0.0.1:9876）
3. Blender と iTerm2 を画面の左右に並べる
4. macOS 標準の `screencapture -v` で画面収録を開始
5. プレゼンタが Copilot CLI 風の対話を演出しながら MCP コマンドを送信
6. `results/` に `.mov` と `.log` を保存

という流れで、社内/顧客に見せられる成果物が一発で揃います。

---

## 📁 ファイル構成

```
.
├── README.md             ← このファイル
├── prompts.md            ← デモで使う日本語プロンプト一覧
├── addon.py              ← blender-mcp の Blender アドオン（vendored）
├── blender_startup.py    ← Blender 起動時にアドオンを install→enable→start
├── demo_presenter.py     ← Copilot CLI 風の演出で MCP を駆動するプレゼンタ
├── demo_client.py        ← 同じシーンを最小コードで動かす素のクライアント
├── run_demo.sh           ← Blender 起動 + 画面収録 + プレゼンタ実行のオーケストレータ
└── results/              ← 録画とログ（テスト結果アーティファクト）
```

---

## 💡 こう拡張できます

- **社内 API 用 MCP サーバー** を立てて Copilot CLI から呼べば、社内システム操作も自然言語化
- **GitHub Actions** からこのスクリプトを定期実行 → Releases に動画を貼って「動く README」化
- **Codespaces** で同じ環境を瞬時に再現（Blender はヘッドレスモード `-b` で）
- **GitHub Pages** に動画を配信 → 営業資料にそのまま埋め込み

---

## 🪪 ライセンス / クレジット

- `addon.py` は [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp) の MIT ライセンスに準拠
- 本デモコードは MIT License
