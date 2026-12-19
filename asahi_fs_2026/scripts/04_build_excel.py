"""Phase 3b: 全8シートのExcelブックを生成（集計・勝率・オッズ・歪み・期待値・判定・最適wはすべてExcel数式）"""
import json, pathlib, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.formatting.rule import FormulaRule, CellIsRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.drawing.image import Image as XLImage
from openpyxl.chart import BarChart, Reference
from openpyxl.utils import get_column_letter as CL
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "scripts"))
from config import *

recs = json.load(open(ROOT / "data/extracted_evaluations.json"))
odds = json.load(open(ROOT / "data/real_odds.json")); master = json.load(open(ROOT / "data/master_horses.json"))
excl = json.load(open(ROOT / "data/exclusion_log.json"))
HS = master["horses"]
S1, S2, S3, S4 = "01_基本設定・現実オッズ入力", "02_総合ダッシュボード・3種期待値", "03_乖離・歪み数学分析", "04_比較図・ビジュアル分析"
S5, S6, S7, S8 = "05_馬別×予想家評価マトリクス", "06_全予想家データ明細", "07_除外・クレンジング監査ログ", "08_買う前確認・レース後検証"
Q = lambda s: f"'{s}'"

# ---- styles ----
F_IN = PatternFill("solid", fgColor="FFF9E1"); FONT_IN = Font(color="0000FF", bold=True)
F_HEAD = PatternFill("solid", fgColor="1F3864"); FONT_HEAD = Font(color="FFFFFF", bold=True)
F_SUB = PatternFill("solid", fgColor="D9E1F2"); F_KPI = PatternFill("solid", fgColor="EDEDED")
FONT_T = Font(bold=True, size=14, color="1F3864"); FONT_N = Font(color="000000"); FONT_NOTE = Font(color="666666", italic=True, size=9)
THIN = Side(style="thin", color="BFBFBF"); BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
G_FILL = PatternFill("solid", fgColor="C6EFCE"); Y_FILL = PatternFill("solid", fgColor="FFF2CC"); GRAY_FONT = Font(color="A6A6A6")
FMT = {"odds": '0.0"倍"', "prob": "0.0%", "ev": '0.0"円"', "ratio": '0.00"倍"', "dist": "0.000", "score": "0.0", "int": "0"}
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

wb = Workbook()
ws1 = wb.active; ws1.title = S1
ws2, ws3, ws4, ws5, ws6, ws7, ws8 = (wb.create_sheet(s) for s in (S2, S3, S4, S5, S6, S7, S8))

def name(nm, sheet, ref): wb.defined_names[nm] = DefinedName(nm, attr_text=f"{Q(sheet)}!{ref}")
def head(ws, row, col, labels, fill=F_HEAD, font=FONT_HEAD):
    for j, t in enumerate(labels):
        c = ws.cell(row, col + j, t); c.fill = fill; c.font = font; c.alignment = CENTER; c.border = BOX
def put(ws, r, c, v, fmt=None, inp=False, bold=False):
    cell = ws.cell(r, c, v); cell.border = BOX
    if fmt: cell.number_format = FMT.get(fmt, fmt)
    if inp: cell.fill = F_IN; cell.font = FONT_IN
    elif bold: cell.font = Font(bold=True)
    return cell
def title(ws, text, note=None):
    ws["A1"] = text; ws["A1"].font = FONT_T
    if note: ws["A2"] = note; ws["A2"].font = FONT_NOTE
def widths(ws, w):
    for k, v in w.items(): ws.column_dimensions[k].width = v

# ======================= Sheet1 基本設定・現実オッズ入力 =======================
title(ws1, "第78回 朝日杯FS（2026/12/20 阪神11R 芝1600m外）基本設定・現実オッズ入力",
      "黄色セル（青文字）が入力欄。締切直前の単勝オッズを I列に上書きすると全シートが自動再計算されます。")
head(ws1, 3, 1, ["パラメータ", "値", "説明"])
params = [("P_R", "払戻率 R（JRA単勝）", R, "0.000", "独自オッズ＝R÷m、q_raw＝R÷オッズ"),
          ("P_W", "信頼度 w（メイン）", W_MAIN, "0.00", "統合勝率 p＝w×m＋(1−w)×q"),
          ("P_W2", "信頼度 w（比較用）", W_CMP, "0.00", "比較用の統合期待値"),
          ("P_MODE", "変換モード（1=比例配分 / 2=Softmax）", MODE, "0", "S→独自勝率 m の変換方式"),
          ("P_EPS", "ε（比例配分の下限値）", EPS, "0.00", "m＝(max(S,0)+ε)/Σ"),
          ("P_TAU", "τ（Softmax温度）", TAU, "0.0", "小さいほど上位集中"),
          ("P_NEG", "マイナス評価の反映（1=ON / 0=OFF）", NEG_ON, "0", "Tier5・Tier6の負点を反映するか"),
          ("P_DEDUP", "重複出演の除外（1=除外 / 0=含める）", DEDUP_ON, "0", "同一人物2件目以降（じゃい）"),
          ("P_BUY", "購入候補ライン（円）", BUY_EV, "0", "統合EV≧この値かつ乖離率>1/R"),
          ("P_HOLD", "原則見送り下限（円）", HOLD_EV, "0", "この値超〜購入ライン未満"),
          ("P_Z", "高歪み Zスコア閾値", Z_TH, "0.0", "|Z|≧閾値を強調")]
