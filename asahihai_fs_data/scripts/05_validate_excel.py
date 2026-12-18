import os, re, subprocess, tempfile, shutil, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from openpyxl import load_workbook
F='output/朝日杯FS_過去5年阪神開催_分析データ.xlsx'
wb=load_workbook(F); out=[]
out.append('sheets(%d): %s'%(len(wb.sheetnames),','.join(wb.sheetnames)))
for ws in wb:
    unk=sum(1 for r in ws.iter_rows(values_only=True) for v in r if v=='不明')
    out.append(f'{ws.title}: {ws.max_row}行x{ws.max_column}列 不明={unk}')
m=wb['全頭結果_前走血統統合']; h=[c.value for c in m[1]]
yrs=sorted({r[0] for r in m.iter_rows(min_row=2,values_only=True) if r[0]})
out.append(f'年={yrs} 2024混入={"有" if 2024 in yrs else "無"} 5年揃い={yrs==[2020,2021,2022,2023,2025]}')
ov=wb['レース概要まとめ']; oh=[c.value for c in ov[1]]; pl=[r[oh.index('競馬場')] for r in ov.iter_rows(min_row=2,values_only=True)]
out.append(f'競馬場={set(pl)} 京都混入={"有" if "京都" in pl else "無"}')
bad=0;nf=0
for ws in wb:
    for r in ws.iter_rows():
        for c in r:
            v=c.value
            if isinstance(v,str) and v.startswith('='):
                nf+=1
                if v.count('(')!=v.count(')') or v.count('"')%2 or '#REF' in v: bad+=1
out.append(f'数式{nf}個 構文疑い={bad}')
t=tempfile.mkdtemp(); 
try:
    subprocess.run(['soffice','--headless','--convert-to','xlsx','--outdir',t,F],capture_output=True,timeout=120)
    w2=load_workbook(os.path.join(t,os.path.basename(F)),data_only=True); err=0
    for ws in w2:
        for r in ws.iter_rows(values_only=True):
            err+=sum(1 for v in r if isinstance(v,str) and v.startswith('#'))
    s=w2['簡易集計(自動計算)']; rows=list(s.iter_rows(min_row=2,max_col=9,values_only=True))
    out.append(f'再計算エラー値={err} 全体={rows[0][2:6]} 勝率{rows[0][6]:.3f}')
    w=[r for r in rows if r[0]=='枠番別']; out.append('枠別出走合計=%s'%sum(r[2] for r in w))
    e=w2['2026年出走馬照合']; eh=[c.value for c in e[1]]; mi=eh.index('好走条件マッチ数')
    out.append('2026マッチ数='+','.join(str(r[mi]) for r in e.iter_rows(min_row=2,max_row=19,values_only=True)))
except Exception as ex: out.append('再計算スキップ:%s'%ex)
shutil.rmtree(t,ignore_errors=True)
open('logs/05.log','w').write('\n'.join(out)); print('\n'.join(out[:20]))
pg=json.load(open('state/progress.json')); pg['phase4']='done'; json.dump(pg,open('state/progress.json','w'),ensure_ascii=False,indent=1)
