"""共通定義・計算関数（朝日杯FS2026 独自オッズ分析）"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA, OUT, FIG = ROOT / "data", ROOT / "output", ROOT / "output" / "figures"

HORSES = {1: "ニシノフランケン", 2: "ブルージェイ", 3: "レゾルーティオ", 4: "サトノハクマイ",
          5: "ブレイクソロ", 6: "ロンドンガーズ", 7: "ティフォシ", 8: "イッペイ", 9: "カレンハウ",
          10: "トウシンマジック", 11: "ブラッドバローズ", 12: "ラスゲアード", 13: "シェフザーデ",
          14: "ボーデコール", 15: "ホウキフジ", 16: "レッドレヴェリー", 17: "レッチュベルク",
          18: "ディープリメンバー"}
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱"

# ID, チャンネル, 名前, 区分(メイン/MC/ゲスト), 収録時期(確定前/確定後), 全頭評価(0/1)
PERSONS = [
 ("P01", "競馬ゆっくり", "競馬ゆっくり", "メイン", "確定後", 1),
 ("P02", "DJ YUDAI", "DJ YUDAI", "メイン", "確定前", 0),
 ("P03", "情報通のウマ談義", "ジャック", "メイン", "確定後", 0),
 ("P04", "情報通のウマ談義", "銭丸", "メイン", "確定後", 0),
 ("P05", "うまログ", "けんしろう", "メイン", "確定後", 0),
 ("P06", "うまログ", "ゆうま", "メイン", "確定後", 0),
 ("P07", "うまログ", "タコル", "メイン", "確定後", 0),
 ("P08", "うまログ", "アキラ", "メイン", "確定後", 0),
 ("P09", "うまログ", "いいだ。", "メイン", "確定後", 0),
 ("P10", "うまログ", "リョウマ", "メイン", "確定後", 0),
 ("P11", "桜花の競馬ちゃんねる", "桜花", "メイン", "確定後", 0),
 ("P12", "カンテレ競馬", "細江純子", "メイン", "確定後", 0),
 ("P13", "カンテレ競馬", "進行MC", "MC", "確定後", 0),
 ("P14", "東スポレース", "新井記者", "メイン", "確定前", 1),
 ("P15", "東スポレース", "朝日奈ゆう", "MC", "確定前", 0),
 ("P16", "東スポレース", "上福ゆき", "ゲスト", "確定前", 0),
 ("P17", "ましこん競馬", "ましこん競馬", "メイン", "確定前", 0),
 ("P18", "SPAIA競馬ch", "ヤマ", "メイン", "確定前", 0),
 ("P19", "SPAIA競馬ch", "ざきお", "メイン", "確定前", 0),
 ("P20", "SPAIA競馬ch", "ゲン", "メイン", "確定前", 0),
 ("P21", "サンスポZBAT!", "綿越亮介記者", "メイン", "確定前", 1),
 ("P22", "サンスポZBAT!", "板津雄志記者", "メイン", "確定前", 1),
]
PCOLS = ["person_id", "channel", "name", "category", "timing", "full_eval"]


def persons_df():
    return pd.DataFrame(PERSONS, columns=PCOLS)


def hname(n):
    return f"{CIRC[n-1]}{HORSES[n]}"


def load_scores():
    df = pd.read_csv(DATA / "evaluator_scores.csv")
    cols = [str(i) for i in range(1, 19)]
    sc = df[cols].astype(float).set_axis(range(1, 19), axis=1)
    sc.index = df["person_id"]
    return df[PCOLS], sc


def weights(p, mode):
    if mode == 1:
        return pd.Series(1.0, index=p.index)
    if mode == 2:
        return 1.0 / p.groupby("channel")["person_id"].transform("count")
    if mode == 3:
        w = pd.Series(1.0, index=p.index)
        w[p["timing"] == "確定後"] *= 1.2
        w[p["full_eval"] == 1] *= 1.1
        w[p["category"].isin(["MC", "ゲスト"])] *= 0.5
        return w
    raise ValueError(mode)


def softmax(x):
    e = np.exp(x - np.max(x))
    return e / e.sum()


def custom_model(scores, w, tau=1.0):
    """S_i=Σ w_p s_pi (NaN=0), Z_i, P_custom (softmax Z/τ), O_custom=0.8/P"""
    S = scores.fillna(0).mul(w.values, axis=0).sum()
    sd = S.std(ddof=0)
    Z = (S - S.mean()) / sd if sd > 0 else S * 0
    P = pd.Series(softmax(Z.values / tau), index=S.index)
    return pd.DataFrame({"S": S, "Z": Z, "P": P, "O": 0.8 / P,
                         "rank": P.rank(ascending=False, method="min").astype(int)})


def load_real():
    r = pd.read_csv(DATA / "real_odds.csv").set_index("horse_no").sort_index()
    q = 1.0 / r["real_odds"]
    R = q.sum()
    out = pd.DataFrame({"real_odds": r["real_odds"], "P_real": q / R,
                        "real_rank": r["real_odds"].rank(method="min").astype(int)})
    return out, R


def distortion(cm, real):
    d = pd.DataFrame(index=cm.index)
    d["EV"] = cm["P"] * real["real_odds"]
    d["divergence_pct"] = (real["real_odds"] - cm["O"]) / cm["O"] * 100
    d["D_log"] = np.log(cm["P"] / real["P_real"])
    d["dP"] = cm["P"] - real["P_real"]
    d["d_rank"] = real["real_rank"] - cm["rank"]
    o = real["real_odds"]
    d["kelly_quarter"] = (0.25 * (cm["P"] * o - 1) / (o - 1)).clip(lower=0)
    return d


def global_metrics(cm, real, R):
    from scipy.stats import spearmanr, kendalltau
    p, q = cm["P"].values, real["P_real"].values
    kl = float(np.sum(p * np.log(p / q)))
    m = (p + q) / 2
    js = float(0.5 * np.sum(p * np.log(p / m)) + 0.5 * np.sum(q * np.log(q / m)))
    return {"overround_R": R, "KL": kl, "JS": js,
            "spearman_rho": float(spearmanr(cm["rank"], real["real_rank"])[0]),
            "kendall_tau": float(kendalltau(cm["rank"], real["real_rank"])[0]),
            "sum_P_custom": float(p.sum()), "sum_P_real": float(q.sum())}


def consensus_stats(scores):
    rows = {}
    for h in scores.columns:
        v = scores[h].dropna()
        rows[h] = {"n_mention": len(v), "n_pos": int((v > 0).sum()), "n_neg": int((v < 0).sum()),
                   "mean_score": v.mean() if len(v) else np.nan,
                   "std_score": v.std(ddof=0) if len(v) else np.nan}
    return pd.DataFrame(rows).T


def apply_wet(scores, flags, delta=2.0):
    """道悪シナリオ: 言及済みセル(個人×馬)に plus=+2 / minus=-2 を加算し[-3,10]へクリップ。
    scores の index は person_id。"""
    s = scores.copy()
    for _, f in flags.iterrows():
        pid, h = f["person_id"], int(f["horse_no"])
        if pd.isna(s.loc[pid, h]):
            raise ValueError(f"wet flag on unscored cell {pid}/{h}")
        s.loc[pid, h] = min(10.0, max(-3.0, s.loc[pid, h] + (delta if f["direction"] == "plus" else -delta)))
    return s