for k, (nm, lab, v, f, note) in enumerate(params):
    r = 4 + k; put(ws1, r, 1, lab); put(ws1, r, 2, v, f, inp=True); put(ws1, r, 3, note).font = FONT_NOTE
    name(nm, S1, f"$B${r}")
dv01 = DataValidation(type="list", formula1='"0,1"', allow_blank=False); ws1.add_data_validation(dv01)
dv12 = DataValidation(type="list", formula1='"1,2"', allow_blank=False); ws1.add_data_validation(dv12)
dv12.add("B7"); dv01.add("B10"); dv01.add("B11")
dvw = DataValidation(type="decimal", operator="between", formula1="0", formula2="1"); ws1.add_data_validation(dvw); dvw.add("B5"); dvw.add("B6")

r0 = 17; head(ws1, r0 - 1, 1, ["統一Tier", "記号", "定義", "配点"])
for k, (t, sym, desc, p) in enumerate(TIERS):
    r = r0 + k; put(ws1, r, 1, t); put(ws1, r, 2, sym); put(ws1, r, 3, desc); put(ws1, r, 4, p, "0.0", inp=True)
name("T_TIER", S1, f"$A${r0}:$A${r0+6}"); name("T_SYM", S1, f"$B${r0}:$B${r0+6}"); name("T_PTS", S1, f"$D${r0}:$D${r0+6}")
r0 = 26; head(ws1, r0 - 1, 1, ["予想家属性", "ウェイト"])
for k, c in enumerate(CATS): put(ws1, r0 + k, 1, c); put(ws1, r0 + k, 2, CAT_W[c], "0.00", inp=True)
name("CAT_NAME", S1, f"$A${r0}:$A${r0+4}"); name("CAT_W", S1, f"$B${r0}:$B${r0+4}")
r0 = 33; head(ws1, r0 - 1, 1, ["スタンス（鮮度）", "ウェイト"])
for k, s in enumerate(STAGES): put(ws1, r0 + k, 1, s); put(ws1, r0 + k, 2, STAGE_W[s], "0.00", inp=True)
name("STG_NAME", S1, f"$A${r0}:$A${r0+2}"); name("STG_W", S1, f"$B${r0}:$B${r0+2}")

head(ws1, 3, 6, ["馬番", "枠番", "馬名", "現実単勝オッズ", "生支持率 q_raw", "現実人気"])
om = {o["horse_no"]: o for o in odds["odds"]}
for h in HS:
    r = 3 + h["horse_no"]
    put(ws1, r, 6, h["horse_no"]); put(ws1, r, 7, h["waku"]); put(ws1, r, 8, h["horse_name"])
    put(ws1, r, 9, om[h["horse_no"]]["real_odds"], "odds", inp=True)
    put(ws1, r, 10, f"=P_R/I{r}", "prob"); put(ws1, r, 11, f"=_xlfn.RANK.EQ(I{r},$I$4:$I$21,1)", "int")
put(ws1, 22, 8, "支持率合計 Σq_raw", bold=True); put(ws1, 22, 10, "=SUM(J4:J21)", "prob", bold=True)
put(ws1, 22, 11, '=IF(AND(J22>=0.95,J22<=1.05),"OK（95〜105%）","入力ミス警告")', bold=True)
name("ODDS", S1, "$I$4:$I$21")
m = odds["meta"]
for k, t in enumerate([f"出典：{m['source']}", f"公式時刻（JST）：{m['official_datetime_jst']}（取得 UTC {m['fetched_at_utc']}）", m["note"]]):
    ws1.cell(24 + k, 6, t).font = FONT_NOTE
ws1.freeze_panes = "A4"
widths(ws1, {"A": 36, "B": 10, "C": 34, "D": 8, "E": 3, "F": 6, "G": 6, "H": 18, "I": 15, "J": 15, "K": 18})

# ======================= Sheet6 全予想家データ明細 =======================
title(ws6, "全予想家データ明細（1評価＝1行・SUMIFS/COUNTIFS の参照元）",
      "L〜Q列は数式（Tier配点・属性W・鮮度W・重複係数を『01_基本設定』から参照）。元表記・根拠は元ファイル記載事実のみ。")
H6 = ["evaluator_id", "チャンネル名", "予想家名", "属性", "スタンス", "重複フラグ(1=重複)", "馬番", "馬名", "元表記", "統一Tier",
      "記号", "基本点", "反映点", "属性W", "鮮度W", "重複係数", "加重点", "雨・道悪言及", "根拠要約", "元ファイル", "照合キー"]
