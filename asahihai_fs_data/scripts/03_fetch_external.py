import sys, os, re, json, datetime as dt, logging, requests, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); sys.path.insert(0,'scripts')
import pandas as pd
from bs4 import BeautifulSoup
from common import get, UA
logging.basicConfig(filename='logs/03.log',level=logging.INFO,filemode='w')
sm=pd.read_csv('data/processed/races_summary.csv',dtype=str)
API='https://archive-api.open-meteo.com/v1/archive'
def wx(d):
    prev=(dt.date.fromisoformat(d)-dt.timedelta(1)).isoformat()
    q=dict(latitude=34.777,longitude=135.362,start_date=prev,end_date=d,hourly='precipitation,temperature_2m,wind_speed_10m,wind_direction_10m',timezone='Asia/Tokyo',wind_speed_unit='ms')
    f=f'data/raw/om_{d}.json'
    if os.path.exists(f): return json.load(open(f))
    for i in range(3):
        try:
            time.sleep(2.5); r=requests.get(API,params=q,headers=UA,timeout=30)
            if r.status_code==200: json.dump(r.json(),open(f,'w')); return r.json()
            time.sleep(5*2**i)
        except requests.RequestException: time.sleep(5*2**i)
rows=[]
for _,r in sm.iterrows():
    d=r.開催日; prev=(dt.date.fromisoformat(d)-dt.timedelta(1)).isoformat()
    row=dict(開催年=r.開催年,開催日=d,前日降水量mm='不明',当日降水量mm='不明',発走時気温C='不明',風速ms='不明',風向deg='不明',クッション値='不明',含水率ゴール前='不明',含水率4角='不明',ソースURL=API+'?lat=34.777&lon=135.362',備考='')
    j=wx(d)
    if j:
        h=j['hourly']; t=h['time']
        pr=lambda day:round(sum(v for tt,v in zip(t,h['precipitation']) if tt.startswith(day) and v is not None),1)
        row['前日降水量mm']=pr(prev); row['当日降水量mm']=pr(d)
        i=t.index(d+'T15:00'); row.update(発走時気温C=h['temperature_2m'][i],風速ms=h['wind_speed_10m'][i],風向deg=h['wind_direction_10m'][i])
    else: row['備考']='Open-Meteo取得失敗'
    rows.append(row)
import subprocess, shutil
def pdfrow(y,d):
    for k in (5,6):
        r,u=pdfrow1(y,d,k)
        if r: return r,u
    return None,u
def pdfrow1(y,d,k):
    f=f'data/raw/pdf/h{k}_{y}.pdf'; url=f'https://www.jra.go.jp/keiba/baba/archive/{y}pdf/hanshin0{k}.pdf'
    if not os.path.exists(f):
        time.sleep(2.5); r=requests.get(url,headers=UA,timeout=30)
        if r.status_code!=200 or not r.content.startswith(b'%PDF'): return None,url
        open(f,'wb').write(r.content)
    t=subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True).stdout
    dd=dt.date.fromisoformat(d)
    m=re.search(rf'{dd.month}月\s*{dd.day}日\s+\S+\s+([AB])\s+(\d\d:\d\d)\s+([\d.]+)\s+\d\d:\d\d\s+([\d.]+)\s+([\d.]+)',t)
    if m: return (m[3],m[4],m[5],m[1]),url
    L=[x for x in t.splitlines() if x.strip()]; num=lambda x:re.findall(r'\d+\.\d',x)
    for i,x in enumerate(L):
        h=re.search(rf'{dd.year}年{dd.month}月\d+日[～~](?:{dd.month}月)?{dd.day}日',x)
        if h:
            cu=gl=c4=None
            for z in L[i+1:i+14]:
                if z.startswith('第'): break
                if 'クッション' in z and len(num(z))>=3: cu=num(z)[2]
                if '芝コース含水率' in z and 'ゴール前' in z and len(num(z))>=3: gl=num(z)[2]
                if gl and not c4 and '４コーナー' in z and len(num(z))>=3: c4=num(z)[2]
            if cu and gl and c4: return (cu,gl,c4,'不明'),url
    return None,url
for row in rows:
    try:
        m,url=pdfrow(row['開催年'],row['開催日'])
        if m: row.update(クッション値=m[0],含水率ゴール前=m[1],含水率4角=m[2],使用コース=m[3]); row['ソースURL']+=' ; '+url
        else: row['備考']+=' JRA馬場PDF解析不可'
    except Exception as e: row['備考']+=' 馬場取得失敗'; logging.error(e)
pd.DataFrame(rows).to_csv('data/processed/weather_track.csv',index=False,encoding='utf-8-sig')
w=pd.DataFrame(rows); print(w.iloc[:,[0,2,3,7,8,9]].to_string(index=False)); print('weather不明',int((w.当日降水量mm=='不明').sum()))

# ---- 2026年出走馬 ----
SURL='https://race.netkeiba.com/race/shutuba.html?race_id=202609050611'
h=get(SURL,enc='utf-8'); ent=[]
rat={}
rh=get('https://www.jra.go.jp/datafile/ranking/g1/2026/afs.html')
if rh:
    for tr in BeautifulSoup(rh,'lxml').find_all('tr')[1:]:
        c=[x.get_text(strip=True) for x in tr.find_all(['td','th'])]
        if len(c)>=6: rat[c[0]]=(c[4],c[5])
if h:
    t=BeautifulSoup(h,'lxml').find('table',class_=re.compile('Shutuba'))
    for tr in t.find_all('tr'):
        c=[x.get_text(strip=True) for x in tr.find_all('td')]; a=tr.find('a',href=re.compile('/horse/\\d+'))
        if len(c)<9 or not a or not c[1].isdigit(): continue
        nm=c[3]; r=rat.get(nm)
        ent.append(dict(枠番=c[0],馬番=c[1],馬名=nm,馬ID=re.search(r'/horse/(\d+)',a['href'])[1],性齢=c[4],斤量=c[5],騎手=c[6],調教師=c[7],
          調教後馬体重=c[8] if c[8] and c[8]!='' else '不明',プレレーティング=r[0] if r else '不明',プレレーティング該当レース=r[1] if r else '不明',ソースURL=SURL))
e=pd.DataFrame(ent); e.to_csv('data/processed/entries_2026.csv',index=False,encoding='utf-8-sig')
print('entries2026',len(e),'rating不明',int((e.プレレーティング=='不明').sum()) if len(e) else '-')
print(e.iloc[:2,:9].to_string(index=False) if len(e) else '')
if len(sys.argv)==1:
    pg=json.load(open('state/progress.json')); pg['phase3']='entries+weather done; entries prev/ped pending'; json.dump(pg,open('state/progress.json','w'),ensure_ascii=False,indent=1)
