# 朝日杯FS 2026 予想家統合・独自オッズ＆期待値分析

成果物：`output/2026_朝日杯FS_予想家統合独自オッズ期待値分析.xlsx`（8シート・数式6,994セル・比較図4種）

## 実行順（オッズ更新時も同じ）
```
python3 scripts/00_setup_master.py      # Phase 0: 18頭マスタ＋netkeiba単勝オッズ取得
python3 scripts/01_parse_and_clean.py   # Phase 1: .md を1ファイルずつ分割・評価テーブルを元テキストと照合
python3 scripts/02_calc_models.py       # Phase 2: Python検算（model_summary.json）
python3 scripts/03_generate_charts.py   # Phase 3a: 比較図PNG（300dpi）
python3 scripts/04_build_excel.py       # Phase 3b: Excel生成
python3 scripts/05_qa_validate.py       # Phase 4: LibreOffice再計算 → QA-01〜08
```
Excel上でオッズ・パラメータ（黄色セル）を変えるだけでも数式は即時再計算されます（PNG図のみ 02→03→04 の再実行で更新）。

## 評価データについて
- `scripts/evaluation_table.py` が全86評価者・518評価の一次データ（元 .md の記載事実のみ）。
  `01_parse_and_clean.py` が各レコードの評価者名・馬名（または馬番）を元ファイルの該当動画セクション内で照合し、未検出があればエラーにします。
- Tier割当の解釈が分かれる箇所（例：○・▲併記→Tier3、当落線上→Tier0、HAMACHIの11番は△と「絶対に来ない馬」企画の2レコード）は明細シートの「元表記」で確認できます。
