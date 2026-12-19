"""Phase 1: 4つの .md を1ファイルずつ見出し単位で分割し、評価テーブルを元テキストと照合して
data/extracted_evaluations.json / data/exclusion_log.json を出力する（stdout 10行以内）。"""
import json, re, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from evaluation_table import EVALUATORS, EXCLUSIONS

FILES = {1: "朝日杯No.1.md", 2: "朝日杯No.2.md", 3: "朝日杯No.3.md", 4: "朝日杯FS No.4.md"}
EXPECTED_VIDEOS = {1: 9, 2: 11, 3: 12, 4: 6}
EXCLUDED_VIDEOS = {(4, 7)}
CAT = {"P": "プロ・記者", "Y": "YouTuber・分析系", "A": "AI・データ系", "E": "エンタメ・サイン・動物", "T": "テロップ紹介のみ"}
STAGE = {"F": "最終結論", "AP": "事前考察（枠順後）", "BP": "事前考察（枠順前）"}
RAIN = {"+": "プラス", "-": "マイナス", "": "言及なし"}
master = json.load(open(ROOT / "data/master_horses.json"))
NAME = {h["horse_no"]: h["horse_name"] for h in master["horses"]}
log = open(ROOT / "logs/01_parse.log", "w")

def split_sections(path):
    """見出し『## n.』単位に分割（n=0 は冒頭部）。1ファイルずつ読み込み、処理後に破棄する。"""
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"(?m)^## (\d+)\.\s*", text)
    secs = {0: parts[0]}
    for i in range(1, len(parts), 2):
        secs[int(parts[i])] = parts[i + 1]
    return secs

records, errors, exclusion_log, video_ids = [], [], [], set()
seen_person = set()
for f in sorted(FILES):                       # ← 逐次処理（同時に開かない）
    secs = split_sections(ROOT / "input" / FILES[f])
    vids = [v for v in secs if v > 0 and (f, v) not in EXCLUDED_VIDEOS]
    log.write(f"[{FILES[f]}] sections={sorted(secs)} target_videos={len(vids)}\n")
    if len(vids) != EXPECTED_VIDEOS[f]:
        errors.append(f"{FILES[f]}: 動画数 {len(vids)} != {EXPECTED_VIDEOS[f]}")
    for x in [x for x in EXCLUSIONS if x["file"] == f]:
        ok = x["evidence"] in secs.get(x["video"], "")
        exclusion_log.append({"source_file": FILES[f], "video_no": x["video"], "kind": x["kind"],
                              "target": x["target"], "detail": x["detail"], "evidence_found": ok})
        if not ok: errors.append(f"除外根拠未検出: {x['target']}")
    for ei, ev in enumerate([e for e in EVALUATORS if e["file"] == f]):
        sec = secs.get(ev["video"], "")
        if (f, ev["video"]) in EXCLUDED_VIDEOS: errors.append(f"除外動画に評価: {ev['name']}")
        if ev["name_check"] not in sec: errors.append(f"評価者名未検出: {FILES[f]}#{ev['video']} {ev['name_check']}")
        video_ids.add((f, ev["video"]))
        eid = f"CH{sum(EXPECTED_VIDEOS[k] for k in range(1, f)) + ev['video']:02d}_" \
              f"{sum(1 for e in EVALUATORS[:EVALUATORS.index(ev)] if e['file']==f and e['video']==ev['video'])+1:02d}"
        dup = ev["name"] in seen_person
        seen_person.add(ev["name"])
        for p in ev["picks"]:
            no, tier, raw, rain, reason = p[:5]
            raw_name = p[5] if len(p) > 5 else NAME[no]
            if raw_name not in sec:
                if re.search(rf"(?<![\d.:]){no}(?![\d.:点秒倍%])", sec):
                    log.write(f"WARN 馬番のみ表記で照合: {eid} {no}\n"); raw_name = "馬番のみ"
                else: errors.append(f"馬名未検出: {eid} {raw_name}")
            if len(reason) > 30: errors.append(f"根拠30字超: {eid} {no}")
            records.append({"evaluator_id": eid, "source_file": FILES[f], "video_no": ev["video"],
                "channel_name": ev["channel"], "evaluator_name": ev["name"], "category": CAT[ev["cat"]],
                "stance_stage": STAGE[ev["stage"]], "is_duplicate_person": dup, "horse_no": no,
                "horse_name": NAME[no], "raw_label": raw if raw_name == NAME[no] else f"{raw}（元表記：{raw_name}）",
                "tier": f"Tier{tier}" if tier else "Tier0", "rain_note": RAIN[rain], "reason_short": reason})
    del secs

json.dump(records, open(ROOT / "data/extracted_evaluations.json", "w"), ensure_ascii=False, indent=1)
json.dump(exclusion_log, open(ROOT / "data/exclusion_log.json", "w"), ensure_ascii=False, indent=1)
for e in errors: log.write("ERROR " + e + "\n")
n_eval = len({r["evaluator_id"] for r in records})
prog_p = ROOT / "data/progress.json"; prog = json.load(open(prog_p))
prog["phase_1"] = "completed" if not errors else "error"; json.dump(prog, open(prog_p, "w"), indent=1)
print(f"対象動画数: {len(video_ids)}（期待38）  内訳 " + " / ".join(
    f"No.{f}:{sum(1 for v in video_ids if v[0]==f)}" for f in FILES))
print(f"総評価者数: {n_eval}  総評価レコード数: {len(records)}  重複人物レコード: {sum(r['is_duplicate_person'] for r in records)}")
print(f"除外・補正ログ件数: {len(exclusion_log)}  照合エラー: {len(errors)}（詳細 logs/01_parse.log）")
print(f"phase_1: {prog['phase_1']}")
