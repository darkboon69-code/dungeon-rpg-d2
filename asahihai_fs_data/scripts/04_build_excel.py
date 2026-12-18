import sys, os, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
P='data/processed/'; rd=lambda n:pd.read_csv(P+n+'.csv',dtype=str,keep_default_na=False)
summ,res,laps,prev,ped,wx,ent=[rd(n) for n in ['races_summary','race_results_all','race_laps','prev_races','pedigrees','weather_track','entries_2026']]
prev26,ped26=rd('prev_races_2026'),rd('pedigrees_2026')
OUT='output/朝日杯FS_過去5年阪神開催_分析データ.xlsx'
MAIN='全頭結果_前走血統統合'; S1='簡易集計(自動計算)'
HF=PatternFill('solid',fgColor='1F4E78'); HFont=Font(bold=True,color='FFFFFF')
def tonum(v):
    try:
        f=float(v); return int(f) if f==int(f) and '.' not in v else f
    except: return v
def write(ws,df,pct=()):
    ws.append(list(df.columns))
    for r in df.itertuples(index=False): ws.append([tonum(x) if x!='' else '' for x in r])
    style(ws,pct)
def style(ws,pct=()):
    for c in ws[1]: c.fill=HF; c.font=HFont; c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
    ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
    for i,col in enumerate(ws.columns,1):
        w=max((sum(2 if ord(ch)>255 else 1 for ch in str(c.value)) for c in col if c.value is not None and not str(c.value).startswith('=')),default=8)
        ws.column_dimensions[L(i)].width=min(max(w+2,8),45)
    for i,c in enumerate(ws[1],1):
        if c.value in pct:
            for cell in ws.iter_cols(min_col=i,max_col=i,min_row=2):
                for x in cell: x.number_format='0.0%'
# ---- 統合マスター ----
m=res.merge(prev.drop(columns=['馬名','ソースURL','欠損理由']),on=['開催年','馬ID'],how='left').merge(ped.drop(columns=['馬名','ソースURL','欠損理由']),on='馬ID',how='left')
m=m.drop(columns=['馬ID','馬URL']).fillna('不明')
cols=list(m.columns); ci={c:L(i+1) for i,c in enumerate(cols)}
# 人気帯・脚質帯は数式列として末尾に追加
extra=['人気帯','4角位置帯']; N=len(m)+1
wb=Workbook(); ws1=wb.active; ws1.title=S1
ws2=wb.create_sheet('レース概要まとめ'); wm=wb.create_sheet(MAIN); ws4=wb.create_sheet('ラップ分析'); ws5=wb.create_sheet('外部環境_馬場気象'); ws6=wb.create_sheet('2026年出走馬照合'); ws7=wb.create_sheet('データ確認チェックリスト')
write(wm,m)
pc,kc=L(len(cols)+1),L(len(cols)+2)
wm.cell(1,len(cols)+1,extra[0]); wm.cell(1,len(cols)+2,extra[1])
for r in range(2,N+1):
    p=f'{ci["単勝人気"]}{r}'; k=f'{ci["四角順位"]}{r}'
    wm[f'{pc}{r}']=f'=IF(NOT(ISNUMBER({p})),"不明",IF({p}=1,"1人気",IF({p}<=4,"2〜4人気",IF({p}<=8,"5〜8人気","9人気以下"))))'
    wm[f'{kc}{r}']=f'=IF(NOT(ISNUMBER({k})),"不明",IF({k}<=3,"4角1〜3番手",IF({k}<=7,"4角4〜7番手","4角8番手以降")))'
style(wm); R=lambda c:f"'{MAIN}'!${c}$2:${c}$500"
# ---- 簡易集計 ----
hdr=['区分','項目','出走数','1着','2着','3着','勝率','連対率','複勝率','キー']
ws1.append(hdr); row=2; sections=[]
def addsec(name,colletter,items,wild=False):
    global row
    for it in items:
        crit=f'$B{row}'
        ws1.append([name,it,f'=COUNTIFS({R(colletter)},{crit})',*[f'=COUNTIFS({R(colletter)},{crit},{R(ci["着順"])},{n})' for n in (1,2,3)],
          f'=IFERROR(D{row}/C{row},0)',f'=IFERROR((D{row}+E{row})/C{row},0)',f'=IFERROR((D{row}+E{row}+F{row})/C{row},0)',f'=A{row}&"|"&B{row}']); row+=1
ws1.append(['全体','全体',f'=COUNTA({R(ci["馬名"])})',*[f'=COUNTIF({R(ci["着順"])},{n})' for n in (1,2,3)],'=IFERROR(D2/C2,0)','=IFERROR((D2+E2)/C2,0)','=IFERROR((D2+E2+F2)/C2,0)','=A2&"|"&B2']); row=3
addsec('枠番別',ci['枠番'],list(range(1,9)))
addsec('人気帯別',pc,['1人気','2〜4人気','5〜8人気','9人気以下'])
addsec('4角位置別',kc,['4角1〜3番手','4角4〜7番手','4角8番手以降'])
addsec('距離変更別',ci['距離増減'],['短縮','同距離','延長','不明'])
addsec('前走格別',ci['前走格'],['GⅠ','GⅡ','GⅢ','OP・L','2勝','1勝','新馬・未勝利','不明'])
fam=m['父系統'].value_counts().index.tolist()
addsec('父系統別',ci['父系統'],fam)
for r in ws1.iter_rows(min_row=2,min_col=7,max_col=9):
    for c in r: c.number_format='0.0%'
