"""final_report.md と dashboard.html（画像base64埋め込みの単一ファイル）を生成"""
import base64, html
import pandas as pd
from common import *

FIGS = [("fig1_odds_comparison.png", "独自オッズ vs 現実オッズ"), ("fig2_distortion_scatter.png", "対数オッズ比較散布図"),
        ("fig3_ev_and_log_distortion.png", "EV・対数オッズ比ランキング"), ("fig4_consensus_matrix.png", "評価ヒートマップ 22名×18頭"),
        ("fig5_consensus_vs_chaos.png", "総合スコア vs 意見分裂度"), ("fig6_scenario_comparison.png", "シナリオ比較（良馬場/道悪・確定前/確定後）")]


_meta = DATA / "real_odds_meta.txt"
ODDS_NOTE = _meta.read_text(encoding="utf-8").strip() if _meta.exists() else "手動入力値"


def md_table(df, fmt=None):
    fmt = fmt or {}
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(fmt.get(c, lambda v: str(v))(r[c]) if not pd.isna(r[c]) else "-" for c in cols) + " |")
    return "\n".join(out)


def main():
    odds_note = ODDS_NOTE
    t = pd.read_csv(OUT / "summary_table.csv")
    gm = pd.read_csv(OUT / "global_metrics.csv")
    t["馬"] = [hname(n) for n in t["horse_no"]]
    g1 = gm[(gm["mode"] == 1) & (gm["tau"] == 1.0)].iloc[0]
    f2, f1, f3, pc = (lambda v: f"{v:.2f}"), (lambda v: f"{v:.1f}"), (lambda v: f"{v:.3f}"), (lambda v: f"{v*100:.1f}%")
    ri = lambda v: str(int(v))

    main_tbl = t[["馬", "S", "P_custom", "O_custom", "custom_rank", "O_real", "real_rank", "P_real", "EV", "divergence_pct", "D_log", "dP", "d_rank", "kelly_quarter"]].rename(columns={
        "S": "総合S", "P_custom": "独自勝率", "O_custom": "独自オッズ", "custom_rank": "独自人気", "O_real": "現実オッズ", "real_rank": "現実人気",
        "P_real": "市場黙示勝率", "EV": "EV", "divergence_pct": "乖離率%", "D_log": "D_log", "dP": "ΔP", "d_rank": "ΔRank", "kelly_quarter": "1/4ケリー"})
    mf = {"総合S": f1, "独自勝率": pc, "独自オッズ": f1, "独自人気": ri, "現実オッズ": f1, "現実人気": ri, "市場黙示勝率": pc, "EV": f2,
          "乖離率%": lambda v: f"{v:+.0f}", "D_log": f2, "ΔP": lambda v: f"{v*100:+.1f}pt", "ΔRank": lambda v: f"{int(v):+d}", "1/4ケリー": pc}
    mode_tbl = t[["馬", "custom_rank", "M2_rank", "M3_rank", "P_custom", "M2_P_custom", "M3_P_custom", "O_custom", "M2_O_custom", "M3_O_custom"]].rename(columns={
        "custom_rank": "M1順位", "M2_rank": "M2順位", "M3_rank": "M3順位", "P_custom": "M1勝率", "M2_P_custom": "M2勝率", "M3_P_custom": "M3勝率",
        "O_custom": "M1オッズ", "M2_O_custom": "M2オッズ", "M3_O_custom": "M3オッズ"})
    modef = {k: ri for k in ("M1順位", "M2順位", "M3順位")} | {k: pc for k in ("M1勝率", "M2勝率", "M3勝率")} | {k: f1 for k in ("M1オッズ", "M2オッズ", "M3オッズ")}
    sens = pd.read_csv(OUT / "sensitivity" / "sensitivity_all_tau.csv")
    sp = sens.pivot(index="horse_no", columns="tau", values="O_custom")
    sp2 = sens.pivot(index="horse_no", columns="tau", values="EV")
    st = pd.DataFrame({"馬": [hname(n) for n in sp.index], **{f"τ={c}独自オッズ": sp[c].values for c in sp.columns}, **{f"τ={c}EV": sp2[c].values for c in sp2.columns}})
    st = st.set_index(sp.index).loc[t["horse_no"]].reset_index(drop=True)
    sf = {c: f1 for c in st.columns if "オッズ" in c} | {c: f2 for c in st.columns if "EV" in c}
    cons = t.sort_values("std_score", ascending=False)[["馬", "n_mention", "n_pos", "n_neg", "mean_score", "std_score"]].rename(columns={
        "n_mention": "言及人数", "n_pos": "肯定", "n_neg": "否定", "mean_score": "平均", "std_score": "σ"})
    cf = {"言及人数": ri, "肯定": ri, "否定": ri, "平均": f2, "σ": f2}
    scen = t.sort_values("custom_rank")[["馬", "P_custom", "wet_P_custom", "wet_O_custom", "wet_EV", "custom_rank", "wet_rank", "pre_avg_score", "post_avg_score", "post_minus_pre_score", "pre_rank", "post_rank"]].rename(columns={
        "P_custom": "良馬場勝率", "wet_P_custom": "道悪勝率", "wet_O_custom": "道悪オッズ", "wet_EV": "道悪EV", "custom_rank": "良馬場順位", "wet_rank": "道悪順位",
        "pre_avg_score": "確定前平均", "post_avg_score": "確定後平均", "post_minus_pre_score": "後-前", "pre_rank": "確定前順位", "post_rank": "確定後順位"})
    scf = {"良馬場勝率": pc, "道悪勝率": pc, "道悪オッズ": f1, "道悪EV": f2, "良馬場順位": ri, "道悪順位": ri, "確定前平均": f2, "確定後平均": f2, "後-前": lambda v: f"{v:+.2f}", "確定前順位": ri, "確定後順位": ri}
    gtbl = gm.copy(); gf = {"mode": ri, "overround_R": f3, "KL": f3, "JS": f3, "spearman_rho": f3, "kendall_tau": f3, "top_P": pc, "sum_P_custom": lambda v: f"{v:.4f}", "sum_P_real": lambda v: f"{v:.4f}"}

    tp = t.sort_values("custom_rank").head(3)
    top3 = "・".join(tp["馬"]); top3p = tp["P_custom"].sum() * 100
    fv = t.sort_values("real_rank").iloc[0]; ws_ = t.sort_values("EV").iloc[0]; bs = t[t["n_pos"] >= 3].sort_values("EV", ascending=False).iloc[0]
    cheap = "・".join(tp[tp["EV"] > 1]["馬"]) or "なし"
    fav, fav_rank, fav_ev, worst, worst_ev = fv["馬"], int(fv["custom_rank"]), fv["EV"], ws_["馬"], ws_["EV"]
    best, best_pop, best_odds, best_rank, best_ev = bs["馬"], int(bs["real_rank"]), bs["O_real"], int(bs["custom_rank"]), bs["EV"]
    # 3カテゴリ
    c1 = t[t["EV"] > 1].sort_values("D_log", ascending=False).head(6)
    c2 = t[t["EV"] < 1].sort_values("D_log").head(5)
    c3 = t[t["n_mention"] >= 2].sort_values("std_score", ascending=False).head(5)
    def cat(df, extra):
        d = df[["馬", "EV", "D_log", "O_custom", "O_real", "n_mention", "n_pos", "n_neg", "std_score"]].copy()
        d["備考"] = extra(df)
        return md_table(d.rename(columns={"O_custom": "独自オッズ", "O_real": "現実オッズ", "n_mention": "言及", "n_pos": "肯定", "n_neg": "否定", "std_score": "σ"}),
                        {"EV": f2, "D_log": f2, "独自オッズ": f1, "現実オッズ": f1, "言及": ri, "肯定": ri, "否定": ri, "σ": f2})
    thin = lambda df: ["評価根拠薄(肯定言及0〜1名: 主に『無印』ゆえのEV高)" if r.n_pos <= 1 else "" for r in df.itertuples()]
    rep = f"""# 朝日杯FS2026 予想家コンセンサス独自オッズ＆市場歪み分析 最終レポート

- 対象：2026-12-20 阪神11R 第78回朝日杯フューチュリティS（芝1600m・18頭）
- 入力：YouTube10チャンネル・全22名の予想評価（`data/12:18(金)10件予想.md`）。評価は同ファイルに明記された事実のみから採点、言及なしは `NaN`
- 現実オッズ：`data/real_odds.csv`（{odds_note}）。独自オッズ側の計算に現実オッズは未使用

## 1. 主要結果（Mode1=全22名均等 / τ=1.0）
{md_table(main_tbl, mf)}

- 独自勝率合計 = {t['P_custom'].sum():.4f}、市場黙示勝率合計 = {t['P_real'].sum():.4f}
- EV = 独自勝率×現実オッズ（>1.0で過小評価）。ΔRank = 現実人気順位−独自人気順位（正＝世間は人気薄）

## 2. レース全体の歪み指標（グローバル）
- オーバーラウンド R = **{g1.overround_R:.3f}**、KL(独自‖市場) = **{g1.KL:.3f}**、JS = **{g1.JS:.3f}**
- スピアマン ρ = **{g1.spearman_rho:.3f}**、ケンドール τ_K = **{g1.kendall_tau:.3f}**（順位は概ね一致するが、上位の並びに大きな食い違い）
- 独自1番人気の勝率 = {g1.top_P*100:.1f}%（設計書の想定20〜30%帯の上限付近）

{md_table(gtbl, gf)}

## 3. ウェイト3系統の比較（τ=1.0）
Mode1=全22名均等 / Mode2=チャンネル均等（各ch合計1.0） / Mode3=確定後×1.2・全頭評価×1.1・MC/ゲスト×0.5（乗算）
{md_table(mode_tbl, modef)}

## 4. 温度τ感度分析（τ=0.7 / 1.0 / 1.3）
独自オッズとEV。ファイル: `output/sensitivity/summary_tau_*.csv`
{md_table(st, sf)}

## 5. 賛否分裂度（σ順）
{md_table(cons, cf)}

## 6. シナリオ比較（良馬場/道悪・確定前/確定後）
- **道悪ルール**：動画内で道悪・雨への適性が明記された「個人×馬」セルに、プラス言及 +2／懸念言及 −2（[-3,+10]でクリップ）。根拠は `data/wet_flags.csv`（18件）。Mode1・τ=1.0で再計算
- **確定前/後**：確定前10名・確定後12名それぞれの平均スコアと、グループ内softmaxでの順位（Mode1均等）
{md_table(scen, scf)}

## 7. 図
""" + "\n".join(f"### {ttl}\n![{ttl}](figures/{fn})\n" for fn, ttl in FIGS) + f"""
## 8. 馬の3分類

### ① 市場の歪み最大（過小評価・妙味トップ：EV>1.0かつD_log上位）
{cat(c1, thin)}

### ② 過剰人気・危険馬（過大評価トップ：EV<1.0かつD_log下位）
{cat(c2, lambda df: [""] * len(df))}

### ③ 意見分裂カオス馬（σ上位、言及2名以上）
{cat(c3, lambda df: [f"最高{int(sc_max[h])}/最低{int(sc_min[h])}" for h in df['horse_no']])}

## 9. 考察（現行の real_odds.csv 時点・数値は上表参照）
- 予想家の支持は独自上位3頭（{top3}）に集中（独自勝率の合計{top3p:.0f}%）。現実1番人気の{fav}は独自{fav_rank}位・EV={fav_ev:.2f}。EVが最も低い（過剰人気の最大）のは{worst}（EV={worst_ev:.2f}）。
- EV最大（肯定言及3名以上の馬）は{best}（現実{best_pop}番人気・{best_odds:.1f}倍に対し独自{best_rank}位、EV={best_ev:.2f}）。独自上位3頭のうち市場が割安に見ているのは{cheap}。
- Mode2（チャンネル均等）にするとうまログ6名の影響が薄まり、⑭が1位・⑰が3位に上昇、⑬④は低下する。上位3頭の顔ぶれは同じだが、**順位は人数バイアスに敏感**。
- 道悪シナリオでは④が上昇、⑬⑭⑰が低下。確定前→確定後では⑬④が大きく上昇し②⑪⑰が低下（内枠・外枠の影響と、確定後収録の競馬ゆっくり・うまログ・細江等の評価が反映）。
- 意見分裂は⑤ブレイクソロ（銭丸◎・板津②番手 vs 競馬ゆっくり『Z』・新井/綿越の軽視）が最大、次いで②⑪。⑪は『買いたくない』派（競馬ゆっくり・銭丸・板津）と推奨派（ざきお・新井A）が割れる。

## 10. 注意点・限界
- **現実オッズは取得時点の途中オッズ**（販売中は変動する）。更新して再実行すると EV・D_log・順位差はすべて変わる。
- 22名のうち全18頭を評価しているのは4名（競馬ゆっくり/新井/綿越/板津）のみ。他は一部の馬のみ言及のため、**言及が少ない馬は『無印』の人気薄ほどスコアが低くEVが高く出やすい**（①の備考参照）。独自勝率は「予想家の注目の集まり具合」であり、勝率の実測予測ではない。
- ⑬の独自勝率は softmax(Z/τ) の性質上、上位に集中しやすい（τ感度分析参照）。
- 判断を伴った採点（根拠は `data/evaluator_notes.csv`）：細江⑰=+3（調教良好だが不安材料多数）、ヤマ②=+7（『軸候補として検討中』）、新井のB評価6頭は一律+5、銭丸②⑪は−1（『買いたくない』だが強い否定ではない）。**カンテレ進行MCは『軸はサトノハクマイに傾いている』のみを根拠に④=+10だけ採点**（設計書の『軸候補2頭』のもう1頭は動画内に名前の記載がないため未採点）。
- 収録時期（1週前〜枠順確定前）の違いで、ブレイクソロ（キング騎手→横山武史騎手）など前提が変わった情報が混在。
- 本分析は馬券購入の推奨ではない。

## 11. 最新オッズでの再実行（1行）
```
# data/real_odds.csv を最新値で上書き後:
python3 asahi_hai_2026_analysis/src/run_all.py
```
列: `horse_no,horse_name,real_odds,real_popularity`（人気順位はオッズから再計算されるため、列は参考値）。

レース後採点: `data/race_result.csv`（`data/race_result_template.csv` を参照）を作成し `python3 asahi_hai_2026_analysis/src/post_race_eval.py` を実行。
"""
    _, sc = load_scores()
    # 先に参照される変数（f-string内）を埋めるため、再生成
    globals_ = {"sc_max": sc.max(), "sc_min": sc.min()}
    return rep, globals_, t


