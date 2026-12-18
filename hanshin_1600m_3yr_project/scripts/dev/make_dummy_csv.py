#!/usr/bin/env python3
"""動作確認用ダミーCSV生成。全て架空値(DUMMY_*)。実データではない。"""
import csv, random, sys
from pathlib import Path
random.seed(20261218)
out = Path(sys.argv[1] if len(sys.argv) > 1 else "data/raw/csv/DUMMY_hanshin_sample.csv")
H = "開催日,競馬場,回,日目,R,レース名,クラス,年齢条件,芝ダ,距離,コース区分,天候,馬場状態,頭数,着順,枠番,馬番,馬名,性齢,斤量,騎手,調教師,所属,タイム,着差,通過順,脚質,上がり3F,上がり3F順位,単勝オッズ,人気,馬体重,増減,父,母父,生産牧場,生産国,馬主,前走距離,前走競馬場,ペース".split(",")
SIRES = ["ディープインパクト", "ロードカナロア", "ハーツクライ", "ダミー種牡馬X", "エピファネイア", "キズナ", "ハービンジャー"]
BRD = ["ノーザンファーム", "ノーザンＦ", "社台ファーム", "追分ファーム", "ダミー牧場A", "ダミー牧場B", "ダミー牧場C(米)"]
RACES = [  # 日付, 場, 回, 日, R, 名, クラス, 条件, 芝ダ, 距離, 頭数
    ("2024/01/13", "阪神", 1, 3, 11, "ダミー重賞A", "G3", "4歳以上オープン", "芝", 1600, 16),
    ("2024/03/09", "阪神", 2, 5, 5, "ダミー未勝利", "未勝利", "3歳未勝利", "芝", 1600, 14),
    ("2024/03/09", "阪神", 2, 5, 9, "ダミー1勝", "1勝", "4歳以上1勝", "ダ", 1800, 12),
    ("2024/06/01", "阪神", 3, 1, 3, "ダミー休止期間混入", "未勝利", "3歳未勝利", "芝", 1600, 8),
    ("2024/12/14", "京都", 5, 1, 11, "ダミーJF(京都代替)", "G1", "2歳牝", "芝", 1600, 16),
    ("2025/03/08", "阪神", 2, 1, 11, "ダミー重賞B", "G2", "4歳以上オープン", "芝", 1600, 15),
    ("2025/04/12", "阪神", 3, 3, 11, "ダミー桜花賞風", "G1", "3歳牝", "芝", 1600, 18),
    ("2025/12/07", "阪神", 6, 2, 11, "ダミーJF風", "G1", "2歳牝", "芝", 1600, 16),
    ("2026/03/07", "阪神", 2, 1, 5, "ダミー新馬", "新馬", "3歳新馬", "芝", 1600, 12),
    ("2026/12/05", "阪神", 6, 2, 11, "ダミー朝日杯風", "G1", "2歳", "芝", 1600, 17),
    ("2026/12/06", "阪神", 6, 3, 5, "ダミー未勝利2", "未勝利", "2歳未勝利", "芝", 1600, 14),
    ("2026/12/06", "阪神", 6, 3, 8, "ダミー1400", "1勝", "3歳以上1勝", "芝", 1400, 14),
]
rows = []
for dt, venue, kai, day, rno, nm, cls, cond, sd, dist, n in RACES:
    order = random.sample(range(1, n + 1), n)          # order[i]=馬番 of finisher i+1
    pop = random.sample(range(1, n + 1), n)
    for pos, hn in enumerate(order, 1):
        status = str(pos)
        if hn == order[-1] and n >= 14: status = "取消"
        sec = 93.0 + pos * 0.1
        t = f"{int(sec // 60)}:{sec - 60 * int(sec // 60):04.1f}"
        sire = random.choice(SIRES); b = random.choice(BRD)
        rows.append([dt, venue, kai, day, rno, nm, cls, cond, sd, dist, "A" if kai % 2 else "B", "晴", "良", n,
            status, (hn + 1) // 2 if n < 16 else (hn + 2) // 2, hn, f"ダミー馬{kai}{rno:02d}{hn:02d}", random.choice(["牡3", "牝3", "牡4", "牝2"]),
            random.choice(["55", "56", "54"]), f"ダミー騎手{random.choice('ABCDE')}", f"ダミー調教師{random.choice('XYZ')}",
            random.choice(["栗東", "美浦"]), "" if status == "取消" else t, "", "5-5" if pos % 2 else "8-7",
            random.choice(["逃げ", "先行", "差し", "追込"]), f"{33.5 + pos * 0.05:.1f}", pos, f"{pop[hn - 1] * 2.3:.1f}",
            pop[hn - 1], 470 + hn, random.choice(["+4", "-2", "0"]), sire, random.choice(SIRES), b,
            "米" if "(米)" in b else "日本", f"ダミー馬主{random.choice('PQ')}",
            random.choice(["1400", "1600", "1800", "2000", ""]), random.choice(["阪神", "京都", "東京"]), "M" if pos else ""])
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", encoding="cp932", newline="") as f:
    w = csv.writer(f); w.writerow(H); w.writerows(rows)
print(out, len(rows), "rows")
