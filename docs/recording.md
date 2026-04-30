# 録画について（証跡用）

このリポジトリは「実験リポ」であり、再現には基本的にスクリプト実行で十分です。
画面収録は **「人に見せる用の証跡」** が必要な実験のみ取得します。

## 録画つき実行

```bash
DURATION=45 ./run_demo.sh
```

`run_demo.sh` は以下を順番に行います:

1. `blender_startup.py` で Blender + アドオン + MCP サーバー起動
2. `127.0.0.1:9876` のヘルスチェック
3. `osascript` で Blender と iTerm2 を画面の左右に配置
4. macOS 標準の `screencapture -v -V <DURATION>` で全画面を録画
5. `scripts/presenter.py` を流して Copilot CLI 風の対話を演出
6. 録画ファイルとログを `results/EXXX/` に保存

## 必要な権限

- システム設定 → プライバシーとセキュリティ → **画面収録** で
  使用しているターミナルアプリ（iTerm2 など）にチェックを入れる
- 権限変更後はターミナルアプリの **完全再起動** が必要

## なぜ ffmpeg ではなく `screencapture`？

- `ffmpeg -f avfoundation` は AVFoundation の TCC 連携が弱く、
  権限が付いていても無音で失敗するケースが多い
- `screencapture` は macOS ネイティブで、TCC ダイアログが正しく出るため
  検証者がハマりにくい

## 動画フォーマットについて

- `.mov`（H.264）で出力されます
- 数十秒のクリップなら数 MB 程度なので素直に Git に置いて OK
- 分単位や複数ファイルになってきたら **GitHub Releases** にアップロードして
  README から参照する運用に切り替えてください