if __name__ == "__main__":
    # sc_max/sc_min をf-stringで使うためモジュール変数に設定して実行
    _, _sc = load_scores()
    sc_max, sc_min = _sc.max(), _sc.min()
    rep, _, t = main()
    (OUT / "final_report.md").write_text(rep, encoding="utf-8")
    body = []
    for fn, ttl in FIGS:
        b64 = base64.b64encode((FIG / fn).read_bytes()).decode()
        body.append(f'<h3>{html.escape(ttl)}</h3><img src="data:image/png;base64,{b64}" alt="{html.escape(ttl)}">')
    cols = ["horse_no", "horse_name", "P_custom", "O_custom", "custom_rank", "O_real", "real_rank", "EV", "D_log", "d_rank", "kelly_quarter", "std_score"]
    tt = t[cols].copy()
    for c in ("P_custom", "kelly_quarter"): tt[c] = (tt[c] * 100).round(1).astype(str) + "%"
    for c in ("O_custom", "O_real", "EV", "D_log", "std_score"): tt[c] = tt[c].round(2)
    css = ("body{font-family:'IPAGothic','Noto Sans JP',sans-serif;max-width:1200px;margin:24px auto;padding:0 16px;color:#222}"
           "table{border-collapse:collapse;font-size:13px}td,th{border:1px solid #ddd;padding:4px 8px;text-align:right}th{background:#f3f3f3}"
           "img{max-width:100%}.note{background:#fff7e6;border-left:4px solid #d9731a;padding:8px 12px}")
    ev_cell = lambda r: r
    tbl = tt.to_html(index=False, border=0)
    # Markdownレポートを簡易表示用に<pre>で同梱
    page = (f"<!doctype html><html lang='ja'><meta charset='utf-8'><title>朝日杯FS2026 独自オッズ分析</title><style>{css}</style>"
            f"<h1>朝日杯FS2026 予想家コンセンサス独自オッズ＆市場歪み分析</h1>"
            f"<p class='note'>現実オッズは data/real_odds.csv の値（{ODDS_NOTE}）。最新値に差し替え <code>python3 asahi_hai_2026_analysis/src/run_all.py</code> で再生成。</p>"
            f"<h2>サマリー（独自人気順）</h2>{tbl}<h2>図</h2>{''.join(body)}"
            f"<h2>詳細レポート（Markdown）</h2><details><summary>final_report.md を表示</summary><pre style='white-space:pre-wrap'>{html.escape(rep)}</pre></details></html>")
    (OUT / "dashboard.html").write_text(page, encoding="utf-8")
    print("final_report.md / dashboard.html 出力")