head(ws6, 3, 1, H6)
r1 = 4; rN = r1 + len(recs) - 1
for k, x in enumerate(recs):
    r = r1 + k
    vals = [x["evaluator_id"], x["channel_name"], x["evaluator_name"], x["category"], x["stance_stage"],
            1 if x["is_duplicate_person"] else 0, x["horse_no"], x["horse_name"], x["raw_label"], x["tier"]]
    for j, v in enumerate(vals): ws6.cell(r, 1 + j, v)
    ws6.cell(r, 11, f"=INDEX(T_SYM,MATCH(J{r},T_TIER,0))")
    ws6.cell(r, 12, f"=INDEX(T_PTS,MATCH(J{r},T_TIER,0))").number_format = FMT["score"]
    ws6.cell(r, 13, f"=IF(L{r}<0,L{r}*P_NEG,L{r})").number_format = FMT["score"]
    ws6.cell(r, 14, f"=INDEX(CAT_W,MATCH(D{r},CAT_NAME,0))").number_format = "0.00"
    ws6.cell(r, 15, f"=INDEX(STG_W,MATCH(E{r},STG_NAME,0))").number_format = "0.00"
    ws6.cell(r, 16, f"=IF(AND(P_DEDUP=1,F{r}=1),0,1)")
    ws6.cell(r, 17, f"=M{r}*N{r}*O{r}*P{r}").number_format = FMT["score"]
    ws6.cell(r, 18, x["rain_note"]); ws6.cell(r, 19, x["reason_short"]); ws6.cell(r, 20, x["source_file"])
    ws6.cell(r, 21, f'=A{r}&"|"&G{r}')
for nm, col in (("D_ID", "A"), ("D_NO", "G"), ("D_TIER", "J"), ("D_SYM", "K"), ("D_BASE", "L"), ("D_PTS", "M"),
                ("D_W", "Q"), ("D_RAIN", "R"), ("D_KEY", "U"), ("D_FILE", "T")):
    name(nm, S6, f"${col}${r1}:${col}${rN}")
ws6.auto_filter.ref = f"A3:U{rN}"; ws6.freeze_panes = "D4"
widths(ws6, {"A": 11, "B": 26, "C": 26, "D": 16, "E": 17, "F": 9, "G": 6, "H": 16, "I": 30, "J": 8, "K": 5, "L": 7,
             "M": 7, "N": 7, "O": 7, "P": 7, "Q": 7, "R": 10, "S": 32, "T": 16, "U": 12})

# ======================= Sheet2 総合ダッシュボード =======================
title(ws2, "総合ダッシュボード：独自オッズ vs 現実オッズ・3種期待値（100円あたり）",
      "独自勝率 m は予想家評価のみ（現実オッズ・人気は不使用）。判定：統合EV≧購入ライン かつ 乖離率>1/R → 購入候補。")
H2 = ["馬番", "枠", "馬名", "加重スコア S", "S⁺（比例用）", "exp(S/τ)", "独自勝率 m", "独自オッズ", "独自人気",
      "現実オッズ", "現実人気", "生支持率 q_raw", "市場支持率 q", "乖離率 m/q", "統合勝率 p", "統合オッズ",
      "独自EV", "現実EV", "統合EV（w）", "統合EV（比較w）", "判定（w）", "判定（比較w）",
      "本命数", "上位評価数(T1-3)", "プラス評価数", "マイナス評価数", "否定比率（意見割れ）", "雨プラス言及", "雨マイナス言及", "雨・道悪タグ"]
