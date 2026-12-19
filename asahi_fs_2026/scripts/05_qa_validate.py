"""Phase 4: LibreOffice で数式を再計算し QA-01〜QA-08 を自動検証（stdout 20行以内・詳細は logs/qa_report.txt）"""
import json, pathlib, subprocess, sys, zipfile, shutil, datetime
from openpyxl import load_workbook
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "scripts"))
from config import XLSX
recs = json.load(open(ROOT / "data/extracted_evaluations.json"))
master = json.load(open(ROOT / "data/master_horses.json")); NAME = {h["horse_no"]: h["horse_name"] for h in master["horses"]}
ms = json.load(open(ROOT / "data/model_summary.json"))
S2, S3, S6 = "02_総合ダッシュボード・3種期待値", "03_乖離・歪み数学分析", "06_全予想家データ明細"
rep, res = [], {}

# ---- LibreOffice 再計算 ----
rc = ROOT / "logs/recalc"; shutil.rmtree(rc, ignore_errors=True); rc.mkdir(parents=True)
subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(rc), str(ROOT / XLSX)],
               stdout=open(ROOT / "logs/soffice.log", "w"), stderr=subprocess.STDOUT, timeout=300)
wb = load_workbook(rc / pathlib.Path(XLSX).name, data_only=True)

# QA-01 他レース・非出走馬の除外
BAN = ["フィリオソラーレ", "ジョイフルニュース", "マスターソアラ", "ミアネーロ", "タイセイボーグ", "ラルコ", "イヌボウノウタゴエ",
       "マーゴットバディ", "ミラビリスマジック", "マノワール", "ピエマンソン", "フェリチタ", "ターコイズ", "ベテルギウス", "タイパ競馬",
       "明日の狙い目", "コールドムーン"]
ws6 = wb[S6]; rows6 = [r for r in ws6.iter_rows(min_row=4, values_only=True) if r[0]]
hits = [(r[0], b) for r in rows6 for b in BAN if any(b in str(v) for v in r if v is not None)]
hits += [(x["evaluator_id"], "No.4#7") for x in recs if x["source_file"] == "朝日杯FS No.4.md" and x["video_no"] == 7]
res["QA-01"] = not hits; rep.append(f"QA-01 除外対象ヒット {len(hits)} 件 {hits[:5]}")

# QA-02 18頭マスタ整合
bad = [r[0] for r in rows6 if not (isinstance(r[6], int) and 1 <= r[6] <= 18 and r[7] == NAME.get(r[6]))]
yure = [r[0] for r in rows6 if r[7] in ("カレカハウ",)]
res["QA-02"] = not bad and not yure and len(rows6) == len(recs)
rep.append(f"QA-02 マスタ不一致 {len(bad)} / 表記ゆれ残存 {len(yure)} / 明細行 {len(rows6)}=JSON {len(recs)}")

# QA-03 38動画網羅（evaluator_id の CH番号と元ファイル）
vids = {(r[19], r[0].split("_")[0]) for r in rows6}
per = {f: sum(1 for v in vids if v[0] == f) for f in ("朝日杯No.1.md", "朝日杯No.2.md", "朝日杯No.3.md", "朝日杯FS No.4.md")}
res["QA-03"] = len(vids) == 38 and list(per.values()) == [9, 11, 12, 6]
rep.append(f"QA-03 動画数 {len(vids)}（{per}）評価者 {len({r[0] for r in rows6})} 名")

# QA-04 確率正規化
ws2, ws3 = wb[S2], wb[S3]
sm = sum(ws2[f"G{r}"].value for r in range(5, 23)); sq = sum(ws2[f"M{r}"].value for r in range(5, 23))
sp = sum(ws2[f"O{r}"].value for r in range(5, 23))
res["QA-04"] = all(abs(s - 1) <= 1e-4 for s in (sm, sq, sp)); rep.append(f"QA-04 Σm={sm:.6f} Σq={sq:.6f} Σp={sp:.6f}")

# QA-05 Python検算 vs Excel（再計算後）
cols2 = {"S": "D", "m": "G", "own_odds": "H", "own_rank": "I", "real_odds": "J", "real_rank": "K", "q_raw": "L", "q": "M",
         "D_ratio": "N", "p": "O", "int_odds": "P", "EV_own": "Q", "EV_real": "R", "EV_int": "S", "EV_int_cmp": "T"}
