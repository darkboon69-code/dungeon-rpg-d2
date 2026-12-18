#!/usr/bin/env python3
"""公開ページから阪神芝1600m(2024-2026)の結果CSVを作る低負荷コレクタ。
- 全ページを data/raw/web_cache/ にキャッシュ(再実行で再取得しない)。リクエスト間隔 >= 3秒。403/429 で即停止。
- 取得できない項目は空欄のまま(推測・補完しない)。
使い方: python3 scripts/collect_netkeiba.py [--stage lists|races|horses|build|all] [--until YYYY-MM-DD]
"""
import argparse, csv, html, re, subprocess, sys, time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data/raw/web_cache"
OUT = ROOT / "data/raw/csv/netkeiba_hanshin_turf1600_2024_2026.csv"
UA = "personal-research-script (low-rate; contact: owner)"
INTERVAL = 3.0
PERIODS = [(date(2024, 1, 1), date(2024, 3, 31)), (date(2025, 3, 1), date(2026, 12, 31))]
_last = [0.0]


def fetch(url, cache_name):
    p = CACHE / cache_name
    if p.exists() and p.stat().st_size > 500:
        return p.read_bytes().decode("utf-8", errors="replace")
    CACHE.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        wait = INTERVAL - (time.time() - _last[0])
        if wait > 0: time.sleep(wait)
        r = subprocess.run(["curl", "-s", "-m", "30", "-A", UA, "-o", str(p), "-w", "%{http_code}", url],
                           capture_output=True, text=True)
        _last[0] = time.time()
        code = r.stdout.strip()
        if code == "200":
            return p.read_bytes().decode("utf-8", errors="replace")
        p.unlink(missing_ok=True)
        if code in ("403", "429", "503"):
            sys.exit(f"STOP: {url} -> HTTP {code}（アクセス制限の可能性。時間を置いて再開してください）")
        time.sleep(10 * (attempt + 1))
    sys.exit(f"STOP: {url} 取得失敗")


