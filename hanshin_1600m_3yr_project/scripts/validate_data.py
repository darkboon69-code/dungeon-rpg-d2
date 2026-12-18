#!/usr/bin/env python3
"""QA-01〜QA-07。結果は state/qa_report.json、標準出力は要約のみ。--sample N で突合用サンプル出力。"""
import argparse, json, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root"); ap.add_argument("--sample", type=int, default=0)
    a = ap.parse_args()
    root = root_dir(a.root); cfg = load_json(root / "config/schema_config.json")
    races = read_tsv(root / "data/processed/races.tsv"); res = read_tsv(root / "data/processed/results.tsv")
    sc, cl = cfg["scope"], cfg["closure_period"]
    etl = {}
    if (root / "state/etl_summary.json").exists(): etl = load_json(root / "state/etl_summary.json")
    chk = []
    add = lambda cid, ok, detail: chk.append({"id": cid, "pass": bool(ok), "detail": detail})
    bad1 = [r["race_id"] for r in races if not (sc["year_min"] <= int(r["race_date"][:4]) <= sc["year_max"]
            and r["venue"] == sc["venue_name"] and r["race_id"][4:6] == sc["jyo_code"])]
    add("QA-01", not bad1, {"violations": len(bad1), "examples": bad1[:5]})
    bad2 = [r["race_id"] for r in races if cl["start"] <= r["race_date"] <= cl["end"]]
    anom = etl.get("excluded", {}).get("closure_anomaly", 0)
    add("QA-02", not bad2, {"violations": len(bad2), "etl_closure_anomaly_races_excluded": anom,
                            "note": "anomaly>0は元データに休止期間の阪神レースがある(要確認)"})
    bad3 = [r["race_id"] for r in races if r["course_type"] != sc["course_type"]]
    add("QA-03", not bad3, {"violations": len(bad3)})
    dr = [k for k, v in Counter(r["race_id"] for r in races).items() if v > 1]
    dres = [k for k, v in Counter((r["race_id"], r["horse_no"]) for r in res).items() if v > 1]
    add("QA-04", not dr and not dres, {"dup_races": len(dr), "dup_results": len(dres), "examples": (dr + [list(x) for x in dres])[:5]})
    miss = Counter(); vals = {"", "nan", "none", "null"}
    for rows, cols, t in ((races, RACE_STR, "races"), (res, RESULT_STR, "results")):
        for r in rows:
            for c in cols:
                if r[c].strip().lower() in vals: miss[f"{t}.{c}"] += 1
    add("QA-05", not miss, {"violations": dict(miss)})
    unr = load_json(root / "state/unregistered_sires.json") if (root / "state/unregistered_sires.json").exists() else []
    cnt = {c: sum(r[c] == UNKNOWN for r in res) for c in ("sire_line", "dam_sire_line", "breeder")}
    add("QA-06", True, {"unknown_counts": cnt, "unregistered_sires_n": len(unr), "unregistered_sires_head": unr[:20]})
    n = Counter(r["race_id"] for r in res); diffs = []
    for r in races:
        fs = int(r["field_size"]) if r["field_size"] else -1
        if n.get(r["race_id"], 0) != fs: diffs.append([r["race_id"], fs, n.get(r["race_id"], 0)])
    orphan = [k for k in n if k not in {r["race_id"] for r in races}]
    add("QA-07", not orphan, {"field_size_diff_races": len(diffs), "diff_head": diffs[:10], "orphan_results": len(orphan),
                              "note": "頭数差分は警告のみ(取消・除外考慮)"})
    rep = {"dummy_input": etl.get("dummy_input", False), "status": "PASS" if all(c["pass"] for c in chk) else "FAIL", "races": len(races), "runners": len(res),
           "races_by_year": dict(Counter(r["race_date"][:4] for r in races)), "excluded_kyoto_races": etl.get("excluded_kyoto_races"),
           "checks": chk}
    (root / "state/qa_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"QA {rep['status']}{' (DUMMYデータ)' if rep['dummy_input'] else ''}  races={len(races)} runners={len(res)} kyoto_excluded={rep['excluded_kyoto_races']}")
    for c in chk: print(f" {c['id']} {'PASS' if c['pass'] else 'FAIL'} {json.dumps(c['detail'], ensure_ascii=False)[:150]}")
    if a.sample:
        by = {}
        for r in res: by.setdefault(r["race_id"], []).append(r)
        out = []
        for rc in sorted(races, key=lambda x: x["race_date"])[-a.sample:]:
            top = sorted([r for r in by.get(rc["race_id"], []) if r["finish_pos_num"]], key=lambda r: int(r["finish_pos_num"]))[:3]
            out.append({"date": rc["race_date"], "race": rc["race_name"], "top3": [
                {k: r[k] for k in ("finish_pos", "horse_name", "jockey_name", "sire", "dam_sire", "breeder", "popularity")} for r in top]})
        (root / "state/pilot_sample.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(0 if rep["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