head(ws2, 4, 1, H2)
s1 = Q(S1)
for h in HS:
    i = h["horse_no"]; r = 4 + i
    put(ws2, r, 1, i); put(ws2, r, 2, h["waku"]); put(ws2, r, 3, h["horse_name"])
    F = {4: (f"=SUMIFS(D_W,D_NO,A{r})", "score"), 5: (f"=MAX(D{r},0)+P_EPS", "score"), 6: (f"=EXP(D{r}/P_TAU)", "0.0000"),
         7: (f"=IF(P_MODE=1,E{r}/SUM($E$5:$E$22),F{r}/SUM($F$5:$F$22))", "prob"), 8: (f"=P_R/G{r}", "odds"),
         9: (f"=_xlfn.RANK.EQ(G{r},$G$5:$G$22,0)", "int"), 10: (f"={s1}!I{3+i}", "odds"),
         11: (f"=_xlfn.RANK.EQ(J{r},$J$5:$J$22,1)", "int"), 12: (f"=P_R/J{r}", "prob"), 13: (f"=L{r}/SUM($L$5:$L$22)", "prob"),
         14: (f"=G{r}/M{r}", "ratio"), 15: (f"=P_W*G{r}+(1-P_W)*M{r}", "prob"), 16: (f"=P_R/O{r}", "odds"),
         17: (f"=100*G{r}*J{r}", "ev"), 18: (f"=100*M{r}*J{r}", "ev"), 19: (f"=100*O{r}*J{r}", "ev"),
         20: (f"=100*(P_W2*G{r}+(1-P_W2)*M{r})*J{r}", "ev"),
         21: (f'=IF(AND(S{r}>=P_BUY,N{r}>1/P_R),"購入候補",IF(AND(S{r}>P_HOLD,N{r}>1/P_R),"原則見送り","見送り"))', None),
         22: (f'=IF(AND(T{r}>=P_BUY,N{r}>1/P_R),"購入候補",IF(AND(T{r}>P_HOLD,N{r}>1/P_R),"原則見送り","見送り"))', None),
         23: (f'=COUNTIFS(D_NO,A{r},D_TIER,"Tier1")', "int"),
         24: (f'=COUNTIFS(D_NO,A{r},D_TIER,"Tier1")+COUNTIFS(D_NO,A{r},D_TIER,"Tier2")+COUNTIFS(D_NO,A{r},D_TIER,"Tier3")', "int"),
         25: (f'=COUNTIFS(D_NO,A{r},D_BASE,">0")', "int"), 26: (f'=COUNTIFS(D_NO,A{r},D_BASE,"<0")', "int"),
         27: (f"=IF(Y{r}+Z{r}=0,0,Z{r}/(Y{r}+Z{r}))", "0.0%"),
         28: (f'=COUNTIFS(D_NO,A{r},D_RAIN,"プラス")', "int"), 29: (f'=COUNTIFS(D_NO,A{r},D_RAIN,"マイナス")', "int"),
         30: (f'=IF(AB{r}+AC{r}=0,"—",IF(AB{r}>AC{r},"道悪プラス",IF(AB{r}<AC{r},"道悪注意","賛否拮抗")))', None)}
    for c, (f, fm) in F.items(): put(ws2, r, c, f, fm)
k0 = 25; head(ws2, k0 - 1, 1, ["レース全体KPI", "", "値"], fill=F_SUB, font=Font(bold=True))
kpis = [("Σ独自勝率 m", "=SUM(G5:G22)", "0.0000%"), ("Σ市場支持率 q", "=SUM(M5:M22)", "0.0000%"),
        ("Σ統合勝率 p", "=SUM(O5:O22)", "0.0000%"), ("Σ生支持率 q_raw（95〜105%チェック）", f"={s1}!J22", "prob"),
        ("KLダイバージェンス D_KL(m‖q)", f"={Q(S3)}!H23", "dist"), ("JSダイバージェンス D_JS（0〜ln2）", f"={Q(S3)}!J23", "dist"),
        ("購入候補頭数（w）", '=COUNTIF(U5:U22,"購入候補")', "int"), ("原則見送り頭数（w）", '=COUNTIF(U5:U22,"原則見送り")', "int"),
        ("購入候補頭数（比較w）", '=COUNTIF(V5:V22,"購入候補")', "int"),
        ("変換モード", '=IF(P_MODE=1,"比例配分（モードA）","Softmax（モードB）")', None),
        ("評価レコード数 / 評価者数", f'=COUNTA(D_ID)&" 件 / {len({x["evaluator_id"] for x in recs})} 名"', None)]
for k, (lab, f, fm) in enumerate(kpis):
    r = k0 + k; ws2.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    put(ws2, r, 1, lab).fill = F_KPI; put(ws2, r, 2, None); put(ws2, r, 3, f, fm, bold=True)
for col in ("U", "V"):
    rng = f"{col}5:{col}22"
    ws2.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"購入候補"'], fill=G_FILL, font=Font(bold=True, color="006100")))
    ws2.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"原則見送り"'], fill=Y_FILL))
    ws2.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"見送り"'], font=GRAY_FONT))
ws2.conditional_formatting.add("A5:C22", FormulaRule(formula=['$U5="購入候補"'], fill=G_FILL))
ws2.conditional_formatting.add("S5:S22", CellIsRule(operator="greaterThanOrEqual", formula=["P_BUY"], fill=G_FILL))
ws2.freeze_panes = "D5"; ws2.row_dimensions[4].height = 42
widths(ws2, {CL(c): w for c, w in zip(range(1, 31), [5, 4, 16, 9, 8, 9, 9, 10, 7, 9, 7, 9, 9, 9, 9, 9, 9, 9, 10, 10,
                                                      11, 11, 7, 8, 8, 8, 9, 7, 7, 10])})
widths(ws2, {"A": 5})

# ======================= Sheet3 乖離・歪み数学分析 =======================
title(ws3, "乖離・歪みの数学分析（メソッド2〜4章準拠）",
      "L＝ln[(m/(1−m))/(q/(1−q))]、k＝m·ln(m/q)、JS寄与＝½[m·ln(m/M)+q·ln(q/M)]、Z＝(L−L̄)/σ_L、w_min＝(1/R−1)/(m/q−1)")
