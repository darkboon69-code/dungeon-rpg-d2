# 03. システム設計書 — アーキテクチャ・画面・音声仕様

## 1. システム構成

- **フロントエンド**: React 19 + TypeScript + Vite（完全クライアントサイド、バックエンド不要）
- **状態管理**: React Context + `useReducer`（10問セッション管理）＋ `localStorage`（学習履歴・設定）
- **省コンテキスト構造**: 問題JSONを10問単位で5ファイルに分割し、コードとデータを疎結合に保つ。

## 2. ディレクトリ構成案

```text
project-root/
  CLAUDE.md
  .claudeignore               # assets/ audio/ dist/ node_modules/ lockfile を除外
  package.json
  docs/
    01_proposal.md
    02_development_plan.md
    03_system_design.md
    04_question_data_spec.md
    05_character_lipsync_spec.md
  public/
    assets/ebi/               # ebi_mouth_closed.jpg / half.jpg / open.jpg
    audio/
      ja/                     # 日本語台詞音声（MP3）
      en/                     # 英語リスニング＆お手本音声（MP3）
  scripts/
    validate_questions.mjs    # 50問（40+10）スキーマ＆文字数検査（簡潔出力）
    generate_voices.mjs       # AI音声バッチ生成（ハッシュ差分生成対応）
  src/
    main.tsx
    App.tsx
    types/                    # question.ts / session.ts / progress.ts
    data/
      questions/
        quiz_01.json          # 4択英語問題 Q-001〜Q-010（10問）
        quiz_02.json          # 4択英語問題 Q-011〜Q-020（10問）
        quiz_03.json          # 4択英語問題 Q-021〜Q-030（10問）
        quiz_04.json          # 4択英語問題 Q-031〜Q-040（10問）
        listen_01.json        # リスニング4択 L-001〜L-010（10問）
        index.ts              # 5ファイルを結合して全50問配列をエクスポート
      ebi_dialogues.json      # 共通台詞マスタ＆音声ID対応表
    services/
      audioEngine.ts          # 事前生成MP3優先＋Web Speech APIフォールバック
      quizSelector.ts         # 全50問からランダム10問抽出＆選択肢シャッフル
      storageService.ts       # localStorage保存・JSON入出力
    components/
      EbiCharacter.tsx        # 3枚差分リップシンク立ち絵
      SpeechBubble.tsx        # 台詞・解説吹き出し
      ChoiceGrid.tsx          # 均等サイズ4択ボタン群
      AudioControls.tsx       # リスニング再生・リピート・速度切替
      ProgressHeader.tsx      # 1/10〜10/10進捗・コンボ・ミュート
    screens/
      HomeScreen.tsx
      LessonScreen.tsx
      ResultScreen.tsx
      ReviewScreen.tsx
```

## 3. 画面遷移とセッション制御（10問終了）

1. **ホーム画面（`HomeScreen`）**
   - メインボタン：「レッスン開始（全50問からランダム10問）」。
   - モード切替：「ミックス（全50問）」「4択英語のみ（40問から10問）」「リスニングのみ（10問ランダム順）」「苦手復習」。
   - 音声設定（音量・ミュート・初期速度 `0.75x / 1.0x / 1.25x`）。開始タップで AudioContext をアンロックし挨拶ボイスを再生。
2. **レッスン画面（`LessonScreen`）**
   - 進捗 `第 X 問 / 全 10 問` とコンボ数を常時表示。
   - **4択問題（`quiz`）**: 問題文表示＋エビ先生が日本語導入台詞を発話。
   - **リスニング問題（`listening`）**: 英文スクリプトを隠し、エビ先生が **英語ボイスで発話（3枚差分リップシンク連動）**。速度切替・リプレイ可能。
   - **解答後**: 正誤表示、エビ先生の反応＆解説ボイス発話、スクリプト・和訳開示。10問目は「結果を見る」ボタンを表示。
3. **結果画面（`ResultScreen`）— 10問回答でゲーム終了**
   - 正答数（`X / 10`）、正答率、最大コンボ、ランク（`S: 10` / `A: 8〜9` / `B: 6〜7` / `C: 0〜5`）とランク別総評ボイス。
   - 誤答一覧の振り返り、「もう一度10問プレイ」「間違えた問題だけ復習」「ホームへ」。

## 4. UI・カラー設計（イラスト調和パレット）

| 役割 | HEX | 用途 |
| :--- | :--- | :--- |
| ベース背景 | `#F7F3EC` | 紙・クリーム調背景 |
| カード背景 | `#FFFDF9` | 問題カード・4択ボタン |
| メイン文字 | `#3A312A` | 温かみのあるダークブラウン |
| アクセント | `#5C7388` | 瞳に合わせたスレートブルー（主要ボタン・再生） |
| サブアクセント | `#B07D62` | リボン・髪色系ウォームブラウン |
| 正解 / 誤答 | `#3F7D58` / `#B85042` | セージグリーン / テラコッタレッド |

## 5. 音声エンジン＆先読み設計（`audioEngine.ts`）

- **再生優先順位**: (1) 事前生成 MP3（`Web Audio API` + `AnalyserNode` でリアルタイム音量通知、`playbackRate` で速度変更）→ (2) 未配置・失敗時は `window.speechSynthesis`（綺麗で可愛い女性声設定）へ自動フォールバック。
- **排他制御＆先読み**: 新規再生・次問遷移時に再生中音声を即停止。セッション開始時に抽選された10問分の音声＋共通台詞のみ先読みし、初回ロードを軽量化する。

## 6. `.claudeignore` 推奨設定

```text
node_modules/
dist/
package-lock.json
public/assets/
public/audio/
.voice-cache.json
```
