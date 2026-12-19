"""Phase 2: 設計書3・4章の数式で独自勝率・歪み・3種期待値をPython検算し data/model_summary.json へ出力"""
import json, math, pathlib, sys, statistics
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "scripts"))
from config import *
recs = json.load(open(ROOT / "data/extracted_evaluations.json"))
odds = {o["horse_no"]: o for o in json.load(open(ROOT / "data/real_odds.json"))["odds"]}
pts = {t[0]: t[3] for t in TIERS}
H = range(1, 19)

def model(mode=MODE, w=W_MAIN, neg_on=NEG_ON, dedup_on=DEDUP_ON, eps=EPS, tau=TAU):
    S = {i: 0.0 for i in H}
    for r in recs:
        b = pts[r["tier"]]; b = b * neg_on if b < 0 else b
        ind = 0 if (dedup_on and r["is_duplicate_person"]) else 1
        S[r["horse_no"]] += b * CAT_W[r["category"]] * STAGE_W[r["stance_stage"]] * ind
    sp = {i: max(S[i], 0) + eps for i in H}; mA = {i: sp[i] / sum(sp.values()) for i in H}
    ex = {i: math.exp(S[i] / tau) for i in H}; mB = {i: ex[i] / sum(ex.values()) for i in H}
    m = mA if mode == 1 else mB
    O = {i: odds[i]["real_odds"] for i in H}
    qr = {i: R / O[i] for i in H}; sq = sum(qr.values()); q = {i: qr[i] / sq for i in H}
    L = {i: math.log((m[i] / (1 - m[i])) / (q[i] / (1 - q[i]))) for i in H}
    Lm, Ls = statistics.mean(L.values()), statistics.pstdev(L.values())
    out = []
    for i in H:
        D = m[i] / q[i]; p = w * m[i] + (1 - w) * q[i]; p2 = W_CMP * m[i] + (1 - W_CMP) * q[i]
        M = (m[i] + q[i]) / 2
        ev_int = 100 * p * O[i]
        judge = "購入候補" if (ev_int >= BUY_EV and D > 1 / R) else ("原則見送り" if (ev_int > HOLD_EV and D > 1 / R) else "見送り")
        out.append(dict(horse_no=i, horse_name=odds[i]["horse_name"], S=S[i], m_A=mA[i], m_B=mB[i], m=m[i],
            own_odds=R / m[i], real_odds=O[i], q_raw=qr[i], q=q[i], D_ratio=D, delta_p=m[i] - q[i], L=L[i],
            k_KL=m[i] * math.log(m[i] / q[i]), js=0.5 * (m[i] * math.log(m[i] / M) + q[i] * math.log(q[i] / M)),
            Z=(L[i] - Lm) / Ls, w_min=((1 / R - 1) / (D - 1)) if D > 1 / R else None,
            p=p, int_odds=R / p, EV_own=100 * m[i] * O[i], EV_real=100 * q[i] * O[i], EV_int=ev_int,
            EV_int_cmp=100 * p2 * O[i], judge=judge))
    for key, rk in (("m", "own_rank"), ("real_odds", "real_rank")):
        srt = sorted(out, key=lambda d: -d[key] if key == "m" else d[key])
        for d in out: d[rk] = 1 + sum(1 for e in out if (e[key] > d[key] if key == "m" else e[key] < d[key]))
    kpi = dict(sum_m=sum(d["m"] for d in out), sum_q=sum(d["q"] for d in out), sum_p=sum(d["p"] for d in out),
               sum_q_raw=sq, D_KL=sum(d["k_KL"] for d in out), D_JS=sum(d["js"] for d in out),
               n_buy=sum(d["judge"] == "購入候補" for d in out))
    return out, kpi

if __name__ == "__main__":
    out, kpi = model()
    _, kpiB = model(mode=2)
    json.dump(dict(params=dict(R=R, w=W_MAIN, w_cmp=W_CMP, mode=MODE, eps=EPS, tau=TAU, neg_on=NEG_ON, dedup_on=DEDUP_ON),
                   horses=out, kpi=kpi, kpi_softmax=kpiB,
                   horses_softmax=model(mode=2)[0]), open(ROOT / "data/model_summary.json", "w"), ensure_ascii=False, indent=1)
    prog_p = ROOT / "data/progress.json"; prog = json.load(open(prog_p)); prog["phase_2"] = "completed"
    json.dump(prog, open(prog_p, "w"), indent=1)
    print(f"Σm={kpi['sum_m']:.6f} Σq={kpi['sum_q']:.6f} Σp={kpi['sum_p']:.6f} Σq_raw={kpi['sum_q_raw']:.4f}")
    print(f"D_KL={kpi['D_KL']:.4f} D_JS={kpi['D_JS']:.4f} 購入候補={kpi['n_buy']}頭（Softmax時 {kpiB['n_buy']}頭）")
    print("独自人気TOP6: " + " ".join(f"{d['horse_no']}{d['horse_name'][:4]}({d['own_odds']:.1f})" for d in sorted(out, key=lambda d: d['own_rank'])[:6]))
    for d in sorted(out, key=lambda d: -d["EV_int"])[:6]:
        print(f" {d['horse_no']:>2} {d['horse_name']:<8} O={d['real_odds']:>6.1f} m={d['m']:.3f} q={d['q']:.3f} D={d['D_ratio']:.2f} EV統合={d['EV_int']:.1f} {d['judge']}")
    print("phase_2: completed")