H3 = ["馬番", "馬名", "独自勝率 m", "市場支持率 q", "①乖離率 m/q", "②確率差 Δp", "③対数オッズ比 L", "④KL寄与 k",
      "M=(m+q)/2", "⑤JS寄与", "⑥Zスコア", "高歪みフラグ", "⑦必要信頼度 w_min", "損益分岐勝率 1/O", "EV110円必要勝率",
      "110円に必要な m（現w）", "現実オッズ"]
head(ws3, 4, 1, H3); s2 = Q(S2)
for h in HS:
    i = h["horse_no"]; r = 4 + i
    put(ws3, r, 1, i); put(ws3, r, 2, h["horse_name"])
    F = {3: (f"={s2}!G{r}", "0.00%"), 4: (f"={s2}!M{r}", "0.00%"), 5: (f"=C{r}/D{r}", "ratio"), 6: (f"=C{r}-D{r}", "0.00%"),
         7: (f"=LN((C{r}/(1-C{r}))/(D{r}/(1-D{r})))", "dist"), 8: (f"=C{r}*LN(C{r}/D{r})", "dist"), 9: (f"=(C{r}+D{r})/2", "0.00%"),
         10: (f"=0.5*(C{r}*LN(C{r}/I{r})+D{r}*LN(D{r}/I{r}))", "dist"),
         11: (f"=(G{r}-AVERAGE($G$5:$G$22))/_xlfn.STDEV.P($G$5:$G$22)", "dist"),
         12: (f'=IF(K{r}>=P_Z,"高歪み注目（割安）",IF(K{r}<=-P_Z,"負の高歪み（割高）",""))', None),
         13: (f'=IF(E{r}>1/P_R,(1/P_R-1)/(E{r}-1),"対象外")', "0.000"), 14: (f"=1/Q{r}", "0.00%"),
         15: (f"=P_BUY/100/Q{r}", "0.00%"), 16: (f'=IF(P_W=0,"—",(O{r}-(1-P_W)*D{r})/P_W)', "0.00%"), 17: (f"={s2}!J{r}", "odds")}
    for c, (f, fm) in F.items(): put(ws3, r, c, f, fm)
put(ws3, 23, 2, "合計 / 統計", bold=True)
for c, f, fm in ((3, "=SUM(C5:C22)", "0.00%"), (4, "=SUM(D5:D22)", "0.00%"), (8, "=SUM(H5:H22)", "dist"), (10, "=SUM(J5:J22)", "dist"),
                 (7, "=AVERAGE(G5:G22)", "dist"), (11, "=_xlfn.STDEV.P(G5:G22)", "dist")):
    put(ws3, 23, c, f, fm, bold=True)
ws3.cell(24, 7, "↑L̄（平均）").font = FONT_NOTE; ws3.cell(24, 8, "↑D_KL 総量").font = FONT_NOTE
ws3.cell(24, 10, "↑D_JS（0〜0.693）").font = FONT_NOTE; ws3.cell(24, 11, "↑σ_L").font = FONT_NOTE
ws3.conditional_formatting.add("K5:K22", CellIsRule(operator="greaterThanOrEqual", formula=["P_Z"], fill=G_FILL, font=Font(bold=True)))
ws3.conditional_formatting.add("K5:K22", CellIsRule(operator="lessThanOrEqual", formula=["-P_Z"], fill=PatternFill("solid", fgColor="FCE4D6")))
ws3.conditional_formatting.add("G5:G22", CellIsRule(operator="greaterThan", formula=["0"], font=Font(color="1F4E79", bold=True)))
ws3.conditional_formatting.add("G5:G22", CellIsRule(operator="lessThan", formula=["0"], font=Font(color="C55A11")))
t0 = 27; ws3.cell(t0 - 1, 1, "券種別 必要乖離率 参照表（メソッド3章・控除率は2019年時点。JRA公式で要確認）").font = Font(bold=True)
head(ws3, t0, 1, ["券種", "", "控除率", "払戻率 R", "必要 p÷q（EV100円）", "必要 p÷q（EV110円）"])
for k, (tk, tax) in enumerate([("単勝・複勝", 0.20), ("枠連・馬連・ワイド", 0.225), ("馬単・3連複", 0.25), ("3連単", 0.275), ("WIN5", 0.30)]):
    r = t0 + 1 + k; ws3.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    put(ws3, r, 1, tk); put(ws3, r, 3, tax, "0.0%", inp=True); put(ws3, r, 4, f"=1-C{r}", "0.000")
    put(ws3, r, 5, f"=1/D{r}", "ratio"); put(ws3, r, 6, f"=P_BUY/100/D{r}", "ratio")
ws3.freeze_panes = "C5"; ws3.row_dimensions[4].height = 42
widths(ws3, {CL(c): w for c, w in zip(range(1, 18), [5, 16, 10, 10, 10, 10, 11, 10, 10, 10, 10, 18, 12, 11, 12, 13, 10])})

