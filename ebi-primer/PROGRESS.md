# PROGRESS

## Phase 1 完了（基盤＆MVP）
- Vite+React19+TS 初期化、`.claudeignore`、docs/（対象レベルを中1〜3・英検5〜3級相当に書換済）
- 3画面（Home/Lesson/Result）、10問抽出（`selectQuestions`）、10問で結果へ遷移、S/A/B/C 総評
- `EbiCharacter`：3枚重ね＋opacity切替、起動時 decode プリロード、呼吸モーション
- `audioEngine`：MP3(AnalyserNode RMS)優先→Web Speech フォールバック、排他制御、`unlock()`
- 仮データ10問：quiz_01.json(Q-001〜008) + listen_01.json(L-001〜002)

## 次 Phase 2 への引き継ぎ
- `scripts/validate_questions.mjs` / `scripts/generate_voices.mjs` は未作成（package.json に validate のみ登録済）
- `npm run test` はダミー。ミュート/スキップUIはミュートのみ（ホーム）。レッスン中のスキップ未実装
- 方式B（Web Speech）の口パクは実機未確認

## 確認済み
- `npm run build` 成功、Playwrightで スタート→10問回答→結果 まで完走・コンソールエラー0
## 未確認
- 実音声での口パクの見た目、iOS Safari
