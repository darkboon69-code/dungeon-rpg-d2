"""独自オッズ算出 → 現実オッズとの乖離。独自側の計算では現実オッズを一切使わない（比較フェーズでのみ結合）。"""
import json
import pandas as pd
from common import *

TAUS = [0.7, 1.0, 1.3]


def main():
    p, sc = load_scores()
    # === フェーズA: 独自モデル（現実オッズ不使用） ===
    models = {(m, t): custom_model(sc, weights(p, m), t) for m in (1, 2, 3) for t in TAUS}
    wet_sc = apply_wet(sc, pd.read_csv(DATA / "wet_flags.csv"))
    wet = custom_model(wet_sc, weights(p, 1), 1.0)
    base = models[(1, 1.0)]
    pre = p["timing"].eq("確定前").values
    grp = {}
    for name, mask in (("pre", pre), ("post", ~pre)):
        s = sc[mask]
        grp[name] = custom_model(s, pd.Series(1.0, index=s.index), 1.0)
        grp[name]["avg"] = s.fillna(0).mean()
    cons = consensus_stats(sc)
    # === フェーズB: 現実オッズとの比較 ===
    real, R = load_real()
    cp = pd.read_csv(DATA / "real_odds.csv").set_index("horse_no")["real_popularity"]
    chk = (cp != real["real_rank"]).sum()
    if chk: print(f"[注意] real_popularity列とオッズ順位が{chk}頭で不一致（順位はオッズから再計算して使用）")

    def table(cm):
        t = pd.DataFrame({"horse_name": pd.Series(HORSES)})
        t["S"], t["Z"] = cm["S"], cm["Z"]
        t["P_custom"], t["O_custom"], t["custom_rank"] = cm["P"], cm["O"], cm["rank"]
        t["O_fair"] = 1 / cm["P"]
        t["O_real"], t["P_real"], t["real_rank"] = real["real_odds"], real["P_real"], real["real_rank"]
        t.index.name = "horse_no"
        return t.join(distortion(cm, real))

    main_t = table(base)
    for m in (2, 3):
        mt, d = models[(m, 1.0)], distortion(models[(m, 1.0)], real)
        main_t[f"M{m}_S"], main_t[f"M{m}_P_custom"] = mt["S"], mt["P"]
        main_t[f"M{m}_O_custom"], main_t[f"M{m}_rank"], main_t[f"M{m}_EV"] = mt["O"], mt["rank"], d["EV"]
    main_t["M1_vs_M2_rank_diff"] = main_t["M2_rank"] - main_t["custom_rank"]
    main_t["M1_vs_M3_rank_diff"] = main_t["M3_rank"] - main_t["custom_rank"]
    main_t = main_t.join(cons)
    main_t["wet_P_custom"], main_t["wet_O_custom"], main_t["wet_rank"] = wet["P"], wet["O"], wet["rank"]
    main_t["wet_EV"] = wet["P"] * real["real_odds"]
    main_t["pre_avg_score"], main_t["post_avg_score"] = grp["pre"]["avg"], grp["post"]["avg"]
    main_t["post_minus_pre_score"] = main_t["post_avg_score"] - main_t["pre_avg_score"]
    main_t["pre_P_custom"], main_t["post_P_custom"] = grp["pre"]["P"], grp["post"]["P"]
    main_t["pre_rank"], main_t["post_rank"] = grp["pre"]["rank"], grp["post"]["rank"]
    main_t.index.name = "horse_no"
    main_t = main_t.reset_index().sort_values("custom_rank")
    main_t.to_csv(OUT / "summary_table.csv", index=False, encoding="utf-8-sig")
    main_t.to_csv(OUT / "summary_table.tsv", index=False, sep="\t", encoding="utf-8-sig")

    # 感度分析（τ別ファイル＋結合）
    (OUT / "sensitivity").mkdir(exist_ok=True)
    sens = []
    for t in TAUS:
        tt = table(models[(1, t)]); tt["tau"] = t
        tt.reset_index().to_csv(OUT / "sensitivity" / f"summary_tau_{t}.csv", index=False, encoding="utf-8-sig")
        sens.append(tt.reset_index())
    pd.concat(sens).to_csv(OUT / "sensitivity" / "sensitivity_all_tau.csv", index=False, encoding="utf-8-sig")
    # グローバル指標（モード×τ）
    rows = []
    for (m, t), cm in models.items():
        g = global_metrics(cm, real, R); g.update(mode=m, tau=t, top_P=cm["P"].max())
        rows.append(g)
    gm = pd.DataFrame(rows)[["mode", "tau", "overround_R", "KL", "JS", "spearman_rho", "kendall_tau", "top_P", "sum_P_custom", "sum_P_real"]]
    gm.to_csv(OUT / "global_metrics.csv", index=False, encoding="utf-8-sig")
    # チェック
    assert abs(main_t["P_custom"].sum() - 1) < 1e-9 and abs(main_t["P_real"].sum() - 1) < 1e-9
    print(f"独自勝率合計={main_t['P_custom'].sum():.4f} 市場黙示勝率合計={main_t['P_real'].sum():.4f} R={R:.4f}")
    pd.set_option("display.width", 200)
    print(main_t[["horse_no", "horse_name", "S", "P_custom", "O_custom", "custom_rank", "O_real", "real_rank", "EV", "D_log", "std_score"]].round(3).to_string(index=False))
    print(gm.round(4).to_string(index=False))

if __name__ == "__main__":
    main()