# ======================= Sheet4 比較図 =======================
title(ws4, "比較図・ビジュアル分析（matplotlib 300dpi PNG ＋ Excelネイティブチャート）",
      "PNGは 03_generate_charts.py 実行時点の値（オッズ更新後は 02→03→04 を再実行）。右側のネイティブチャートはセル値に自動追従。")
row = 3
for fn, wpx in (("chart01_odds_scatter.png", 900), ("chart02_prob_comparison.png", 820),
                ("chart03_distortion_zscore.png", 900), ("chart04_ev_3types.png", 760)):
    img = XLImage(str(ROOT / "charts" / fn)); ratio = wpx / img.width
    img.width, img.height = int(img.width * ratio), int(img.height * ratio)
    ws4.add_image(img, f"A{row}"); row += int(img.height / 20) + 3
c1 = BarChart(); c1.type = "bar"; c1.title = "独自勝率 m vs 市場支持率 q（ネイティブ・自動追従）"; c1.height = 14; c1.width = 18
c1.add_data(Reference(ws2, min_col=7, min_row=4, max_row=22), titles_from_data=True)
c1.add_data(Reference(ws2, min_col=13, min_row=4, max_row=22), titles_from_data=True)
c1.set_categories(Reference(ws2, min_col=3, min_row=5, max_row=22)); c1.y_axis.number_format = "0%"
c1.y_axis.title = "勝率"; ws4.add_chart(c1, "P3")
c2 = BarChart(); c2.type = "bar"; c2.title = "3種期待値（独自・現実・統合）（ネイティブ・自動追従）"; c2.height = 16; c2.width = 18
for col in (17, 18, 19): c2.add_data(Reference(ws2, min_col=col, min_row=4, max_row=22), titles_from_data=True)
c2.set_categories(Reference(ws2, min_col=3, min_row=5, max_row=22)); c2.y_axis.title = "円（100円あたり）"
ws4.add_chart(c2, "P33")

# ======================= Sheet5 馬別×予想家マトリクス =======================
title(ws5, "馬別×予想家評価マトリクス（セル＝統一ランク記号＋反映点。◎10 ○6 ▲4 △2 軽−1 消−3 ・0）",
      "セルは『06_全予想家データ明細』を照合キーで参照する数式。右端の集計列もすべて数式。")
evs = []
for x in recs:
    if x["evaluator_id"] not in [e[0] for e in evs]: evs.append((x["evaluator_id"], x["channel_name"], x["evaluator_name"], x["category"]))
for j, lab in enumerate(["evaluator_id", "チャンネル", "予想家名", "属性"]):
    c = ws5.cell(3 + j, 2, lab); c.font = Font(bold=True); c.fill = F_SUB; c.border = BOX
head(ws5, 7, 1, ["馬番", "馬名"])
for k, (eid, ch, nm, cat) in enumerate(evs):
    c = 3 + k
    for j, v in enumerate((eid, ch, nm, cat)):
        cell = ws5.cell(3 + j, c, v); cell.alignment = CENTER; cell.border = BOX; cell.font = Font(size=8, bold=(j == 2))
    ws5.cell(7, c, "評価").fill = F_HEAD; ws5.cell(7, c).font = FONT_HEAD; ws5.cell(7, c).alignment = CENTER
    ws5.column_dimensions[CL(c)].width = 7.5
last = 2 + len(evs); agg = ["本命数(◎)", "上位評価数(T1-3)", "消し数", "軽視数", "加重スコア合計", "独自人気"]
head(ws5, 7, last + 1, agg)
for h in HS:
    i = h["horse_no"]; r = 7 + i
    put(ws5, r, 1, i); put(ws5, r, 2, h["horse_name"], bold=True)
    for k in range(len(evs)):
        c = 3 + k; L = CL(c); key = f'{L}$3&"|"&$A{r}'
        cell = ws5.cell(r, c, f'=IF(COUNTIFS(D_KEY,{key})=0,"",INDEX(D_SYM,MATCH({key},D_KEY,0))&TEXT(SUMIFS(D_PTS,D_KEY,{key}),"+0;-0;0"))')
        cell.alignment = Alignment(horizontal="center"); cell.border = BOX; cell.font = Font(size=9)
    put(ws5, r, last + 1, f'=COUNTIFS(D_NO,A{r},D_TIER,"Tier1")', "int")
    put(ws5, r, last + 2, f'=COUNTIFS(D_NO,A{r},D_TIER,"Tier1")+COUNTIFS(D_NO,A{r},D_TIER,"Tier2")+COUNTIFS(D_NO,A{r},D_TIER,"Tier3")', "int")
    put(ws5, r, last + 3, f'=COUNTIFS(D_NO,A{r},D_TIER,"Tier6")', "int")
    put(ws5, r, last + 4, f'=COUNTIFS(D_NO,A{r},D_TIER,"Tier5")', "int")
    put(ws5, r, last + 5, f"=SUMIFS(D_W,D_NO,A{r})", "score", bold=True)
    put(ws5, r, last + 6, f"={s2}!I{4+i}", "int")
