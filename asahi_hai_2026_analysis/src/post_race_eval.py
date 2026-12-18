"""レース後採点: data/race_result.csv を用意して実行。
race_result.csv 列: horse_no, finish_pos(着順), win_payout(単勝払戻/100円・1着のみ必須), place_payout(複勝払戻/100円・3着以内の馬)
採点対象: 各予想家(22名)・独自モデルMode1/2/3・現実市場
 - Brier Score(多クラス): Σ_i (p_i − y_i)^2 （小さいほど良い。1頭勝ち）
   予想家の確率化: 採点済みスコア(NaN=0)の softmax(score/--person-temp)。独自/市場は計算済みの勝率
 - 回収率: 各予想家の最高スコア馬(同点は等分)に単勝100円ずつ／複勝100円ずつ賭けた場合
   + 独自モデル『EV>1の馬に均等100円』『1/4ケリー比例』
"""
import argparse
import numpy as np, pandas as pd
from common import *


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", default=str(DATA / "race_result.csv"))
    ap.add_argument("--person-temp", type=float, default=3.0)
    a = ap.parse_args()
    res = pd.read_csv(a.result).set_index("horse_no").reindex(range(1, 19))
    win = res.index[res["finish_pos"] == 1]
    assert len(win) == 1, "finish_pos==1 の馬がちょうど1頭必要"
    w = int(win[0]); y = pd.Series(0.0, index=range(1, 19)); y[w] = 1.0
    wp = float(res.loc[w, "win_payout"]); pl = res["place_payout"].fillna(0).astype(float)
    placed = set(res.index[res["finish_pos"].between(1, 3)])

    p, sc = load_scores()
    brier = lambda P: float(((np.asarray(P) - y.values) ** 2).sum())
    rows = []

    def roi(bets):  # bets: {horse: stake} → 単勝回収率, 複勝回収率(同額を複勝にも)
        stake = sum(bets.values())
        if stake == 0: return np.nan, np.nan
        win_ret = bets.get(w, 0) / 100 * wp
        pl_ret = sum(s / 100 * pl[h] for h, s in bets.items() if h in placed)
        return win_ret / stake, pl_ret / stake

    for pid, r in sc.iterrows():
        pr = softmax(r.fillna(0).values / a.person_temp)
        top = r[r == r.max()].index
        wr, pr_ = roi({h: 100 for h in top})
        rows.append({"対象": f"{pid} {p.set_index('person_id').loc[pid, 'name']}", "Brier": brier(pr), "本命馬": ",".join(map(str, top)),
                     "単勝回収率": wr, "複勝回収率": pr_, "本命的中": int(w in top)})
    real, R = load_real()
    ev_all = {}
    for m in (1, 2, 3):
        cm = custom_model(sc, weights(p, m), 1.0)
        top = cm.index[cm["P"] == cm["P"].max()]
        wr, pr_ = roi({h: 100 for h in top})
        rows.append({"対象": f"独自Mode{m}", "Brier": brier(cm["P"]), "本命馬": ",".join(map(str, top)), "単勝回収率": wr, "複勝回収率": pr_, "本命的中": int(w in top)})
        if m == 1:
            d = distortion(cm, real)
            evb = {h: 100 for h in d.index[d["EV"] > 1]}
            wr, pr_ = roi(evb)
            rows.append({"対象": "独自M1『EV>1全買い』", "Brier": np.nan, "本命馬": ",".join(map(str, evb)), "単勝回収率": wr, "複勝回収率": pr_, "本命的中": int(w in evb)})
            kb = {h: v * 10000 for h, v in d["kelly_quarter"].items() if v > 0}
            wr, pr_ = roi(kb)
            rows.append({"対象": "独自M1『1/4ケリー比例』", "Brier": np.nan, "本命馬": ",".join(map(str, kb)), "単勝回収率": wr, "複勝回収率": pr_, "本命的中": int(w in kb)})
    rows.append({"対象": "現実市場(黙示勝率)", "Brier": brier(real["P_real"]), "本命馬": str(int(real["real_odds"].idxmin())),
                 "単勝回収率": roi({int(real["real_odds"].idxmin()): 100})[0], "複勝回収率": roi({int(real["real_odds"].idxmin()): 100})[1],
                 "本命的中": int(w == real["real_odds"].idxmin())})
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "post_race_scores.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 200)
    print(f"勝ち馬: {hname(w)}（単勝{wp:.0f}円）")
    print(out.round(3).to_string(index=False))

if __name__ == "__main__":
    main()
