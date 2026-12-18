"""比較図6枚（300dpi PNG）。summary_table.csv と evaluator_scores.csv を読み込む。"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import numpy as np, pandas as pd
from common import *

for f in ("IPAGothic", "IPAexGothic", "Noto Sans CJK JP", "TakaoGothic"):
    if any(x.name == f for x in fm.fontManager.ttflist):
        plt.rcParams["font.family"] = f; break
plt.rcParams.update({"axes.unicode_minus": False, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#888", "grid.color": "#e3e3e3", "font.size": 10})
BLUE, ORANGE, GREY, INK = "#2a6fbb", "#d9731a", "#8c8c8c", "#222"
DPI = 300


def save(fig, name):
    fig.savefig(FIG / name, dpi=DPI, bbox_inches="tight", facecolor="white"); plt.close(fig)


def nudge_labels(ax, xs, ys, labels, nums):
    """ラベル向きを左右に振り分け、同側で近接する点は縦にずらす（重なり回避）"""
    side = {}
    for x, y, n in zip(xs, ys, nums):
        left = (y > x and x > 8)
        side[n] = "L" if left else "R"
    for sd in ("L", "R"):
        idx = sorted([k for k, n in enumerate(nums) if side[n] == sd], key=lambda k: ys[k])
        placed = []
        for k in idx:
            ly = np.log(ys[k])
            while any(abs(ly - py) < 0.075 and abs(np.log(xs[k]) - px) < 1.0 for px, py in placed): ly += 0.075
            placed.append((np.log(xs[k]), ly))
            f = np.exp(0.07)
            ax.annotate(labels[k], (xs[k], ys[k]), (xs[k] / f if sd == "L" else xs[k] * f, np.exp(ly)), fontsize=8.5,
                        color=INK, va="center", ha="right" if sd == "L" else "left",
                        arrowprops=dict(arrowstyle="-", color="#bbb", lw=0.5))


def main():
    t = pd.read_csv(OUT / "summary_table.csv").set_index("horse_no")
    t["lab"] = [hname(n) for n in t.index]
    t["labo"] = [f"{hname(n)} {o:.1f}倍({r}人気)" for n, o, r in zip(t.index, t["O_real"], t["real_rank"])]
    p, sc = load_scores()

    # fig1 並列棒（独自人気順）
    d = t.sort_values("custom_rank"); x = np.arange(len(d)); w = 0.4
    fig, ax = plt.subplots(figsize=(13, 5.8))
    ax.bar(x - w/2, d["O_custom"], w, color=BLUE, label="独自オッズ（予想家評価のみ・払戻率80%）")
    ax.bar(x + w/2, d["O_real"], w, color=GREY, label="現実オッズ（単勝）")
    ax.set_yscale("log"); ax.set_ylabel("単勝オッズ（倍・対数軸）")
    ax.set_xticks(x); ax.set_xticklabels([f"{l}（独自{r}位/現実{q}人気）" for r, l, q in zip(d["custom_rank"], d["lab"], d["real_rank"])], fontsize=9, rotation=50, ha="right", rotation_mode="anchor")
    for xi, a, b in zip(x, d["O_custom"], d["O_real"]):
        ax.text(xi - w/2, a * 1.08, f"{a:.1f}", ha="center", fontsize=7, color=BLUE)
        ax.text(xi + w/2, b * 1.08, f"{b:.1f}", ha="center", fontsize=7, color="#555")
    ax.yaxis.grid(True, which="major"); ax.set_axisbelow(True)
    ax.set_title("独自オッズ vs 現実オッズ（独自人気順）", loc="left", fontsize=13)
    ax.legend(frameon=False, loc="upper left"); save(fig, "fig1_odds_comparison.png")

    # fig2 対数散布
    fig, ax = plt.subplots(figsize=(8.5, 8))
    lo, hi = 1.8, 320
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
    xs = np.array([lo, hi]); ax.plot(xs, xs, color="#555", lw=1.2, ls="--", label="完全一致ライン")
    ax.fill_between(xs, xs, hi, color=BLUE, alpha=0.07); ax.fill_between(xs, lo, xs, color=ORANGE, alpha=0.08)
    ax.text(2.1, 150, "過小評価ゾーン（買い妙味）\n現実オッズ > 独自オッズ", color=BLUE, fontsize=10, va="top")
    ax.text(60, 1.95, "過剰人気ゾーン（危険）\n現実オッズ < 独自オッズ", color=ORANGE, fontsize=10)
    col = np.where(t["O_real"] >= t["O_custom"], BLUE, ORANGE)
    ax.scatter(t["O_custom"], t["O_real"], c=col, s=55, edgecolor="white", lw=0.8, zorder=3)
    nudge_labels(ax, t["O_custom"].values, t["O_real"].values, t["labo"].tolist(), t.index.tolist())
    ax.set_xlabel("独自オッズ（対数軸）"); ax.set_ylabel("現実オッズ（対数軸）")
    ax.set_title("対数オッズ比較散布図（45度線より上=過小評価）", loc="left", fontsize=13)
    ax.legend(frameon=False, loc="lower left"); ax.grid(True, which="major"); save(fig, "fig2_distortion_scatter.png")

    # fig3 EV と D_log ランキング
    fig, axs = plt.subplots(1, 2, figsize=(14, 6.5))
    for ax, key, base, ttl in ((axs[0], "EV", 1.0, "期待値 EV（独自勝率×現実オッズ）"), (axs[1], "D_log", 0.0, "対数オッズ比 D_log = ln(P独自/P市場)")):
        s = t.sort_values(key); y = np.arange(len(s))
        ax.barh(y, s[key] - base, left=base, color=np.where(s[key] >= base, BLUE, ORANGE), height=0.7)
        ax.axvline(base, color="#555", lw=1); ax.set_yticks(y); ax.set_yticklabels(s["labo"], fontsize=9)
        for yi, v in zip(y, s[key]):
            ax.text(v + (0.06 if v >= base else -0.06) * (4 if key == "EV" else 1) * (0.25 if key == "EV" else 0.3),
                    yi, f"{v:.2f}", va="center", ha="left" if v >= base else "right", fontsize=8)
        ax.set_title(ttl, loc="left", fontsize=12); ax.xaxis.grid(True); ax.set_axisbelow(True)
        lim = ax.get_xlim(); ax.set_xlim(lim[0] - 0.3 * (lim[1] - lim[0]) * 0.2, lim[1] + 0.08 * (lim[1] - lim[0]))
    axs[0].set_xlabel("EV（青=1.0超の妙味／橙=1.0未満の過剰人気）"); axs[1].set_xlabel("D_log（青=過小評価／橙=過剰人気）")
    fig.suptitle("市場の歪みランキング", x=0.01, ha="left", fontsize=14); fig.tight_layout(); save(fig, "fig3_ev_and_log_distortion.png")

    # fig4 ヒートマップ
    order = t.sort_values("custom_rank").index
    M = sc[list(order)].values
    fig, ax = plt.subplots(figsize=(15, 9.5))
    cm_ = plt.get_cmap("RdBu").copy(); cm_.set_bad("#f1f1f1")
    im = ax.imshow(np.ma.masked_invalid(M), cmap=cm_, vmin=-10, vmax=10, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M[i, j]
            if not np.isnan(v): ax.text(j, i, f"{v:+.0f}", ha="center", va="center", fontsize=8, color="white" if abs(v) >= 7 else INK)
    ax.set_xticks(range(18)); ax.set_xticklabels([t.loc[n, "labo"] for n in order], rotation=60, ha="left", fontsize=9)
    ax.xaxis.tick_top()
    ax.set_yticks(range(22)); ax.set_yticklabels([f"{r.person_id} {r['name']}（{r.channel}）" for _, r in p.iterrows()], fontsize=9)
    ax.set_title("評価ヒートマップ 22名×18頭（列=独自人気順・ラベルに現実オッズ/人気を併記／灰=言及なし）", loc="left", fontsize=13, pad=70)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01); cb.set_label("統一スコア（-3〜+10）")
    for s_ in ax.spines.values(): s_.set_visible(False)
    save(fig, "fig4_consensus_matrix.png")

    # fig5 4象限
    fig, ax = plt.subplots(figsize=(9.5, 7.8))
    ax.scatter(t["S"], t["std_score"], s=40 + t["n_mention"] * 14, c=BLUE, alpha=0.75, edgecolor="white", zorder=3)
    mx, my = t["S"].median(), t["std_score"].median()
    ax.axvline(mx, color="#999", ls="--", lw=1); ax.axhline(my, color="#999", ls="--", lw=1)
    placed = []
    for n, r in t.sort_values(["std_score", "S"]).iterrows():
        k = sum(1 for (px, py) in placed if abs(px - r["S"]) < 12 and abs(py - r["std_score"]) < 0.16)
        placed.append((r["S"], r["std_score"]))
        ax.annotate(r["labo"], (r["S"], r["std_score"]), (6, 4 + 11 * k), textcoords="offset points", fontsize=8.5)
    xl, yl = ax.get_xlim(), ax.get_ylim()
    ax.text(xl[1], yl[1], "高評価×割れる（賛否カオス）", ha="right", va="top", color=ORANGE, fontsize=10)
    ax.text(xl[1], yl[0], "高評価×一致（鉄板コンセンサス）", ha="right", va="bottom", color=BLUE, fontsize=10)
    ax.text(xl[0], yl[1], "低評価×割れる", ha="left", va="top", color="#666", fontsize=10)
    ax.text(xl[0], yl[0], "低評価×一致（不人気コンセンサス）", ha="left", va="bottom", color="#666", fontsize=10)
    ax.set_xlabel("総合スコア S（Mode1）"); ax.set_ylabel("言及者スコアの標準偏差 σ（言及者のみ）")
    ax.set_title("総合スコア vs 意見分裂度（点の大きさ=言及人数）", loc="left", fontsize=13); ax.grid(True); save(fig, "fig5_consensus_vs_chaos.png")

    # fig6 シナリオ比較
    d = t.sort_values("custom_rank"); y = np.arange(18)
    fig, axs = plt.subplots(1, 2, figsize=(15, 7.5), sharey=True)
    for ax, (a, b, la, lb, ttl) in zip(axs, [("P_custom", "wet_P_custom", "良馬場想定", "道悪（雨）想定", "良馬場 vs 道悪シナリオ"),
                                              ("pre_P_custom", "post_P_custom", "枠順確定前（10名）", "枠順確定後（12名）", "枠順確定前 vs 確定後")]):
        ax.barh(y - 0.2, d[a] * 100, 0.4, color=BLUE, label=la); ax.barh(y + 0.2, d[b] * 100, 0.4, color=ORANGE, label=lb)
        ax.scatter(d["P_real"] * 100, y, marker="D", s=38, color="#111", zorder=5, label="現実オッズの市場黙示勝率")
        ax.set_yticks(y); ax.set_yticklabels(d["labo"], fontsize=9)
        ax.set_xlabel("独自勝率（%）"); ax.set_title(ttl, loc="left", fontsize=12); ax.xaxis.grid(True); ax.set_axisbelow(True)
        ax.legend(frameon=False, loc="lower right", fontsize=9)
    axs[0].invert_yaxis()
    fig.suptitle("シナリオ別 独自勝率 と 現実オッズの市場黙示勝率（◆）の比較（τ=1.0）", x=0.01, ha="left", fontsize=14)
    fig.tight_layout(); save(fig, "fig6_scenario_comparison.png")
    print("6図を output/figures/ に出力")

if __name__ == "__main__":
    main()
