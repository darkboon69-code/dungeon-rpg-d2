# PROGRESS

## Phase 1 完了（基盤＆MVP）
- Vite+React19+TS 初期化、`.claudeignore`、docs/（対象レベルを中1〜3・英検5〜3級相当に書換済）
- 3画面（Home/Lesson/Result）、10問抽出（`selectQuestions`）、10問で結果へ遷移、S/A/B/C 総評
- `EbiCharacter`：3枚重ね＋opacity切替、起動時 decode プリロード、呼吸モーション
- `audioEngine`：MP3(AnalyserNode RMS)優先→Web Speech フォールバック、排他制御、`unlock()`
- 仮データ10問：quiz_01.json(Q-001〜008) + listen_01.json(L-001〜002)

## Phase 2 完了（音声生成＆品質ゲート）
- `scripts/validate_questions.mjs`：件数/配分・4択構造・文字数比/語数差・表記統一・最長/最短率・audioTextEn。`npm run validate:questions`（厳密50問）／`validate:questions:partial`（作成途中用）
- `scripts/generate_voices.mjs`：OpenAI TTS(gpt-4o-mini-tts/coral)、SHA-256 差分生成（`.voice-cache.json`）、`--dry-run`/`--force`、1行サマリー。対象44件（日本語台詞34＋英語10）
- 日本語MP3は `public/audio/ja/<sha256(text)先頭12桁>.mp3`、英語は `public/audio/en/<id>.mp3`。ブラウザ側 `jaAudioUrl()` と規則一致を確認済
- 台詞マスタを `src/data/ebi_dialogues.json` に移動（`ebi_lines.ts` が参照）
- `audioEngine.speakSeq()` と レッスン画面のスキップ／ミュートUI 追加

## Phase 3 への引き継ぎ
- 厳密検証は quiz_02〜04 と 10問化が済むまで FAIL（想定通り）。作成中は :partial を使用
- 音声は未生成（api.openai.com はこの環境から未許可・APIキーなし）。キー設定のある環境で `npm run generate:voices` を実行する。Phase 3 でJSONを追加するたびに差分のみ生成される
- 生成MP3のビットレート(64〜96kbps)指定は未対応（OpenAI APIは固定）。必要なら ffmpeg 後処理を追加

## （旧）Phase 1 時点の引き継ぎ
- `scripts/validate_questions.mjs` / `scripts/generate_voices.mjs` は未作成（package.json に validate のみ登録済）
- `npm run test` はダミー。ミュート/スキップUIはミュートのみ（ホーム）。レッスン中のスキップ未実装
- 方式B（Web Speech）の口パクは実機未確認

## 確認済み
- `npm run build` 成功、Playwrightで スタート→10問回答→結果 まで完走・コンソールエラー0
## 未確認
- 実音声での口パクの見た目、iOS Safari

## 画像差し替え＆口パク確認（2026-12-18）
- 口差分3枚を新画像へ差し替え（長辺800px・JPEG品質80、各約86〜89KB）。`public/assets/ebi/` と GitHub Pages 用 `docs/assets/ebi/` の両方を更新。コードは変更なし
  - closed＝微笑み、half＝口半開き、open＝口開き（添付順）
- `npm run build` 成功。スマホ幅(390×844)で表示確認、3枚とも 533×800 で読込、opacityのみ切替・コンソールエラー0
- 口パク確認：方式A（テスト用MP3の音量で closed→open→half を循環）、方式B（偽 speechSynthesis で open/half 交互→終了時 closed）とも動作
- 音声MP3が未生成のため `/audio/...` は404（Web Speechへフォールバックする想定どおり）

### 未確認
- 実音声でのリップシンクの合い具合（APIキーのある環境で `npm run generate:voices` 後に確認）
- iOS Safari / Android Chrome 実機
