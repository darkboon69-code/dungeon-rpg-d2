"""Phase 3a: 比較図4種（300dpi PNG・日本語フォント）を charts/ に生成し、文字欠け・ラベル重なりを自動検査する。
オッズ更新後は 00 → 02 → 03 → 04 の順に再実行すればグラフも更新される。"""
import json, pathlib, warnings, itertools
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = "IPAGothic"
plt.rcParams.update({"font.family": FONT, "axes.unicode_minus": False, "axes.edgecolor": "#666666",
                     "axes.labelcolor": "#191919", "xtick.color": "#666666", "ytick.color": "#666666",
                     "axes.grid": True, "grid.color": "#e7e7e7", "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "axes.spines.top": False, "axes.spines.right": False})
BLUE, ORANGE, AQUA, RED, INK, INK2 = "#257de0", "#f47230", "#00b894", "#dc3c3d", "#191919", "#666666"
ms = json.load(open(ROOT / "data/model_summary.json"))
H = ms["horses"]; w = ms["params"]["w"]
lab = lambda d: f"{d['horse_no']} {d['horse_name']}"
qa = {"font": FONT, "font_found": FONT in {f.name for f in font_manager.fontManager.ttflist}, "charts": {}}

def overlaps(fig, texts):
    fig.canvas.draw(); r = fig.canvas.get_renderer()
    bb = [t.get_window_extent(r).expanded(1.02, 1.05) for t in texts if t.get_text()]
    tx = [t for t in texts if t.get_text()]
    pairs = [(tx[i].get_text()[:12], tx[j].get_text()[:12]) for i, j in itertools.combinations(range(len(bb)), 2) if bb[i].overlaps(bb[j])]
    qa.setdefault("overlap_pairs", []).extend(pairs)
    return len(pairs)

def relax(fig, ax, texts, points, iters=400):
    """データ点ラベルの簡易反発配置（ラベル同士・他の点と重ならない位置へ移動）"""
    fig.canvas.draw(); r = fig.canvas.get_renderer(); inv = ax.transData.inverted()
    pts = [ax.transData.transform(p) for p in points]
    for _ in range(iters):
        moved = False
        bbs = [t.get_window_extent(r).expanded(1.06, 1.25) for t in texts]
        for i, t in enumerate(texts):
            x, y = ax.transData.transform(t.get_position()); dx = dy = 0.0
            for j, b in enumerate(bbs):
                if i != j and bbs[i].overlaps(b):
                    cy = (bbs[i].y0 + bbs[i].y1) / 2 - (b.y0 + b.y1) / 2
                    cx = (bbs[i].x0 + bbs[i].x1) / 2 - (b.x0 + b.x1) / 2
                    dy += 3 if cy >= 0 else -3; dx += 1.5 if cx >= 0 else -1.5
            for k, p in enumerate(pts):
                if k != i and bbs[i].expanded(1.05, 1.2).contains(*p):
                    dy += 3 if (bbs[i].y0 + bbs[i].y1) / 2 >= p[1] else -3
            if dx or dy:
                t.set_position(inv.transform((x + dx, y + dy))); moved = True
        if not moved: break
        fig.canvas.draw()

def save(fig, name, n_overlap):
    with warnings.catch_warnings(record=True) as wl:
        warnings.simplefilter("always")
        fig.savefig(ROOT / "charts" / name, dpi=300, bbox_inches="tight", facecolor="white")
    missing = [str(x.message) for x in wl if "missing" in str(x.message).lower() or "glyph" in str(x.message).lower()]
    qa["charts"][name] = {"label_overlaps": n_overlap, "missing_glyph_warnings": len(missing)}
    plt.close(fig)

# 図1 独自オッズ vs 現実オッズ（対数散布図＋45度線）
fig, ax = plt.subplots(figsize=(11, 8.5))
xs = [d["real_odds"] for d in H]; ys = [d["own_odds"] for d in H]
lo, hi = min(xs + ys) * 0.7, max(xs + ys) * 3.0
ax.plot([lo, hi], [lo, hi], ls="--", color=INK2, lw=1.2, label="45度線（独自＝現実）")
buy = [d for d in H if d["judge"] == "購入候補"]
ax.scatter(xs, ys, s=70, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3, label="出走馬")
if buy: ax.scatter([d["real_odds"] for d in buy], [d["own_odds"] for d in buy], s=160, facecolor="none",
                   edgecolor=AQUA, linewidth=2.2, zorder=4, label="購入候補（統合EV 110円以上）")
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
ax.set_xlabel("現実単勝オッズ（倍・対数）"); ax.set_ylabel("独自オッズ（倍・対数）＝0.8÷m")
ax.set_title("図1 独自オッズ vs 現実オッズ（45度線より下＝予想家評価に対し現実で過小人気）", fontsize=13, color=INK, loc="left")
ax.text(0.98, 0.03, "↘ 線より下：狙い目（過小人気）", transform=ax.transAxes, ha="right", color=INK2, fontsize=10)
ax.text(0.02, 0.97, "↖ 線より上：過剰人気", transform=ax.transAxes, ha="left", va="top", color=INK2, fontsize=10)
groups = {}
for d in H: groups.setdefault(round(d["own_odds"], 6), []).append(d)
texts, anchors = [], []
for g in groups.values():
    if len(g) == 1:
        d = g[0]; texts.append(ax.text(d["real_odds"] * 1.07, d["own_odds"], lab(d), fontsize=9, color=INK, va="center", zorder=5))
        anchors.append((d["real_odds"], d["own_odds"]))
    else:   # 同値（S≤0 で m=ε 下限）の馬は1つのラベルにまとめる
        g = sorted(g, key=lambda d: d["horse_no"]); x0 = min(d["real_odds"] for d in g)
        txt = "同値グループ（独自オッズ " + f"{g[0]['own_odds']:.0f}倍）：\n" + "、".join(lab(d) for d in g[:3]) + "\n" + "、".join(lab(d) for d in g[3:])
        texts.append(ax.text(x0, g[0]["own_odds"] * 1.35, txt, fontsize=9, color=INK, va="bottom", ha="left", zorder=5))
        anchors.append((x0, g[0]["own_odds"]))
leg = ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.92), frameon=False, fontsize=9)
relax(fig, ax, texts, list(zip(xs, ys)))
fixed = [ax.title] + [t for t in ax.texts if t not in texts] + leg.get_texts()
save(fig, "chart01_odds_scatter.png", overlaps(fig, texts + fixed))