put(ws5, 26, 2, "評価頭数", bold=True)
for k in range(len(evs)):
    L = CL(3 + k); put(ws5, 26, 3 + k, f"=COUNTIF(D_ID,{L}$3)", "int")
rng = f"C8:{CL(last)}25"
for sym, color in (("◎", "C6EFCE"), ("○", "DDEBF7"), ("▲", "FFF2CC"), ("△", "F2F2F2"), ("軽", "FCE4D6"), ("消", "F4B084")):
    ws5.conditional_formatting.add(rng, FormulaRule(formula=[f'LEFT(C8,1)="{sym}"'], fill=PatternFill("solid", fgColor=color)))
ws5.freeze_panes = "C8"; widths(ws5, {"A": 5, "B": 16}); ws5.row_dimensions[5].height = 60; ws5.row_dimensions[4].height = 48
for c in range(last + 1, last + 7): ws5.column_dimensions[CL(c)].width = 10

# ======================= Sheet7 除外・クレンジング監査ログ =======================
title(ws7, "除外・クレンジング監査ログ（data/exclusion_log.json と同一）",
      "照合列：元ファイルの該当セクションで根拠文字列を検出できたか（01_parse_and_clean.py が自動照合）")
head(ws7, 3, 1, ["No.", "元ファイル", "動画No.", "区分", "対象", "処理内容", "根拠照合"])
for k, x in enumerate(excl):
    r = 4 + k
    for j, v in enumerate([k + 1, x["source_file"], x["video_no"], x["kind"], x["target"], x["detail"], "OK" if x["evidence_found"] else "NG"]):
        put(ws7, r, 1 + j, v).alignment = Alignment(wrap_text=True, vertical="top")
r = 6 + len(excl); ws7.cell(r, 1, "集計（区分別件数）").font = Font(bold=True)
for k, kind in enumerate(sorted({x["kind"] for x in excl})):
    put(ws7, r + 1 + k, 4, kind); put(ws7, r + 1 + k, 5, f'=COUNTIF($D$4:$D${3+len(excl)},D{r+1+k})', "int")
widths(ws7, {"A": 5, "B": 16, "C": 7, "D": 18, "E": 60, "F": 50, "G": 9})

# ======================= Sheet8 買う前確認・レース後検証 =======================
title(ws8, "買う前の確認（メソッド6章）／記録と検証（7章）／最適信頼度 w（5章）",
      "黄色セルに入力。最適 w は勝ち馬の推定勝率 p の LN 平均が最大となる w（記録レースが少ないうちは参考値）。")
ws8["A3"] = "A. 買う前の確認チェックリスト"; ws8["A3"].font = Font(bold=True, size=12)
head(ws8, 4, 1, ["No.", "確認項目", "", "", "", "", "チェック（未/済）"])
chk = ["印が多いのに売れない理由を調べたか（馬体重、パドック、馬場、取消や騎手変更）",
       "逆に、有名馬や人気騎手というだけで売れている可能性はないか",
       "締切直前のオッズで期待値を計算し直したか",
       "期待値を上げるために、後から m や w を動かしていないか",
       "1レースの金額と1日の上限を、始める前に決めた範囲に収めているか"]
dvc = DataValidation(type="list", formula1='"未,済"'); ws8.add_data_validation(dvc)
for k, t in enumerate(chk):
    r = 5 + k; put(ws8, r, 1, k + 1); ws8.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6); put(ws8, r, 2, t)
    put(ws8, r, 7, "未", inp=True); dvc.add(f"G{r}")
put(ws8, 10, 2, "確認完了数", bold=True); put(ws8, 10, 7, '=COUNTIF(G5:G9,"済")&" / 5"', bold=True)
put(ws8, 11, 2, "購入可否（全項目済 かつ 購入候補あり）", bold=True)
put(ws8, 11, 7, f'=IF(AND(COUNTIF(G5:G9,"済")=5,{s2}!C31>0),"購入可","確認未了 or 候補なし")', bold=True)

b0 = 14; ws8.cell(b0 - 1, 1, "B. 記録と検証ログ（このレース・見送り馬も含めて全頭記録）").font = Font(bold=True, size=12)
H8 = ["馬番", "馬名", "計算時オッズ", "確定オッズ", "q", "m", "w", "p", "統合EV", "判定", "購入額（円）", "着順", "払戻額（円）"]
head(ws8, b0, 1, H8)
for h in HS:
    i = h["horse_no"]; r = b0 + i; r2 = 4 + i
    put(ws8, r, 1, i); put(ws8, r, 2, h["horse_name"])
    put(ws8, r, 3, f"={s2}!J{r2}", "odds"); put(ws8, r, 4, None, "odds", inp=True)
    put(ws8, r, 5, f"={s2}!M{r2}", "prob"); put(ws8, r, 6, f"={s2}!G{r2}", "prob"); put(ws8, r, 7, "=P_W", "0.00")
    put(ws8, r, 8, f"={s2}!O{r2}", "prob"); put(ws8, r, 9, f"={s2}!S{r2}", "ev"); put(ws8, r, 10, f"={s2}!U{r2}")
    put(ws8, r, 11, None, "#,##0", inp=True); put(ws8, r, 12, None, "0", inp=True)
    put(ws8, r, 13, f'=IF(AND(L{r}=1,N(K{r})>0,N(D{r})>0),K{r}*D{r},0)', "#,##0")