style(ws1,('勝率','連対率','複勝率'))
for r in ws1.iter_rows(min_row=2,min_col=7,max_col=9):
    for c in r: c.number_format='0.0%'
ws1.cell(row+1,1,'※ 数式は全頭結果シート(500行まで)を参照。サンプルは5年・約80頭で小さい点に注意。')
# ---- 概要 ----
ov=summ.merge(wx.drop(columns=['開催日','ソースURL','備考']),on='開催年',how='left').fillna('不明'); write(ws2,ov)
# ---- ラップ ----
lp=laps.copy(); gi=[c for c in lp.columns if c.endswith('m') and c[:-1].isdigit()]
lp['最大加速区間']=[ '不明' if True else '' for _ in range(len(lp))]; lp['最大減速区間']='不明'
for i,r in lp.iterrows():
    v=[float(r[c]) for c in gi]; d=[v[j+1]-v[j] for j in range(len(v)-1)]
    lp.loc[i,'最大加速区間']=f'{gi[d.index(min(d))]}→{gi[d.index(min(d))+1]}'; lp.loc[i,'最大減速区間']=f'{gi[d.index(max(d))]}→{gi[d.index(max(d))+1]}'
write(ws4,lp)
write(ws5,wx)
# ---- 2026 ----
e=ent.merge(prev26.drop(columns=['馬名','馬ID','開催年','ソースURL','欠損理由']) if False else prev26.drop(columns=['馬名','開催年','ソースURL','欠損理由']),on='馬ID',how='left').merge(ped26.drop(columns=['馬名','ソースURL','欠損理由']),on='馬ID',how='left').drop(columns=['馬ID','ソースURL_x','ソースURL_y'],errors='ignore').fillna('不明')
write(ws6,e); ec={c:L(i+1) for i,c in enumerate(e.columns)}
n0=len(e.columns)+1
for j,h in enumerate(['枠番条件','前走格条件','距離増減条件','父系統条件','好走条件マッチ数']): ws6.cell(1,n0+j,h)
K=f"'{S1}'!$J:$J"; Pn=f"'{S1}'!$I:$I"; base=f"'{S1}'!$I$2"
def cond(sec,v): return f'=IFERROR(IF(INDEX({Pn},MATCH("{sec}|"&{v},{K},0))>={base},1,0),0)'
for r in range(2,len(e)+2):
    ws6[f'{L(n0)}{r}']=cond('枠番別',f'{ec["枠番"]}{r}')
    ws6[f'{L(n0+1)}{r}']=cond('前走格別',f'{ec["前走格"]}{r}')
    ws6[f'{L(n0+2)}{r}']=cond('距離変更別',f'{ec["距離増減"]}{r}')
    ws6[f'{L(n0+3)}{r}']=cond('父系統別',f'{ec["父系統"]}{r}')
    ws6[f'{L(n0+4)}{r}']=f'=SUM({L(n0)}{r}:{L(n0+3)}{r})'
style(ws6)
ws6.cell(len(e)+3,1,'※ マッチ条件＝その区分の過去5年複勝率が全体複勝率以上なら1。出走数が少ない区分は参考程度。母数0・未収録区分は0。')
# ---- チェックリスト ----
rows=[]
def audit(name,df,url_col=None,reason=None):
    for c in df.columns:
        n=int((df[c]=='不明').sum())
        if n or c in('単勝オッズ','クッション値'):
            url=df[url_col].iloc[0].split(' ; ')[0] if url_col and url_col in df and len(df) else ''
            rows.append([name,'全行' if len(df) else '-',c,'不明あり' if n else '取得済',n,len(df),url,reason or ''])
audit('全頭結果',res,None,'netkeiba/JRAから取得。')
audit('前走',prev,'ソースURL','前走なし(初出走)等の場合は不明'); audit('血統',ped,'ソースURL','netkeiba血統表に未掲載/生産者欄なし等')
audit('気象・馬場',wx,'ソースURL','JRA馬場PDF解析不可の年は不明'); audit('2026出走馬',ent,'ソースURL','調教後馬体重は当日発表前のため未取得(推測しない)'); audit('2026前走',prev26,'ソースURL',''); audit('2026血統',ped26,'ソースURL','')
for a,b in [('(参考)父系統','netkeiba血統表の父セル表記(例:Mr. Prospector系)を使用。取得できない場合は不明'),('(参考)母父系統','母父の父名を記録(系統名ではない)。系統名は推測せず'),('(参考)ペース分類','前半3F−後半3F ≧+1.0:スロー/≦−1.0:ハイ/他:ミドル(本ブック定義)'),('(参考)PCI','前5F平均ラップ÷後3F平均ラップ×50(本ブック独自定義)'),('(参考)ラップ','JRA公式ハロンタイム'),('(参考)JBIS','環境のネットワーク制限により未接続。血統はnetkeibaで取得'),('(参考)無料範囲外','タイム指数・調教詳細・厩舎コメント・馬場指数は対象外(取得せず)')]:
    rows.append([a,'-','-','注記',0,0,'',b])
write(ws7,pd.DataFrame(rows,columns=['データ種別','対象','項目名','ステータス','不明件数','総件数','取得元URL','備考/欠損理由']))
wb.save(OUT)
pg=json.load(open('state/progress.json')); pg['phase4']='built'; json.dump(pg,open('state/progress.json','w'),ensure_ascii=False,indent=1)
print('saved',OUT,'main rows',len(m),'cols',len(cols)+2,'entries',len(e))
