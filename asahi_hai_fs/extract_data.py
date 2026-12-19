#!/usr/bin/env python3
"""第78回 朝日杯FS 期待値シミュレーター：Excel → race_data.json 抽出 ＆ 単一HTMLビルド

使い方:
    python3 extract_data.py [Excelパス]

出力:
    race_data.json        … HTMLへ埋め込む構造化データ（シート01・06・08）
    excel_reference.json  … 検算用のExcel計算結果（シート02・03、HTMLには埋め込まない）
    asahi_hai_fs_sim.html … sim_template.html に engine.js と race_data.json をインライン化した最終成果物
"""
import glob
import json
import os
import sys
from collections import Counter

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_XLSX = "2026_朝日杯FS_予想家統合独自オッズ期待値分析 のコピー.xlsx"

S01 = "01_基本設定・現実オッズ入力"
S02 = "02_総合ダッシュボード・3種期待値"
S03 = "03_乖離・歪み数学分析"
S06 = "06_全予想家データ明細"
S08 = "08_買う前確認・レース後検証"

# B4:B14 の基本パラメータ（行番号 → JSONキー）
PARAM_ROWS = [
    (4, "payoutRate"), (5, "weightMain"), (6, "weightCompare"), (7, "convMode"),
    (8, "epsilon"), (9, "tau"), (10, "useNegative"), (11, "excludeDuplicate"),
    (12, "buyThreshold"), (13, "holdThreshold"), (14, "zThreshold"),
]


def find_xlsx():
    if len(sys.argv) > 1:
        return sys.argv[1]
    p = os.path.join(HERE, DEFAULT_XLSX)
    if os.path.exists(p):
        return p
    cands = sorted(glob.glob(os.path.join(HERE, "*.xlsx")))
    if not cands:
        sys.exit("ERROR: Excelファイルが見つかりません")
    return cands[0]


def find_row(ws, col, label, start=1, end=80):
    """col列で label と一致するセルの行番号を返す（表の位置ずれに強くするためラベル検索）"""
    for r in range(start, end + 1):
        v = ws.cell(r, col).value
        if isinstance(v, str) and v.strip() == label:
            return r
    raise ValueError(f"ラベル '{label}' が見つかりません")


def read_table(ws, header_row, max_rows=20):
    """header_row の直下から A列が空になるまで (A, B, ...) を読む"""
    rows = []
    r = header_row + 1
    while r <= header_row + max_rows:
        a = ws.cell(r, 1).value
        if a is None or str(a).strip() == "":
            break
        rows.append([ws.cell(r, c).value for c in range(1, 5)])
        r += 1
    return rows


