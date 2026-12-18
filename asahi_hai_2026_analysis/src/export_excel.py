"""全成果物を1つのExcelブックにまとめる: output/asahi_hai_2026_analysis.xlsx"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.formatting.rule import ColorScaleRule, CellIsRule
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from common import *

HDR = PatternFill("solid", fgColor="2A6FBB"); WHITE = Font(color="FFFFFF", bold=True)
FMT = {"P_custom": "0.0%", "P_real": "0.0%", "dP": "+0.0%;-0.0%", "kelly_quarter": "0.0%", "divergence_pct": "+0;-0",
       "M2_P_custom": "0.0%", "M3_P_custom": "0.0%", "wet_P_custom": "0.0%", "pre_P_custom": "0.0%", "post_P_custom": "0.0%"}


def sheet(wb, name, df, fmt=None, freeze="C2", widths=None):
    ws = wb.create_sheet(name)
    ws.append(list(df.columns))
    for r in df.itertuples(index=False):
        ws.append([None if (isinstance(v, float) and pd.isna(v)) else v for v in r])
    for c in ws[1]:
        c.fill, c.font, c.alignment = HDR, WHITE, Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 32
    for j, col in enumerate(df.columns, 1):
        L = get_column_letter(j)
        f = (fmt or {}).get(col) or ("0.00" if df[col].dtype.kind == "f" else None)
        if f:
            for cell in ws[L][1:]: cell.number_format = f
        ws.column_dimensions[L].width = (widths or {}).get(col, max(9, min(26, len(str(col)) * 1.6 + 2)))
    ws.freeze_panes = freeze
    return ws


def main():
    t = pd.read_csv(OUT / "summary_table.csv")
    t.insert(2, "馬", [hname(n) for n in t["horse_no"]])
    wb = Workbook(); ws = wb.active; ws.title = "概要"
    rows = [("朝日杯FS2026 予想家コンセンサス独自オッズ＆市場歪み分析", ""), ("対象", "2026-12-20 阪神11R 第78回朝日杯フューチュリティS（芝1600m・18頭）"),
            ("入力", "YouTube 10チャンネル・全22名の評価（言及なし=空欄）"),
            ("現実オッズ", "data/real_odds.csv の値（取得元は data/real_odds_meta.txt）。独自オッズの計算には未使用"),
            ("再生成", "real_odds.csv を更新し python3 asahi_hai_2026_analysis/src/run_all.py"), ("", ""),
            ("シート", "内容"), ("サマリー", "独自/現実オッズ・EV・歪み指標（独自人気順）。EV>1=青、<1=橙"),
            ("評価マトリクス", "22名×18頭 スコア(-3〜+10)ヒートマップ"), ("評価根拠", "各セルの採点根拠"),
            ("モード比較", "Mode1/2/3の順位・勝率・オッズ"), ("感度分析", "τ=0.7/1.0/1.3"), ("グローバル指標", "KL/JS/ρ/τ_K/R"),
            ("賛否分裂", "言及・肯定・否定数、平均、σ"), ("シナリオ", "良馬場/道悪、確定前/確定後"), ("道悪フラグ", "道悪シナリオの根拠"),
            ("現実オッズ", "入力オッズ"), ("図1〜6", "比較図"), ("注意", "分析は馬券購入の推奨ではありません")]
    for r in rows: ws.append(list(r))
    ws["A1"].font = Font(bold=True, size=14); ws.column_dimensions["A"].width = 16; ws.column_dimensions["B"].width = 90
    for c in ws[7]: c.font = Font(bold=True)

    cols = ["horse_no", "馬", "S", "P_custom", "O_custom", "custom_rank", "O_real", "real_rank", "P_real", "EV", "divergence_pct", "D_log", "dP", "d_rank", "kelly_quarter"]
    names = {"horse_no": "馬番", "S": "総合S", "P_custom": "独自勝率", "O_custom": "独自オッズ", "custom_rank": "独自人気", "O_real": "現実オッズ", "real_rank": "現実人気",
             "P_real": "市場黙示勝率", "EV": "EV", "divergence_pct": "乖離率%", "D_log": "対数オッズ比", "dP": "確率エッジ", "d_rank": "人気順位差", "kelly_quarter": "1/4ケリー"}
    s = t[cols].rename(columns=names)
    f = {names[k]: v for k, v in FMT.items() if k in names} | {"独自オッズ": "0.0", "現実オッズ": "0.0", "総合S": "0.0"}
    w1 = sheet(wb, "サマリー", s, f, "C2", {"馬": 20})
    n = len(s) + 1
    for col in ("J", "L"):  # EV, D_log
        base = 1 if col == "J" else 0
        w1.conditional_formatting.add(f"{col}2:{col}{n}", CellIsRule(operator="greaterThan", formula=[str(base)], fill=PatternFill("solid", bgColor="CFE0F5")))
        w1.conditional_formatting.add(f"{col}2:{col}{n}", CellIsRule(operator="lessThan", formula=[str(base)], fill=PatternFill("solid", bgColor="FBDCC0")))

    p, sc = load_scores()
    m = p.copy()
    for h in range(1, 19): m[hname(h)] = sc[h].values
    wm = sheet(wb, "評価マトリクス", m.rename(columns={"person_id": "ID", "channel": "チャンネル", "name": "名前", "category": "区分", "timing": "収録時期", "full_eval": "全頭評価"}), None, "D2",
               {"チャンネル": 20, "名前": 14})
    for c in wm[1][6:]: c.alignment = Alignment(text_rotation=60, horizontal="center", vertical="bottom"); wm.column_dimensions[c.column_letter].width = 6
    wm.row_dimensions[1].height = 110
    rng = f"G2:{get_column_letter(wm.max_column)}{wm.max_row}"
    wm.conditional_formatting.add(rng, ColorScaleRule(start_type="num", start_value=-3, start_color="F4A582", mid_type="num", mid_value=0, mid_color="F7F7F7", end_type="num", end_value=10, end_color="2166AC"))
    for row in wm.iter_rows(min_row=2, min_col=7):
        for c in row: c.alignment = Alignment(horizontal="center"); c.number_format = "0"

    sheet(wb, "評価根拠", pd.read_csv(DATA / "evaluator_notes.csv"), None, "A2", {"evidence": 60, "rule": 22, "channel": 20})
    md = t[["horse_no", "馬", "custom_rank", "M2_rank", "M3_rank", "P_custom", "M2_P_custom", "M3_P_custom", "O_custom", "M2_O_custom", "M3_O_custom", "EV", "M2_EV", "M3_EV"]]
    md.columns = ["馬番", "馬", "M1順位", "M2順位", "M3順位", "M1勝率", "M2勝率", "M3勝率", "M1オッズ", "M2オッズ", "M3オッズ", "M1_EV", "M2_EV", "M3_EV"]
    sheet(wb, "モード比較", md, {"M1勝率": "0.0%", "M2勝率": "0.0%", "M3勝率": "0.0%", "M1オッズ": "0.0", "M2オッズ": "0.0", "M3オッズ": "0.0"}, "C2", {"馬": 20})
    sheet(wb, "感度分析", pd.read_csv(OUT / "sensitivity" / "sensitivity_all_tau.csv").assign(馬=lambda d: d["horse_no"].map(hname))[
        ["tau", "horse_no", "馬", "P_custom", "O_custom", "custom_rank", "EV", "D_log"]], {"P_custom": "0.0%", "O_custom": "0.0"}, "D2", {"馬": 20})
    sheet(wb, "グローバル指標", pd.read_csv(OUT / "global_metrics.csv"), {"overround_R": "0.000", "KL": "0.000", "JS": "0.000", "spearman_rho": "0.000", "kendall_tau": "0.000", "top_P": "0.0%", "sum_P_custom": "0.0000", "sum_P_real": "0.0000"}, "A2")
    cs = t[["horse_no", "馬", "n_mention", "n_pos", "n_neg", "mean_score", "std_score"]].sort_values("std_score", ascending=False)
    cs.columns = ["馬番", "馬", "言及人数", "肯定", "否定", "平均", "標準偏差σ"]
    sheet(wb, "賛否分裂", cs, {"言及人数": "0", "肯定": "0", "否定": "0"}, "C2", {"馬": 20})
    sc_ = t.sort_values("custom_rank")[["horse_no", "馬", "P_custom", "wet_P_custom", "wet_O_custom", "wet_EV", "custom_rank", "wet_rank", "pre_avg_score", "post_avg_score",
                                        "post_minus_pre_score", "pre_P_custom", "post_P_custom", "pre_rank", "post_rank"]]
    sc_.columns = ["馬番", "馬", "良馬場勝率", "道悪勝率", "道悪オッズ", "道悪EV", "良馬場順位", "道悪順位", "確定前平均", "確定後平均", "後-前", "確定前勝率", "確定後勝率", "確定前順位", "確定後順位"]
    sheet(wb, "シナリオ", sc_, {"良馬場勝率": "0.0%", "道悪勝率": "0.0%", "確定前勝率": "0.0%", "確定後勝率": "0.0%", "道悪オッズ": "0.0"}, "C2", {"馬": 20})
    sheet(wb, "道悪フラグ", pd.read_csv(DATA / "wet_flags.csv"), None, "A2", {"evidence": 50})
    sheet(wb, "現実オッズ", pd.read_csv(DATA / "real_odds.csv"), {"real_odds": "0.0"}, "A2", {"horse_name": 20})
    ttl = ["図1 独自vs現実オッズ", "図2 対数散布図", "図3 EV・対数比", "図4 ヒートマップ", "図5 分裂度", "図6 シナリオ"]
    for i, (fn, t_) in enumerate(zip(sorted(p_.name for p_ in FIG.glob("fig*.png")), ttl), 1):
        w = wb.create_sheet(f"図{i}"); w["A1"] = t_; w["A1"].font = Font(bold=True, size=13)
        img = Image(str(FIG / fn)); k = min(1.0, 1300 / img.width); img.width, img.height = int(img.width * k), int(img.height * k)
        w.add_image(img, "A3")
    out = OUT / "asahi_hai_2026_analysis.xlsx"
    wb.save(out); print("出力:", out)

if __name__ == "__main__":
    main()