cols3 = {"delta_p": "F", "L": "G", "k_KL": "H", "js": "J", "Z": "K", "w_min": "M"}
maxerr, worst, judge_ng = 0.0, None, []
for d in ms["horses"]:
    r = 4 + d["horse_no"]
    for key, col in list(cols2.items()) + [(k, v) for k, v in cols3.items()]:
        ws = ws2 if key in cols2 else ws3; xv = ws[f"{col}{r}"].value; pv = d[key]
        if pv is None: ok = xv == "対象外"; e = 0 if ok else 1
        else: e = abs(float(xv) - pv)
        if e > maxerr: maxerr, worst = e, (d["horse_no"], key, xv, pv)
    if ws2[f"U{r}"].value != d["judge"]: judge_ng.append(d["horse_no"])
kl_x, js_x = ws3["H23"].value, ws3["J23"].value
e_kpi = max(abs(kl_x - ms["kpi"]["D_KL"]), abs(js_x - ms["kpi"]["D_JS"]))
res["QA-05"] = maxerr < 1e-3 and e_kpi < 1e-3 and not judge_ng
rep.append(f"QA-05 最大誤差 {maxerr:.2e}（{worst}）KPI誤差 {e_kpi:.2e} 判定不一致 {judge_ng}")

# QA-06 数式エラーゼロ
ERR = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "Err:", "#NULL!")
errs = [(ws.title, c.coordinate, c.value) for ws in wb.worksheets for row in ws.iter_rows() for c in row
        if isinstance(c.value, str) and c.value.startswith(ERR)]
nform = sum(1 for ws in load_workbook(ROOT / XLSX).worksheets for row in ws.iter_rows() for c in row
            if isinstance(c.value, str) and c.value.startswith("="))
res["QA-06"] = not errs; rep.append(f"QA-06 エラーセル {len(errs)} {errs[:5]} / 数式セル総数 {nform}")

# QA-07 比較図
cq = json.load(open(ROOT / "logs/chart_qa.json"))
pngs = ["chart01_odds_scatter.png", "chart02_prob_comparison.png", "chart03_distortion_zscore.png", "chart04_ev_3types.png"]
exist = all((ROOT / "charts" / p).exists() for p in pngs)
media = [n for n in zipfile.ZipFile(ROOT / XLSX).namelist() if n.startswith("xl/media/")]
ncharts = len([n for n in zipfile.ZipFile(ROOT / XLSX).namelist() if n.startswith("xl/charts/chart")])
clean = all(cq["charts"][p]["label_overlaps"] == 0 and cq["charts"][p]["missing_glyph_warnings"] == 0 for p in pngs) and cq["font_found"]
res["QA-07"] = exist and len(media) >= 4 and clean
rep.append(f"QA-07 PNG {sum((ROOT/'charts'/p).exists() for p in pngs)}/4 埋込画像 {len(media)} ネイティブチャート {ncharts} 重なり/文字欠け0={clean} font={cq['font']}")

# QA-08 コンテキスト節約ルール
prog_p = ROOT / "data/progress.json"; prog = json.load(open(prog_p))
ci = (ROOT / ".claudeignore").exists() and "data/*.json" in (ROOT / ".claudeignore").read_text()
prev_ok = all(prog.get(f"phase_{i}") == "completed" for i in range(4))
if ci and prev_ok and all(res.values()):
    prog["phase_4"] = "completed"; prog["status"] = "completed"
else:
    prog["phase_4"] = "error"
prog["qa_checked_at_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
json.dump(prog, open(prog_p, "w"), indent=1)
res["QA-08"] = ci and all(prog.get(f"phase_{i}") == "completed" for i in range(5))
rep.append(f"QA-08 .claudeignore={ci} progress={ {k: v for k, v in prog.items() if k.startswith('phase')} }")

with open(ROOT / "logs/qa_report.txt", "w") as f:
    f.write(f"QA report {prog['qa_checked_at_utc']} UTC\n")
    for k, line in zip(sorted(res), rep): f.write(f"[{'PASS' if res[k] else 'FAIL'}] {line}\n")
for k in sorted(res): print(f"{k}: {'PASS' if res[k] else 'FAIL'}")
print(f"総合: {'ALL PASS' if all(res.values()) else 'FAILあり'}（詳細 logs/qa_report.txt）")
