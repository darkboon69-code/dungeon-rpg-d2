#!/usr/bin/env python3
"""ETL: ローカルCSV -> 阪神(09)芝1600m(2024-2026)限定の races.tsv / results.tsv。
使い方: python3 scripts/etl_hanshin1600.py --pilot | --years 2024-2026 [--root DIR] [--input-dir DIR]"""
import argparse, json, sys
from collections import Counter, OrderedDict
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
from adapters.csv_adapter import read_dir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true", help="直近1開催(年+開催回)のみ出力")
    ap.add_argument("--years", default="2024-2026")
    ap.add_argument("--root"); ap.add_argument("--input-dir"); ap.add_argument("--include-dummy", action="store_true", help="DUMMY_*.csv も読む(動作確認用)")
    a = ap.parse_args()
    root = root_dir(a.root)
    cfg = load_json(root / "config/schema_config.json")
    y0, y1 = map(int, a.years.split("-"))
    sc = cfg["scope"]
    rows, info = read_dir(a.input_dir or root / "data/raw/csv", root / "config/csv_column_map.json", a.include_dummy)
    (root / "state/logs").mkdir(parents=True, exist_ok=True)
    (root / "state/logs/csv_adapter.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    if not rows:
        print("ERROR: 入力CSVが0行です。data/raw/csv/ を確認してください。"); sys.exit(2)
    have = set().union(*[set(r) for r in rows])
    need = ["race_date", "surface", "distance", "race_no", "horse_no", "finish_pos", "horse_name"]
    miss = [k for k in need if k not in have]
    if "venue" not in have and "jyo_code" not in have:
        miss.append("venue|jyo_code")
    if "race_id" not in have and not {"kai", "day"} <= have:
        miss.append("race_id|(kai+day)")
    if miss:
        print("ERROR: 必須列が見つかりません:", miss)
        print("未対応見出し(先頭20):", info["unmapped"][:20])
        print("config/csv_column_map.json に見出しを追記してください。"); sys.exit(2)

    bl = load_bloodline(root / cfg["files"]["bloodline_master"])
    aliases = cfg["breeder_aliases"]; pt = cfg["pace_thresholds"]
    pre, post, cl = cfg["era_flag"]["PRE_RENO"], cfg["era_flag"]["POST_RENO"], cfg["closure_period"]
    D = lambda s: date.fromisoformat(s)
    excl = {k: set() for k in ("year", "venue", "surface", "distance", "status", "closure_anomaly", "bad_key")}
    kyoto = set()
    groups = OrderedDict()
    for r in rows:
        d = parse_date(r.get("race_date"))
        vn = name(r.get("venue")); code = nfkc(r.get("jyo_code")).zfill(2) if nfkc(r.get("jyo_code")) else ""
        if vn == UNKNOWN and code: vn = next((k for k, v in JYO.items() if v == code), UNKNOWN)
        if not code and vn in JYO: code = JYO[vn]
        rid = nfkc(r.get("race_id"))
        if not rid and d and code and to_int(r.get("kai")) and to_int(r.get("day")) and to_int(r.get("race_no")):
            rid = f"{d.year}{code}{int(r['kai']):02d}{int(r['day']):02d}{int(r['race_no']):02d}"
        key = rid or f"?{r['_source']}"
        if not d or not rid:
            excl["bad_key"].add(key); continue
        surf, dist = parse_surface(r.get("surface")), to_int(r.get("distance")).strip()
        if vn == "京都" and surf == "芝" and dist == "1600" and y0 <= d.year <= y1:
            kyoto.add(rid)
        if not (y0 <= d.year <= y1): excl["year"].add(rid); continue
        if not (code == sc["jyo_code"] and vn == sc["venue_name"]) or (len(rid) == 12 and rid[4:6] != sc["jyo_code"]):
            excl["venue"].add(rid); continue
        if surf != sc["surface"]: excl["surface"].add(rid); continue
        if dist != str(sc["distance"]): excl["distance"].add(rid); continue
        if any(s in nfkc(r.get("race_status")) for s in sc["exclude_status"]): excl["status"].add(rid); continue
        if D(cl["start"]) <= d <= D(cl["end"]): excl["closure_anomaly"].add(rid); continue
        era = ("PRE_RENO" if D(pre["start"]) <= d <= D(pre["end"]) else
               "POST_RENO" if D(post["start"]) <= d <= D(post["end"]) else None)
        if era is None: excl["year"].add(rid); continue
        groups.setdefault(rid, {"d": d, "era": era, "rows": []})["rows"].append(r)

    if a.pilot and groups:
        kaikey = lambda rid: (rid[:4], rid[6:8])
        latest = max(kaikey(r) for r in groups)
        groups = OrderedDict((k, v) for k, v in groups.items() if kaikey(k) == latest)

    races, results, unk = [], [], Counter()
    for rid, g in groups.items():
        f = g["rows"][0]; d = g["d"]
        kai, day = to_int(f.get("kai")), to_int(f.get("day"))
        kinfo = f"{kai}回阪神{day}日" if kai and day else (f"{int(rid[6:8])}回阪神{int(rid[8:10])}日" if len(rid) == 12 else UNKNOWN)
        f3, l3 = to_float(f.get("first_3f")), to_float(f.get("last_3f_race"))
        pace = text(f.get("pace_type"))
        if pace == UNKNOWN and f3 and l3 and pt["diff_H_max"] is not None and pt["diff_S_min"] is not None:
            df = float(f3) - float(l3)
            pace = "H" if df <= pt["diff_H_max"] else "S" if df >= pt["diff_S_min"] else "M"
        rn = to_int(f.get("race_no")) or (str(int(rid[10:12])) if len(rid) == 12 else "")
        races.append({"race_id": rid, "race_date": d.isoformat(), "venue": "阪神", "kaisai_info": kinfo,
            "race_no": rn, "race_name": text(f.get("race_name")), "grade_class": text(f.get("grade_class")),
            "age_sex_cond": text(f.get("age_sex_cond")), "course_type": sc["course_type"],
            "rail_position": text(f.get("rail_position")), "kaisai_week": to_int(f.get("kaisai_week")),
            "weather": text(f.get("weather")), "going": text(f.get("going")),
            "cushion_value": to_float(f.get("cushion_value")), "moisture_goal": to_float(f.get("moisture_goal")),
            "field_size": to_int(f.get("field_size")) or str(len(g["rows"])), "first_3f": f3, "last_3f_race": l3,
            "pace_type": pace, "era_flag": g["era"], "source_url": f["_source"]})
        for r in g["rows"]:
            fp, fpn = finish_pos(r.get("finish_pos"))
            sec, tstr = parse_time(r.get("finish_time_str"))
            pop = to_int(r.get("popularity"))
            sire, dsire = name(r.get("sire")), name(r.get("dam_sire"))
            br = breeder_norm(r.get("breeder"), aliases)
            prev = to_int(r.get("prev_distance"))
            gc = text(f.get("grade_class"))
            dct = UNKNOWN
            if gc == "新馬": dct = "初出走"
            elif prev: dct = "短縮" if int(prev) > 1600 else "延長" if int(prev) < 1600 else "同距離"
            res = {"race_id": rid, "finish_pos": fp, "finish_pos_num": fpn,
                "bracket_no": to_int(r.get("bracket_no")), "horse_no": to_int(r.get("horse_no")),
                "horse_name": name(r.get("horse_name")), "sex_age": name(r.get("sex_age")),
                "weight_carried": to_float(r.get("weight_carried")), "jockey_name": name(r.get("jockey_name")),
                "trainer_name": name(r.get("trainer_name")), "stable_area": name(r.get("stable_area")),
                "finish_time_sec": sec, "finish_time_str": tstr, "margin": text(r.get("margin")),
                "passing_order": text(r.get("passing_order")), "running_style": name(r.get("running_style")),
                "last_3f": to_float(r.get("last_3f")), "last_3f_rank": to_int(r.get("last_3f_rank")),
                "win_odds": to_float(r.get("win_odds")), "popularity": pop, "pop_tier": pop_tier(pop, cfg["pop_tiers"]),
                "horse_weight": to_int(r.get("horse_weight")), "weight_diff": to_int(r.get("weight_diff")),
                "sire": sire, "sire_line": bl.get(sire, UNKNOWN), "dam_sire": dsire, "dam_sire_line": bl.get(dsire, UNKNOWN),
                "family_no": name(r.get("family_no")), "breeder": br,
                "breeder_group": breeder_group(br, r.get("breeder_country"), cfg["breeder_groups"]),
                "owner": name(r.get("owner")), "prev_distance": prev, "dist_change_type": dct,
                "prev_venue": name(r.get("prev_venue"))}
            for k in ("sire_line", "dam_sire_line", "breeder", "jockey_name", "trainer_name", "owner", "family_no"):
                unk[k] += res[k] == UNKNOWN
            results.append(res)
        unk["cushion_value"] += races[-1]["cushion_value"] == ""

    out = root / "data/processed"; out.mkdir(parents=True, exist_ok=True)
    write_tsv(out / "races.tsv", RACE_COLS, races); write_tsv(out / "results.tsv", RESULT_COLS, results)
    unreg = sorted({r["sire"] for r in results if r["sire"] != UNKNOWN and r["sire_line"] == UNKNOWN} |
                   {r["dam_sire"] for r in results if r["dam_sire"] != UNKNOWN and r["dam_sire_line"] == UNKNOWN})
    yc = Counter(r["race_id"][:4] for r in races)
    summ = {"phase": "Phase1_pilot" if a.pilot else "Phase2_ETL", "status": "DONE",
            "processed_races": len(races), "processed_runners": len(results), "races_by_year": dict(yc),
            "excluded_kyoto_races": len(kyoto), "excluded": {k: len(v) for k, v in excl.items()},
            "unknown_fields_count": dict(unk), "unregistered_sires": len(unreg),
            "input_files": info["files"], "dummy_input": any(x.get("dummy") for x in info["files"]), "artifacts": ["data/processed/races.tsv", "data/processed/results.tsv"]}
    (root / "state").mkdir(exist_ok=True)
    (root / "state/etl_summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    (root / "state/unregistered_sires.json").write_text(json.dumps(unreg, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summ[k] for k in ("phase", "processed_races", "processed_runners", "races_by_year",
                      "excluded_kyoto_races", "excluded", "unknown_fields_count", "unregistered_sires")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