# 図2 独自勝率 m vs 市場支持率 q（独自人気順・横棒）
S2 = sorted(H, key=lambda d: -d["own_rank"])
fig, ax = plt.subplots(figsize=(11, 10)); bh = 0.38
yi = list(range(len(S2)))
ax.barh([i + bh / 2 for i in yi], [d["m"] * 100 for d in S2], bh, color=BLUE, label="独自勝率 m（予想家評価のみ）")
ax.barh([i - bh / 2 for i in yi], [d["q"] * 100 for d in S2], bh, color=ORANGE, label="市場支持率 q（正規化）")
ax.set_yticks(yi); ax.set_yticklabels([f"{d['horse_no']} {d['horse_name']}（独{d['own_rank']}/現{d['real_rank']}）" for d in S2], fontsize=9)
ax.set_xlabel("勝率（%）"); ax.legend(frameon=False, loc="lower right"); ax.grid(axis="y", visible=False)
ax.set_title("図2 独自人気順の勝率比較：独自勝率 m vs 市場支持率 q\n（括弧内＝独自人気／現実人気、上から独自人気順）", fontsize=13, loc="left", color=INK)
save(fig, "chart02_prob_comparison.png", overlaps(fig, ax.get_yticklabels()))

# 図3 歪みランキング（対数オッズ比 L と Zスコア：同じ並びの2パネル）
S3 = sorted(H, key=lambda d: d["Z"])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 8), sharey=True)
yl = [lab(d) for d in S3]
for a, key, ttl in ((a1, "L", "対数オッズ比 L（ロジット歪み）"), (a2, "Z", "標準化歪み Zスコア")):
    vals = [d[key] for d in S3]
    a.barh(yl, vals, color=[BLUE if v >= 0 else ORANGE for v in vals], height=0.7)
    a.axvline(0, color=INK2, lw=0.8); a.set_title(ttl, fontsize=12, color=INK)
a2.axvline(1.5, color=RED, ls="--", lw=1.3, label="Z=+1.5（高歪み注目）"); a2.axvline(-1.5, color=RED, ls=":", lw=1.3, label="Z=−1.5")
a2.legend(frameon=False, loc="lower right", fontsize=9)
fig.suptitle("図3 数学的歪みランキング（青＝割安な正の歪み／橙＝割高な負の歪み）", fontsize=13, x=0.01, ha="left", color=INK)
fig.tight_layout()
save(fig, "chart03_distortion_zscore.png", overlaps(fig, a1.get_yticklabels()))

# 図4 3種期待値（独自・現実・統合）横棒グループ
S4 = sorted(H, key=lambda d: -d["horse_no"])
fig, ax = plt.subplots(figsize=(11, 13)); bh = 0.27
for k, (key, c, nm) in enumerate((("EV_own", BLUE, "独自EV（m×オッズ）"), ("EV_real", ORANGE, "現実EV（q×オッズ）"),
                                  ("EV_int", AQUA, f"統合EV（w={w:.2f}）"))):
    ax.barh([i + (1 - k) * bh for i in range(18)], [d[key] for d in S4], bh, color=c, label=nm)
ax.axvline(100, color=RED, ls=":", lw=1.4, label="100円（損益分岐）"); ax.axvline(110, color=RED, ls="--", lw=1.4, label="110円（購入候補）")
ax.set_yticks(range(18)); ax.set_yticklabels([lab(d) for d in S4], fontsize=10)
ax.set_xlabel("100円あたり期待値（円）"); ax.legend(frameon=False, loc="lower right", fontsize=9); ax.grid(axis="y", visible=False)
ax.set_title("図4 3種類の期待値比較（現実オッズに対する100円あたり期待値）", fontsize=13, loc="left", color=INK)
save(fig, "chart04_ev_3types.png", overlaps(fig, ax.get_yticklabels()))

json.dump(qa, open(ROOT / "logs/chart_qa.json", "w"), ensure_ascii=False, indent=1)
for n, v in qa["charts"].items(): print(f"{n}: 重なり {v['label_overlaps']} / 文字欠け警告 {v['missing_glyph_warnings']}")
print(f"font={FONT} found={qa['font_found']}")