def num(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return int(v) if float(v).is_integer() else float(v)
    raise ValueError(f"数値ではありません: {v!r}")


def extract_sheet01(ws):
    params = {}
    for row, key in PARAM_ROWS:
        params[key] = num(ws.cell(row, 2).value)

    hr = find_row(ws, 1, "統一Tier")
    tier_points, tier_symbols, tier_defs, tier_order = {}, {}, {}, []
    for tier, sym, define, pts in read_table(ws, hr):
        tier_points[tier] = num(pts)
        tier_symbols[tier] = sym
        tier_defs[tier] = define
        tier_order.append(tier)

    hr = find_row(ws, 1, "予想家属性")
    category_weights = {str(a): num(b) for a, b, *_ in read_table(ws, hr)}
    hr = find_row(ws, 1, "スタンス（鮮度）")
    stance_weights = {str(a): num(b) for a, b, *_ in read_table(ws, hr)}

    horses = []
    for r in range(1, 60):
        no = ws.cell(r, 6).value
        if isinstance(no, (int, float)) and not isinstance(no, bool) and 1 <= no <= 18:
            horses.append({
                "horseNo": int(no),
                "frameNo": int(ws.cell(r, 7).value),
                "horseName": str(ws.cell(r, 8).value).strip(),
                "initialOdds": num(ws.cell(r, 9).value),
            })
    horses.sort(key=lambda h: h["horseNo"])

    meta = {"title": str(ws.cell(1, 1).value or "").replace("基本設定・現実オッズ入力", "").strip()}
    for r in range(1, 60):
        v = ws.cell(r, 6).value
        if isinstance(v, str):
            if v.startswith("出典"):
                meta["source"] = v.strip()
            elif v.startswith("公式時刻"):
                meta["officialTime"] = v.strip()
            elif "前日売り" in v or "締切直前" in v:
                meta["note"] = v.strip()
    # 公式時刻（例：2026-12-20 00:17:22）だけを取り出す
    ot = meta.get("officialTime", "")
    if "：" in ot:
        meta["oddsTime"] = ot.split("：", 1)[1].split("（")[0].strip()
    return params, tier_points, tier_symbols, tier_defs, tier_order, category_weights, stance_weights, horses, meta


def extract_sheet06(ws):
    hdr = [c.value for c in ws[3]]
    assert hdr[0] == "evaluator_id" and hdr[9] == "統一Tier", f"06の見出しが想定外: {hdr[:10]}"
    recs = []
    for row in ws.iter_rows(min_row=4, values_only=True):
        if row[0] is None:
            continue
        recs.append({
            "evaluatorId": str(row[0]),
            "channel": str(row[1] or ""),
            "evaluatorName": str(row[2] or ""),
            "category": str(row[3]),
            "stance": str(row[4]),
            "isDuplicate": int(row[5] or 0),
            "horseNo": int(row[6]),
            "rawLabel": str(row[8] or ""),
            "tier": str(row[9]),
            "rainMention": str(row[17] or "言及なし"),
            "reason": str(row[18] or ""),
            "_horseName": str(row[7] or ""),   # 照合用（JSONには残さない）
            "_weighted": row[16],              # Excel加重点（照合用）
        })
    return recs


def extract_sheet08(ws):
    hr = find_row(ws, 1, "No.")
    items = []
    for r in range(hr + 1, hr + 10):
        a = ws.cell(r, 1).value
        b = ws.cell(r, 2).value
        if isinstance(a, (int, float)) and b:
            items.append(str(b).strip())
        elif items:
            break
    return items


def extract_reference(wb):
    """シート02・03の計算結果を見出し名つきで取得（検算用）"""
    ref = {"dashboard": [], "analysis": [], "kpi": {}}
    for sheet, key in ((S02, "dashboard"), (S03, "analysis")):
        ws = wb[sheet]
        hdr = [c.value for c in ws[4]]
        for r in range(5, 23):
            vals = [ws.cell(r, c + 1).value for c in range(len(hdr))]
            ref[key].append({str(h): v for h, v in zip(hdr, vals) if h is not None})
    ws = wb[S02]
    for r in range(24, 40):
        label, v = ws.cell(r, 1).value, ws.cell(r, 3).value
        if label and v is not None:
            ref["kpi"][str(label)] = v
    return ref


def build_html(data):
    tpl_path = os.path.join(HERE, "sim_template.html")
    eng_path = os.path.join(HERE, "engine.js")
    with open(tpl_path, encoding="utf-8") as f:
        tpl = f.read()
    with open(eng_path, encoding="utf-8") as f:
        engine = f.read()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    assert "/*__ENGINE__*/" in tpl and "/*__RACE_DATA__*/" in tpl
    html = tpl.replace("/*__ENGINE__*/", engine).replace("/*__RACE_DATA__*/", payload)
    out = os.path.join(HERE, "asahi_hai_fs_sim.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out, len(html.encode("utf-8"))


def main():
    path = find_xlsx()
    wb = openpyxl.load_workbook(path, data_only=True)
    (params, tier_points, tier_symbols, tier_defs, tier_order,
     cat_w, stance_w, horses, meta) = extract_sheet01(wb[S01])
    recs = extract_sheet06(wb[S06])
    checklist = extract_sheet08(wb[S08])

    # ---- 整合性チェック ----
    names = {h["horseNo"]: h["horseName"] for h in horses}
    assert len(horses) == 18, f"出走馬数が18ではありません: {len(horses)}"
    assert len(recs) == 518, f"明細件数が518ではありません: {len(recs)}"
    for r in recs:
        assert r["tier"] in tier_points, f"未知のTier: {r['tier']}"
        assert r["category"] in cat_w, f"未知の属性: {r['category']}"
        assert r["stance"] in stance_w, f"未知のスタンス: {r['stance']}"
        assert names[r["horseNo"]] == r["_horseName"], f"馬名不一致: {r}"
    ev_ids = {r["evaluatorId"] for r in recs}
    keys = Counter(f"{r['evaluatorId']}|{r['horseNo']}" for r in recs)
    dup_rows = sum(r["isDuplicate"] for r in recs)
    assert len(checklist) == 5, f"チェックリストが5項目ではありません: {len(checklist)}"
    for r in recs:
        r.pop("_horseName")
        r.pop("_weighted")

    data = {
        "meta": meta,
        "params": params,
        "tierOrder": tier_order,
        "tierPoints": tier_points,
        "tierSymbols": tier_symbols,
        "tierDefs": tier_defs,
        "categoryWeights": cat_w,
        "stanceWeights": stance_w,
        "horses": horses,
        "evaluations": recs,
        "checklist": checklist,
    }
    with open(os.path.join(HERE, "race_data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, "excel_reference.json"), "w", encoding="utf-8") as f:
        json.dump(extract_reference(wb), f, ensure_ascii=False, indent=1)
    out, size = build_html(data)

    # ---- 要約（20行以内） ----
    print(f"[source] {os.path.basename(path)}")
    print(f"[meta] {meta.get('title')} / オッズ時刻 {meta.get('oddsTime')}")
    print(f"[params] " + ", ".join(f"{k}={v}" for k, v in params.items()))
    print(f"[tier] " + ", ".join(f"{t}({tier_symbols[t]})={tier_points[t]}" for t in tier_order))
    print(f"[weights] 属性{len(cat_w)}種 / 鮮度{len(stance_w)}種")
    print(f"[horses] 18頭 / 前日オッズ範囲 {min(h['initialOdds'] for h in horses)}〜{max(h['initialOdds'] for h in horses)}")
    print(f"[evaluations] {len(recs)}件 / 予想家 {len(ev_ids)}名 / 照合キー {len(keys)}ユニーク（重複組 {sum(1 for v in keys.values() if v > 1)}） / 重複フラグ {dup_rows}件")
    print(f"[checklist] {len(checklist)}項目")
    print(f"[output] race_data.json, excel_reference.json, {os.path.basename(out)} ({size/1024:.1f} KB)")


if __name__ == "__main__":
    main()
