import sys, os, re, json, logging, datetime as dt
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); sys.path.insert(0,'scripts')
import pandas as pd
from bs4 import BeautifulSoup
from common import get
logging.basicConfig(filename='logs/02.log',level=logging.INFO,filemode='w')
res=pd.read_csv('data/processed/race_results_all.csv',dtype=str); sm=pd.read_csv('data/processed/races_summary.csv',dtype=str)
rdate=dict(zip(sm.開催年,sm.開催日))
ENT=len(sys.argv)>1 and sys.argv[1]=='entries'
if ENT:
    res=pd.read_csv('data/processed/entries_2026.csv',dtype=str); res['開催年']='2026'; rdate['2026']='2026-12-20'
SUF='_2026' if ENT else ''
def grade(n):
    m=re.search(r'\((G[123]|GI+|L|OP)\)',n.replace('Ｇ','G'))
    if m:
        g=m[1]; return {'G1':'GⅠ','GI':'GⅠ','G2':'GⅡ','GII':'GⅡ','G3':'GⅢ','GIII':'GⅢ','L':'OP・L','OP':'OP・L'}.get(g,g)
    if '新馬' in n or '未勝利' in n: return '新馬・未勝利'
    if re.search(r'1勝|１勝|500万',n): return '1勝'
    if re.search(r'2勝|２勝|1000万',n): return '2勝'
    return '不明'
def sinfo(url):
    h=get(url); return BeautifulSoup(h,'lxml') if h else None
prev,ped=[],[]; ok=0
for _,r in res.iterrows():
    hid=r.馬ID; y=r.開催年; d0=rdate[y]
    if hid=='不明': continue
    ru=f'https://db.netkeiba.com/horse/result/{hid}/'; pu=f'https://db.netkeiba.com/horse/ped/{hid}/'; hu=f'https://db.netkeiba.com/horse/{hid}/'
    s=sinfo(ru); row=dict(開催年=y,馬名=r.馬名,馬ID=hid)
    pr={k:'不明' for k in ['前走日','前走レース名','前走格','前走競馬場','前走距離','距離増減','前走着順','前走着差','前走通過順','前走上がり3F','中週数']}
    reason='取得失敗'
    if s and s.find('table',class_='db_h_race_results'):
        t=s.find('table',class_='db_h_race_results'); hd=[th.get_text(strip=True) for th in t.find_all('tr')[0].find_all('th')]
        reason='前走なし(初出走)'
        for tr in t.find_all('tr')[1:]:
            c=[x.get_text(strip=True) for x in tr.find_all('td')]; d=c[0].replace('/','-')
            if d<d0:
                g=lambda k:c[hd.index(k)] if k in hd else ''
                dist=re.search(r'\d+',g('距離')); dist=int(dist[0]) if dist else None
                pr.update(前走日=d,前走レース名=g('レース名'),前走格=grade(g('レース名')),前走競馬場=re.sub(r'\d','',g('開催')),前走距離=g('距離'),
                  距離増減=('不明' if dist is None else '短縮' if dist>1600 else '延長' if dist<1600 else '同距離'),前走着順=g('着順'),前走着差=g('着差') or '不明',
                  前走通過順=g('通過') or '不明',前走上がり3F=g('上り') or '不明',
                  中週数=(dt.date.fromisoformat(d0)-dt.date.fromisoformat(d)).days//7-1); reason=''; break
    row.update(pr); row['ソースURL']=ru; row['欠損理由']=reason; prev.append(row)
    p=sinfo(pu); q=dict(馬名=r.馬名,馬ID=hid,父='不明',父系統='不明',母父='不明',母父系統='不明',母='不明',FNo='不明',生産者='不明',ソースURL=pu,欠損理由='')
    t=p.find('table',class_='blood_table') if p else None
    if t:
        tds=t.find_all('td'); nm=lambda td:re.split(r'\s+(?:\d{4}|\[)',td.get_text(' ',strip=True).replace('\xa0',' '))[0].strip()
        big=[td for td in tds if td.get('rowspan')=='16']
        if len(big)==2:
            q['父']=nm(big[0]); q['母']=nm(big[1])
            m=re.search(r'(\S+系)',big[0].get_text(' ',strip=True)); q['父系統']=m[1] if m else '不明'
            m=re.search(r'\]\s*(\d+(?:-[a-z])?)\s*$',big[1].get_text(' ',strip=True)); q['FNo']=m[1] if m else '不明'
            i=tds.index(big[1]); sub=tds[i+1:]; ds=[td for td in sub if td.get('rowspan')=='8']
            if ds: q['母父']=nm(ds[0])
            j=tds.index(ds[0]) if ds else None
            if j is not None:
                f=[td for td in tds[j+1:] if td.get('rowspan')=='4']
                if f: q['母父系統']=nm(f[0])+'(母父の父)'
    else: q['欠損理由']='血統表取得失敗'
    hs=sinfo(hu)
    if hs and hs.find('table',class_='db_prof_table'):
        for tr in hs.find('table',class_='db_prof_table').find_all('tr'):
            if tr.th and '生産者' in tr.th.get_text(): q['生産者']=tr.td.get_text(strip=True)
    if q['生産者']=='不明': q['欠損理由']+=' 生産者取得不可'
    ped.append(q); ok+=1
    json.dump({'phase2_done_ids':ok,'entries':ENT},open('state/p2'+SUF+'.json','w'))
pd.DataFrame(prev).to_csv(f'data/processed/prev_races{SUF}.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(ped).to_csv(f'data/processed/pedigrees{SUF}.csv',index=False,encoding='utf-8-sig')
a,b=pd.DataFrame(prev),pd.DataFrame(ped)
print('horses',ok,'/',len(res)); print('prev不明',int((a=='不明').sum().sum()),'前走なし',int((a.欠損理由!='').sum()),'ped不明',b[['父','父系統','母父','母父系統','母','FNo','生産者']].eq('不明').sum().to_dict())
print(b.iloc[:2,[0,2,3,4,5,6,7,8]].to_string(index=False))
