# E002: 汎用球体マスコット 3D モック + バスボム成形モールド 2D 図面

- **検証日**: 2026-05-21
- **検証者**: @ktanino10
- **環境**: Blender 5.1.1 / blender-mcp (uvx 最新) / Copilot CLI 1.0.51 / macOS (Apple Silicon)
- **使用モデル**: Claude Opus 4.7 (Extra high reasoning) (internal)

## 仮説 / 検証したいこと

Copilot CLI に自然言語で指示するだけで、

1. Blender MCP 経由で**汎用の球体マスコット 3D モック**を組み立て、
2. そのままピボットして、**バスボム成形用半球モールドの 2D 設計図面**
   （上面図 + 断面図 + 寸法線）を matplotlib で生成し SVG/PDF を出力する

という「3D → 2D 図面」までを 1 セッション内で往復できるか。
途中で要件が変わったときに、Blender / Python 双方のツールチェーンを
1 ターンで切り替えられるか、も併せて見たかった。

## プロンプト

```text
> Blender 録画を再開して、球体マスコットを作って
> （3D で組んだ後）画像を下敷きにして二次元のまま立体物を作って欲しい。
>  そこにバスボム作れるように平面型番が欲しい
> 平面型番＝半球凹型モールドの 2D 設計図（上面図 + 断面図 + 寸法線）でお願い
> 作図は Python で自動生成、SVG/PDF 出力で
> 既存キャラに寄せない汎用マスコットとしてやって
```

実際のセッションでは要件が「3D モック」→「2D モールド設計図」へ
途中で 90° 折れたが、これは検証として面白い軌道。

| # | ユーザー発話 | MCP / 実行 |
| --- | --- | --- |
| 1 | 状態確認 | `blender / get_scene_info` |
| 2 | リセット + ビューポートをカメラ+MATERIAL に | `blender / execute_code` |
| 3 | 本体スフィア + Principled BSDF (緑) | `blender / execute_code` |
| 4 | 赤道トーラス (パーティングライン) | `blender / execute_code` |
| 5 | 上下半球の経線 (curve + bevel_depth) | `blender / execute_code` × 2 |
| 6 | カメラを Empty に親子付け + 360° オービット | `blender / execute_code` |
| 7 | ビューポート確認 | `blender / get_viewport_screenshot` |
| 8 | **方針転換** → 半球モールドの 2D 図面を生成 | `python3 scripts/mascot_mold_2d.py` |

## 期待結果

- Blender 側: 球体ボディ + 赤道線 + 上下メリディアン + 3 点ライト +
  カメラオービットアニメが組み上がり、ビューポートで再生できる
- Python 側: `results/E002/` に直径 50 / 60 / 70 mm の半球モールド設計図が
  SVG + PDF + PNG プレビューで出力される（上面図と断面図を 1 枚に並べたシート）

## 実行手順（再現方法）

```bash
# 1) Blender 側 3D モック
/Applications/Blender.app/Contents/MacOS/Blender --python blender_startup.py
# 別ターミナルで:
/Applications/Blender.app/Contents/MacOS/Blender --background \
    --python scripts/blender_mascot_sphere.py
# または Copilot CLI 経由で blender-mcp の execute_code に同等コードを段階投入

# 2) Python 側 2D モールド図面
python3 scripts/mascot_mold_2d.py                 # 50/60/70 mm の 3 サイズ
python3 scripts/mascot_mold_2d.py --diameter 65   # 任意サイズ単発
```

## 結果

- **3D モック側 6 ステップ / 2D 図面側 1 ステップ、いずれも到達**
- ただし以下の罠を 4 つ踏んだ:

| # | 症状 | 原因 | 回避策 |
| --- | --- | --- | --- |
| 1 | `render.engine = 'BLENDER_EEVEE_NEXT'` で `enum not found` | Blender 5.1 では `'BLENDER_EEVEE'` に統合済み | スクリプト側で `'BLENDER_EEVEE'` 固定 |
| 2 | 経線が「描けたはず」なのに見えない | Skin modifier はルート頂点未指定だと geometry を一切吐かない | Bezier (POLY) curve + `bevel_depth` に切替 → 一発で安定描画 |
| 3 | `Action.fcurves` で `AttributeError` | Blender 5.x の layered action API に変更（`action.layers[].strips[].channelbag(slot).fcurves`） | 取得を defensive に try/except + 両 API 対応 |
| 4 | アニメ停止後にビューポートが背面ビューに固まる | 停止フレーム = 任意フレームのままで pivot 回転が残る | `scene.frame_set(1)` + `pivot.rotation_euler=(0,0,0)` で強制復帰 |

2D 図面側は matplotlib 単独で完結し、`qlmanage -t -s 1400 -o ...` で
PDF → PNG プレビューを生成すれば AI 側でも結果を `view` で確認できた
（証跡 PNG を本ディレクトリに同梱）。

## 観察 / 気付き

- **Blender ⇄ Python 別プロセスでも、Copilot CLI から見れば 1 セッション**。
  ツール選択は「3D は execute_code / 2D 図面は bash で python3」と
  自然に切り替わり、ユーザー側は文体を変えずに済んだ。
- **要件が「3D モック」から「2D モールド設計図」へ折れた瞬間、
  ピボット判断は AI 側が即時に行える**。
  既に作った Blender シーンを破棄せず、別出力として matplotlib に
  振ったのは合理的だった（Blender に 2D 製図させるより圧倒的に速い）。
- **Skin modifier はデモ用途では避けるのが無難**。
  「コード成功 / 表示は空」という最悪パターンを引き起こすので、
  自動操作では `bevel_depth` 付きカーブを第一選択にすべき。
- **著作権配慮の線引きは AI 側で明示する必要がある**。
  既存キャラクター造形の再現を伴う依頼は、目的（商用 / 非商用 / テスト）に
  かかわらず断り、ユーザー定義のオリジナル形状 or 純幾何プリミティブに
  振り直してから進める運用が安全。今回は「球体 + 経線 + 赤道」だけの
  汎用マスコットにダウンキャストして全フェーズが通った。
- **PDF → PNG → AI フィードバックループ**は実用的。
  `qlmanage` で 1 秒未満で PNG 化できるため、生成 → 自分で見て → 微調整、
  というループが Copilot 側で完結する（matplotlib のラベル重なりを
  この方法で 1 ターンで直した）。

## 証跡

- 図面 (50 mm): [`results/E002/mascot_mold_050mm.pdf`](../results/E002/mascot_mold_050mm.pdf) / [SVG](../results/E002/mascot_mold_050mm.svg) / [PNG プレビュー](../results/E002/mascot_mold_050mm.pdf.png)
- 図面 (60 mm): [`results/E002/mascot_mold_060mm.pdf`](../results/E002/mascot_mold_060mm.pdf) / [SVG](../results/E002/mascot_mold_060mm.svg) / [PNG プレビュー](../results/E002/mascot_mold_060mm.pdf.png)
- 図面 (70 mm): [`results/E002/mascot_mold_070mm.pdf`](../results/E002/mascot_mold_070mm.pdf) / [SVG](../results/E002/mascot_mold_070mm.svg) / [PNG プレビュー](../results/E002/mascot_mold_070mm.pdf.png)
- Blender 側スクリプト: [`scripts/blender_mascot_sphere.py`](../scripts/blender_mascot_sphere.py)
- 2D 図面ジェネレータ: [`scripts/mascot_mold_2d.py`](../scripts/mascot_mold_2d.py)

## 次にやりたいこと

- **E003**: 生成した 2D モールド図面 (SVG) を Blender に再インポートし、
  押し出して「実物大の型」3D ビジュアルにする往復ループの自動化
- **E004**: メリディアンを Geometry Nodes 化（curve + bevel より宣言的）
- **E005**: ヘッドレス Blender (`-b --python scripts/blender_mascot_sphere.py`)
  でレンダリングまで CI 化し、`results/E002/render.png` を自動更新
- **E006**: `get_viewport_screenshot` を毎ステップ呼んで「AI が自分の作った絵を
  見て次の指示を決める」フィードバックループの定量評価
