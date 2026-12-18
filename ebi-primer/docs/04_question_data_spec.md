# 04. 問題データ・4択品質検証仕様書（全50問：4択40＋リスニング10）

## 1. 対象書籍レベル＆全50問の分割構成

- **参照書籍**: `日本の中学1〜3年生レベル（英検5級〜3級相当）オリジナル問題（特定書籍なし。学年配分：中1 約16〜17問／中2 約17問／中3 約16〜17問）`
- **想定語彙・文法範囲**: 中1: be動詞・一般動詞・疑問詞・進行形・can・過去形 / 中2: 未来表現・助動詞・不定詞・動名詞・接続詞・比較・受動態 / 中3: 現在完了・関係代名詞・分詞・間接疑問文・仮定法基礎
- **総問題数**: **ちょうど50問**（1プレイで全50問からランダム10問を出題し、10問回答で終了）
- **著作権遵守**: 書籍例文の直接転載は禁止し、同等の文法・語彙レベルのオリジナル問題を作成する。

コンテキスト消費を抑えるため、全50問を **10問×5ファイル** に分割管理します。

| ファイル名 | モード（`mode`） | ID範囲 | 件数 | エビ先生の音声役割 |
| :--- | :--- | :--- | :---: | :--- |
| `src/data/questions/quiz_01.json` | `quiz` | `Q-001`〜`Q-010` | 10問 | 日本語台詞＋解答後のお手本英語 |
| `src/data/questions/quiz_02.json` | `quiz` | `Q-011`〜`Q-020` | 10問 | 日本語台詞＋解答後のお手本英語 |
| `src/data/questions/quiz_03.json` | `quiz` | `Q-021`〜`Q-030` | 10問 | 日本語台詞＋解答後のお手本英語 |
| `src/data/questions/quiz_04.json` | `quiz` | `Q-031`〜`Q-040` | 10問 | 日本語台詞＋解答後のお手本英語 |
| `src/data/questions/listen_01.json` | `listening` | `L-001`〜`L-010` | 10問 | **英語の問題音声を発話**＋日本語解説 |
| **合計** | **quiz 40 / listening 10** | — | **50問** | **日英統一の綺麗で可愛いボイス** |

## 2. 4択の「文字数バレ」防止ルール（必須基準）

1. **文字数・語数の均等化**:
   - 英語選択肢：`minLen >= 10` のとき `maxLen / minLen <= 1.35`、`minLen < 10` のとき `maxLen - minLen <= 4`、かつ語数差 `<= 2`。
   - 日本語選択肢：`maxLen / minLen <= 1.30`。
2. **正解の極端順位禁止（全50問集計）**: 正解が単独最長・単独最短となる割合をそれぞれ **30%（15問）以下** に抑える。
3. **文法・品詞・表記の統一**: 品詞・時制・冠詞・末尾ピリオド・大文字開始を4択で揃え、正解だけに補足括弧を入れない。
4. **もっともらしい誤答設計**: 類義語・音の似た語・文中の単語に引っ張られる誤答を混ぜる。

## 3. 問題データ JSON スキーマ（サンプル）

```json
{
  "id": "L-001",
  "mode": "listening",
  "unit": "日常会話・道案内",
  "difficulty": 2,
  "promptJa": "エビ先生の英語を聞いて、最も自然な返答を選んでください。",
  "questionText": null,
  "audioTextEn": "Could you tell me how to get to the nearest station?",
  "audioUrlEn": "/audio/en/L-001.mp3",
  "transcriptEn": "Could you tell me how to get to the nearest station?",
  "transcriptJa": "最寄りの駅への行き方を教えていただけますか？",
  "choices": [
    { "id": "c1", "text": "Go straight for two blocks and turn left.", "isCorrect": true },
    { "id": "c2", "text": "The train leaves from platform three soon.", "isCorrect": false },
    { "id": "c3", "text": "I bought a round-trip ticket this morning.", "isCorrect": false },
    { "id": "c4", "text": "It usually takes ten minutes by taxi now.", "isCorrect": false }
  ],
  "explanationJa": "道を尋ねる 'how to get to ...' に対する道案内が正解です。駅や電車の単語に引っ張られず疑問の意図を聞き取りましょう。",
  "ebiDialogueCorrectJa": "ばっちり聞き取れましたね！道案内の定番表現をしっかり押さえられていますよ。",
  "ebiDialogueWrongJa": "駅や電車の単語に少し引っ張られましたね。最初の 'how to get to' に注目してみましょう。"
}
```

### 必須・任意フィールド

| フィールド | 型 | 必須 | 説明 |
| :--- | :--- | :--- | :--- |
| `id` / `mode` / `unit` / `difficulty` | string / enum / 1-3 | 必須 | 一意ID、`quiz` または `listening`、単元名、難易度 |
| `promptJa` / `questionText` | string / string\|null | 必須 | 指示文、`quiz` 時の英文（`listening` 時は `null`） |
| `audioTextEn` / `audioUrlEn` | string | 必須 | 英語発話テキストと `/audio/en/<id>.mp3` |
| `transcriptEn` / `transcriptJa` | string | 必須 | 解答後に表示する英文スクリプトと和訳 |
| `choices` | Choice[4] | 必須 | ちょうど4件、うち `isCorrect: true` は1件のみ |
| `explanationJa` | string | 必須 | 解答後の解説テキスト |
| `ebiDialogueIntroJa` / `CorrectJa` / `WrongJa` | string | 任意 | 問題固有台詞（未指定時は共通台詞マスタを使用） |

## 4. 自動バリデーションスクリプト仕様（`scripts/validate_questions.mjs`）

`npm run validate:questions` で以下を検証し、**コンテキスト節約のため標準出力はサマリーと違反IDのみ** に抑えます。

1. **総数・配分チェック**: 5ファイル合計で **ちょうど50問（`quiz`: 40問、`listening`: 10問）**、各ファイル10問、ID重複ゼロ。
2. **4択構造・文字数バランスチェック**: 4択数、正解1件、文字数比・語数差・表記統一・全体の最長/最短率（30%以下）。
3. **音声テキスト必須チェック**: 全50問で `audioTextEn` が空でないこと。
4. **出力形式例**:
   - 成功時：`PASS: 50/50 questions valid (quiz: 40, listening: 10, longestCorrect: 22%, shortestCorrect: 18%)`
   - 失敗時：`FAIL: 2 errors` ＋ 違反した問題IDと理由の1行リストのみ出力。