def txt(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")).strip()


def days():
    for a, b in PERIODS:
        d = a
        while d <= b:
            if d.weekday() in (5, 6, 0):  # 土日月(月=祝日開催)
                yield d
            d += timedelta(days=1)


def stage_lists(until):
    ids = {}
    for d in days():
        if d > until: break
        t = fetch(f"https://db.netkeiba.com/race/list/{d:%Y%m%d}/", f"list_{d:%Y%m%d}.html")
        for rid, dist in re.findall(r'/race/(\d{12})/".*?<div>\s*([^<\s]+?)<br', t, re.S):
            if rid[4:6] == "09" and dist == "芝1600m":
                ids[rid] = d.isoformat()
    return ids


def parse_race(rid):
    t = fetch(f"https://db.netkeiba.com/race/{rid}/", f"race_{rid}.html")
    title = html.unescape(re.search(r"<title>(.*?)</title>", t, re.S).group(1))
    name = title.split("｜")[0].strip()
    dia = txt(re.search(r"<diary_snap_cut>(.*?)</diary_snap_cut>", t, re.S).group(1))
    small = txt(re.search(r'<p class="smalltxt">(.*?)</p>', t, re.S).group(1))
    c = re.search(r"(芝|ダ|障)[^\d/]*?(\d{3,4})m", dia)
    w = re.search(r"天候 : (\S+)", dia); g = re.search(r"(?:芝|ダート|障害) : (\S+)", dia)
    m = re.match(r"(\d{4})年(\d+)月(\d+)日 (\d+)回(\S+?)(\d+)日目 (.*)", small)
    cond = m.group(7).split("(")[0].strip() if m else ""
    if "(G1)" in name or "(GI)" in name: cls = "G1"
    elif "(G2)" in name or "(GII)" in name: cls = "G2"
    elif "(G3)" in name or "(GIII)" in name: cls = "G3"
    elif "(L)" in name: cls = "L"
    elif "新馬" in cond: cls = "新馬"
    elif "未勝利" in cond: cls = "未勝利"
    elif re.search(r"([123])勝クラス", cond): cls = re.search(r"([123])勝クラス", cond).group(1) + "勝"
    elif "オープン" in cond or "(OP)" in name: cls = "OP"
    else: cls = ""
    tb = re.search(r"<table[^>]*race_table_01.*?</table>", t, re.S).group(0)
    rows = re.findall(r"<tr.*?</tr>", tb, re.S)
    head = [txt(x).replace(" ", "") for x in re.findall(r"<th.*?</th>", rows[0], re.S)]
    hcol = lambda key: next((i for i, h in enumerate(head) if h.startswith(key)), None)
    out = []
    for r in rows[1:]:
        cells = re.findall(r"<td.*?</td>", r, re.S)
        v = lambda key: txt(cells[hcol(key)]) if hcol(key) is not None and hcol(key) < len(cells) else ""
        hid = re.search(r"/horse/(\d+)", cells[hcol("馬名")])
        fin = v("着順"); fin = {"取": "取消", "除": "除外", "中": "中止", "失": "失格"}.get(fin, fin)
        fin = re.match(r"\d+", fin).group(0) if re.match(r"\d+", fin) else fin
        tr = v("調教師"); area = {"西": "栗東", "東": "美浦", "地": "地方", "外": "海外"}.get((re.match(r"\[(.)\]", tr) or [None, ""])[1], "")
        bw = re.match(r"(\d+)\(([+-]?\d+)\)", v("馬体重"))
        out.append({"horse_id": hid.group(1) if hid else "", "着順": fin, "枠番": v("枠番"), "馬番": v("馬番"), "馬名": v("馬名"),
                    "性齢": v("性齢"), "斤量": v("斤量"), "騎手": v("騎手"), "調教師": re.sub(r"^\[.\]\s*", "", tr), "所属": area,
                    "タイム": v("タイム"), "着差": v("着差"), "通過順": v("通過"), "上がり3F": v("上り"), "単勝オッズ": v("単勝"),
                    "人気": v("人気"), "馬体重": bw.group(1) if bw else "", "増減": bw.group(2) if bw else "", "馬主": v("馬主")})
    return {"name": name, "date": f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else "", "kai": m.group(4) if m else "",
            "venue": m.group(5) if m else "", "day": m.group(6) if m else "", "cond": cond, "cls": cls,
            "surf": c.group(1) if c else "", "dist": c.group(2) if c else "", "weather": w.group(1) if w else "",
            "going": g.group(1) if g else "", "rows": out}


def parse_horse(hid, upto_date):
    p = fetch(f"https://db.netkeiba.com/horse/{hid}/", f"horse_{hid}.html")
    q = fetch(f"https://db.netkeiba.com/horse/ped/{hid}/", f"ped_{hid}.html")
    prof = re.search(r"<table[^>]*db_prof_table.*?</table>", p, re.S).group(0)
    kv = {txt(a): txt(b) for a, b in re.findall(r"<th[^>]*>(.*?)</th>\s*<td[^>]*>(.*?)</td>", prof, re.S)}
    place = kv.get("産地", "")
    country = "日本" if re.search(r"(町|村|市|郡|道|県)$", place) else place
    bt = re.search(r"<table[^>]*blood_table.*?</table>", q, re.S).group(0)
    cells = re.findall(r"<td([^>]*)>(.*?)</td>", bt, re.S)
    nm = lambda c: html.unescape((re.search(r"<a[^>]*>(.*?)</a>", c, re.S) or [0, ""])[1]).replace("\xa0", " ").split(" ")[0].strip()
    r16 = [i for i, (a, _) in enumerate(cells) if 'rowspan="16"' in a]
    sire = nm(cells[r16[0]][1]) if r16 else ""
    dsire = ""
    if len(r16) > 1:
        j = next((i for i in range(r16[1] + 1, len(cells)) if 'rowspan="8"' in cells[i][0]), None)
        dsire = nm(cells[j][1]) if j else ""
    prev_d = prev_v = ""
    rt = re.search(r"<table[^>]*db_h_race_results.*?</table>", p, re.S)
    if rt:
        rr = re.findall(r"<tr.*?</tr>", rt.group(0), re.S)
        hd = [txt(x).replace(" ", "") for x in re.findall(r"<th.*?</th>", rr[0], re.S)]
        ix = {k: next((i for i, h in enumerate(hd) if h.startswith(k)), None) for k in ("日付", "開催", "距離")}
        for r in rr[1:]:
            c = [txt(x) for x in re.findall(r"<td.*?</td>", r, re.S)]
            if ix["日付"] is None or len(c) <= max(i for i in ix.values() if i is not None): continue
            dd = c[ix["日付"]].replace("/", "-")
            if dd < upto_date:
                prev_d = (re.search(r"(\d+)", c[ix["距離"]]) or [0, ""])[1]
                prev_v = re.sub(r"[\d\s]", "", c[ix["開催"]])
                break
    return {"breeder": kv.get("生産者", ""), "country": country, "sire": sire, "dam_sire": dsire, "prev_dist": prev_d, "prev_venue": prev_v}


HEAD = "開催日,競馬場,回,日目,R,レース名,クラス,年齢条件,芝ダ,距離,天候,馬場状態,頭数,着順,枠番,馬番,馬名,性齢,斤量,騎手,調教師,所属,タイム,着差,通過順,上がり3F,単勝オッズ,人気,馬体重,増減,父,母父,生産牧場,生産国,馬主,前走距離,前走競馬場".split(",")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--until", default=date.today().isoformat())
    ap.add_argument("--limit-races", type=int, default=0, help="動作確認用: 先頭N レースのみ")
    a = ap.parse_args(); until = date.fromisoformat(a.until)
    ids = stage_lists(until)
    print(f"対象レース候補(阪神芝1600m): {len(ids)}", flush=True)
    sel = sorted(ids)[: a.limit_races or None]
    races = {rid: parse_race(rid) for rid in sel}
    print(f"レース取得: {len(races)}", flush=True)
    horses = {}
    need = sorted({(r["horse_id"]) for x in races.values() for r in x["rows"] if r["horse_id"]})
    first_date = {}
    for rid, x in races.items():
        for r in x["rows"]:
            first_date[r["horse_id"]] = max(first_date.get(r["horse_id"], ""), x["date"])
    for n, hid in enumerate(need, 1):
        horses[hid] = None
        if n % 50 == 0: print(f"horse {n}/{len(need)}", flush=True)
    rows = []
    for rid, x in races.items():
        print(f"build {rid} {len(rows)}", flush=True)
        for r in x["rows"]:
            h = parse_horse(r["horse_id"], x["date"]) if r["horse_id"] else {}
            rows.append([x["date"], x["venue"], x["kai"], x["day"], rid[10:12].lstrip("0"), x["name"], x["cls"], x["cond"], x["surf"], x["dist"],
                x["weather"], x["going"], len(x["rows"]), r["着順"], r["枠番"], r["馬番"], r["馬名"], r["性齢"], r["斤量"], r["騎手"], r["調教師"],
                r["所属"], r["タイム"], r["着差"], r["通過順"], r["上がり3F"], r["単勝オッズ"], r["人気"], r["馬体重"], r["増減"],
                h.get("sire", ""), h.get("dam_sire", ""), h.get("breeder", ""), h.get("country", ""), r["馬主"], h.get("prev_dist", ""), h.get("prev_venue", "")])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(HEAD); w.writerows(rows)
    print(f"CSV出力: {OUT.name} {len(rows)}行 / {len(races)}レース")


if __name__ == "__main__":
    main()
