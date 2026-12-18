# ダンジョン2「蒼氷の古代神殿」Phase分割 実行ガイド＆プロンプト集

このガイドに沿って進めることで、1セッションあたりのコンテキスト消費を大幅に抑えつつ、Phase 1〜5 を安全に実装できます。

---

## 0. 初回セットアップ（1回だけ実行）

作業用フォルダに元のHTML・`Claude_Code_Dungeon2_Spec.md`・今回作成した4ファイルを置き、以下を実行します。

1. `claudeignore.txt` を `.claudeignore` にリネームする
2. ターミナルで Base64 を一時退避し、`dev.html` と `symbols.txt` を生成する:

```bash
python3 pack_unpack.py unpack "迷宮探索RPG_-_酒場拠点_古びた地下道_3Dダンジョン.html"
```

3. 万一のロールバック用に Git を初期化しておく（推奨）:

```bash
git init
git add CLAUDE.md .claudeignore pack_unpack.py Claude_Code_Dungeon2_Spec.md dev.html symbols.txt
git commit -m "init: base state before Dungeon 2"
```

---

## 各 Phase 共通の進め方（サイクル）

1. 下の **Phase N 用プロンプト** を Claude Code に送る
2. Claude Code が `dev.html` を編集し、`verify` / `index` / `PROGRESS.md` 更新まで完了させる
3. ターミナルで単一HTMLをビルドしてブラウザで動作確認する:
   ```bash
   python3 pack_unpack.py pack -o "迷宮探索RPG_PhaseN.html"
   ```
4. 問題なければコミットし、**Claude Code 上で `/clear` を実行**してコンテキストをリセットしてから次の Phase へ進む:
   ```bash
   git add dev.html symbols.txt PROGRESS.md
   git commit -m "feat: complete Dungeon 2 Phase N"
   ```

---

## Phase 1 用プロンプト

```text
CLAUDE.md のルールを厳守して作業してください。

今回は「Phase 1」のみを実装します（Phase 2 以降は実装しないでください）。
1. まず Claude_Code_Dungeon2_Spec.md から「セクション8の Phase 1」と、Phase 1 に関連する仕様セクションのみを局所的に確認してください。
2. symbols.txt を参照し、Phase 1 の変更に必要な関数・定数の周辺行だけを dev.html から Read(offset, limit) で確認してください。
3. dev.html に最小差分で Phase 1 を実装してください。
4. 完了後、`python3 pack_unpack.py verify` と `python3 pack_unpack.py index` を実行し、PROGRESS.md を新規作成して引き継ぎ事項を記録した上で終了してください。
```

---

## Phase 2 用プロンプト（`/clear` 後に実行）

```text
CLAUDE.md のルールを厳守して作業してください。

今回は「Phase 2」のみを実装します（Phase 3 以降は実装しないでください）。
1. まず PROGRESS.md と symbols.txt を確認し、Phase 1 までの変更点と最新の行番号を把握してください。
2. Claude_Code_Dungeon2_Spec.md から「セクション8の Phase 2」と、Phase 2 に関連する仕様セクションのみを局所的に確認してください。
3. dev.html の必要な箇所だけを Read(offset, limit) で確認し、最小差分で Phase 2 を実装してください。
4. 完了後、`python3 pack_unpack.py verify` と `python3 pack_unpack.py index` を実行し、PROGRESS.md を更新して終了してください。
```

---

## Phase 3 用プロンプト（`/clear` 後に実行）

```text
CLAUDE.md のルールを厳守して作業してください。

今回は「Phase 3」のみを実装します（Phase 4 以降は実装しないでください）。
1. まず PROGRESS.md と symbols.txt を確認し、Phase 2 までの変更点と最新の行番号を把握してください。
2. Claude_Code_Dungeon2_Spec.md から「セクション8の Phase 3」と、Phase 3 に関連する仕様セクションのみを局所的に確認してください。
3. dev.html の必要な箇所だけを Read(offset, limit) で確認し、最小差分で Phase 3 を実装してください。
4. 完了後、`python3 pack_unpack.py verify` と `python3 pack_unpack.py index` を実行し、PROGRESS.md を更新して終了してください。
```

---

## Phase 4 用プロンプト（`/clear` 後に実行）

```text
CLAUDE.md のルールを厳守して作業してください。

今回は「Phase 4」のみを実装します（Phase 5 は実装しないでください）。
1. まず PROGRESS.md と symbols.txt を確認し、Phase 3 までの変更点と最新の行番号を把握してください。
2. Claude_Code_Dungeon2_Spec.md から「セクション8の Phase 4」と、Phase 4 に関連する仕様セクションのみを局所的に確認してください。
3. dev.html の必要な箇所だけを Read(offset, limit) で確認し、最小差分で Phase 4 を実装してください。
4. 完了後、`python3 pack_unpack.py verify` と `python3 pack_unpack.py index` を実行し、PROGRESS.md を更新して終了してください。
```

---

## Phase 5 用プロンプト（`/clear` 後に実行）

```text
CLAUDE.md のルールを厳守して作業してください。

今回は最終段階の「Phase 5」を実装・仕上げます。
1. まず PROGRESS.md と symbols.txt を確認し、Phase 4 までの変更点と最新の行番号を把握してください。
2. Claude_Code_Dungeon2_Spec.md から「セクション8の Phase 5」と、完了チェック項目・既存機能非破壊要件を確認してください。
3. dev.html の必要な箇所だけを Read(offset, limit) で確認し、Phase 5 の実装と既存ダンジョン1・セーブデータ互換性の点検を行ってください。
4. 完了後、`python3 pack_unpack.py verify` と `python3 pack_unpack.py index` を実行し、PROGRESS.md を最終更新して終了してください。
```

---

## トラブル時のリカバリ用ショートコマンド

- **コンテキストが重くなってきたら（Phase途中でもOK）**:
  `ここまでの変更を PROGRESS.md に書き出して一旦停止してください` と指示 → `/clear` → `PROGRESS.md を読んで残りを再開してください`。
- **アセット参照を壊してしまったら**:
  `python3 pack_unpack.py verify` で欠損した `__B64_ASSET_XXXX__` を特定し、`git diff dev.html` で復元する。
- **最終単一HTMLの書き出し**:
  ```bash
  python3 pack_unpack.py pack -o "迷宮探索RPG_蒼氷の古代神殿_完成版.html"
  ```
