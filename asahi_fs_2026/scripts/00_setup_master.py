"""Phase 0: 出走18頭マスタ・現実オッズ・進捗ファイルの生成（stdout 20行以内）"""
import json, sys, urllib.request, datetime, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA, LOGS = ROOT / "data", ROOT / "logs"
RACE_ID = "202609050611"  # 2026年 阪神5回6日 11R 朝日杯FS
HORSES = [(1,1,"ニシノフランケン"),(2,1,"ブルージェイ"),(3,2,"レゾルーティオ"),(4,2,"サトノハクマイ"),
 (5,3,"ブレイクソロ"),(6,3,"ロンドンガーズ"),(7,4,"ティフォシ"),(8,4,"イッペイ"),(9,5,"カレンハウ"),
 (10,5,"トウシンマジック"),(11,6,"ブラッドバローズ"),(12,6,"ラスゲアード"),(13,7,"シェフザーデ"),
 (14,7,"ボーデコール"),(15,8,"ホウキフジ"),(16,8,"レッドレヴェリー"),(17,8,"レッチュベルク"),(18,8,"ディープリメンバー")]
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱"
EXTRA_ALIAS = {9: ["カレカハウ"], 11: ["松山騎手騎乗の想定1番人気馬"]}

def build_master():
    horses = []
    for no, waku, name in HORSES:
        horses.append({"horse_no": no, "waku": waku, "horse_name": name,
                       "aliases": [CIRCLED[no-1] + name, name] + EXTRA_ALIAS.get(no, [])})
    alias_map = {a: h["horse_no"] for h in horses for a in h["aliases"]}
    excluded = {"フィリオソラーレ": "非出走馬（登録のみ）"}
    json.dump({"race": "第78回 朝日杯フューチュリティステークス", "date": "2026-12-20", "race_id": RACE_ID,
               "horses": horses, "alias_map": alias_map, "excluded_horses": excluded},
              open(DATA / "master_horses.json", "w"), ensure_ascii=False, indent=1)

def fetch_odds():
    src = LOGS / "netkeiba_odds_raw.log"
    try:
        url = f"https://race.netkeiba.com/api/api_get_jra_odds.html?race_id={RACE_ID}&type=1&action=update"
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()
        src.write_bytes(raw)
    except Exception as e:
        print(f"[WARN] オッズ取得失敗({e.__class__.__name__}) → 保存済みログを使用")
    d = json.loads(src.read_text())
    win = d["data"]["odds"]["1"]
    rows = []
    for no, _, name in HORSES:
        o = win.get(f"{no:02d}")
        rows.append({"horse_no": no, "horse_name": name,
                     "real_odds": float(o[0]) if o else None, "real_popularity": int(o[2]) if o else None})
    meta = {"source": f"netkeiba（race.netkeiba.com odds API, race_id={RACE_ID}）単勝",
            "official_datetime_jst": d["data"].get("official_datetime"), "status": d.get("status"),
            "fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "note": "前日売り時点の暫定オッズ。締切直前の最新オッズはExcel『01_基本設定・現実オッズ入力』の黄色セルへ上書き入力してください。"}
    json.dump({"meta": meta, "odds": rows}, open(DATA / "real_odds.json", "w"), ensure_ascii=False, indent=1)
    return meta, rows

if __name__ == "__main__":
    build_master()
    meta, rows = fetch_odds()
    missing = [r["horse_no"] for r in rows if r["real_odds"] is None]
    s = sum(0.8 / r["real_odds"] for r in rows if r["real_odds"])
    prog_p = DATA / "progress.json"
    prog = json.loads(prog_p.read_text()) if prog_p.exists() else {}
    prog["phase_0"] = "completed" if not missing else "error"
    json.dump(prog, open(prog_p, "w"), ensure_ascii=False, indent=1)
    print(f"master_horses.json: 18頭 / alias {sum(len(h[2])>0 for h in HORSES)}件")
    print(f"real_odds.json: 公式時刻 {meta['official_datetime_jst']} / 欠損 {missing or 'なし'}")
    print(f"Σq_raw = {s:.4f}  ({'OK' if 0.95 <= s <= 1.05 else 'WARN'} 95-105%)")
    print(f"phase_0: {prog['phase_0']}")