rt = b0 + 19
put(ws8, rt, 2, "合計 / 回収率", bold=True); put(ws8, rt, 11, f"=SUM(K{b0+1}:K{b0+18})", "#,##0", bold=True)
put(ws8, rt, 13, f"=SUM(M{b0+1}:M{b0+18})", "#,##0", bold=True)
put(ws8, rt + 1, 11, "回収率", bold=True); put(ws8, rt + 1, 13, f'=IF(K{rt}=0,"—",M{rt}/K{rt})', "0.0%", bold=True)
put(ws8, rt + 2, 2, "見る数字① 推定勝率平均（p）", bold=True); put(ws8, rt + 2, 8, f"=AVERAGE(H{b0+1}:H{b0+18})", "0.00%")
put(ws8, rt + 3, 2, "見る数字② 計算上の平均期待値（購入馬）", bold=True)
put(ws8, rt + 3, 9, f'=IFERROR(SUMPRODUCT((K{b0+1}:K{b0+18}>0)*I{b0+1}:I{b0+18})/COUNTIF(K{b0+1}:K{b0+18},">0"),"—")', "ev")

c0 = rt + 6; ws8.cell(c0 - 1, 1, "C. 最適信頼度 w の決定（勝ち馬の LN(p) 平均を最大化・0.1刻み）").font = Font(bold=True, size=12)
WS = [round(0.1 * k, 1) for k in range(11)]
head(ws8, c0, 1, ["No.", "日付", "レース名", "勝ち馬 m", "勝ち馬 q"] + [f"w={w:.1f}" for w in WS])
NR = 10
for k in range(NR):
    r = c0 + 1 + k; put(ws8, r, 1, k + 1)
    if k == 0:
        put(ws8, r, 2, "2026/12/20"); put(ws8, r, 3, "朝日杯FS（本レース・着順1を自動取得）")
        put(ws8, r, 4, f'=IFERROR(INDEX(F{b0+1}:F{b0+18},MATCH(1,L{b0+1}:L{b0+18},0)),"")', "0.00%")
        put(ws8, r, 5, f'=IFERROR(INDEX(E{b0+1}:E{b0+18},MATCH(1,L{b0+1}:L{b0+18},0)),"")', "0.00%")
    else:
        for c in (2, 3): put(ws8, r, c, None, inp=True)
        put(ws8, r, 4, None, "0.00%", inp=True); put(ws8, r, 5, None, "0.00%", inp=True)
    for j, w in enumerate(WS):
        put(ws8, r, 6 + j, f'=IF(OR(N(D{r})<=0,N(E{r})<=0),"",LN({w}*D{r}+(1-{w})*E{r}))', "0.0000")
ra = c0 + NR + 1
put(ws8, ra, 3, "LN(p) 平均", bold=True)
for j in range(len(WS)):
    L = CL(6 + j); put(ws8, ra, 6 + j, f'=IFERROR(AVERAGE({L}{c0+1}:{L}{c0+NR}),"")', "0.0000", bold=True)
put(ws8, ra + 1, 3, "最適 w（LN平均最大）", bold=True)
put(ws8, ra + 1, 6, f'=IFERROR(INDEX($F${c0}:$P${c0},MATCH(MAX(F{ra}:P{ra}),F{ra}:P{ra},0)),"記録待ち")', bold=True)
put(ws8, ra + 2, 3, "記録レース数", bold=True); put(ws8, ra + 2, 6, f"=COUNT(D{c0+1}:D{c0+NR})", "int")
ws8.cell(ra + 3, 3, "※最適wが0に近ければ、印にはオッズに上乗せできる情報がほとんどない（メソッド5章）。十分な記録がないうちは記録のみを継続。").font = FONT_NOTE
widths(ws8, {"A": 6, "B": 16, "C": 34, "D": 11, "E": 10, "F": 10, "G": 12, "H": 9, "I": 9, "J": 11, "K": 11, "L": 8, "M": 11,
             "N": 9, "O": 9, "P": 9})

for ws in wb.worksheets: ws.sheet_view.zoomScale = 90
out = ROOT / XLSX; wb.save(out)
import json as _j
prog_p = ROOT / "data/progress.json"; prog = _j.load(open(prog_p)); prog["phase_3"] = "completed"; _j.dump(prog, open(prog_p, "w"), indent=1)
print(f"saved: {out.relative_to(ROOT)}  sheets={len(wb.sheetnames)}  明細行={len(recs)}  評価者列={len(evs)}")
print("phase_3: completed")
