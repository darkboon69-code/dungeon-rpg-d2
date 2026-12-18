import sys, os, re, json, logging
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); sys.path.insert(0,'scripts')
import pandas as pd
from bs4 import BeautifulSoup
from common import get
YEARS=[2025,2023,2022,2021,2020]   # 2024(京都)は除外
KAI={2025:77,2023:75,2022:74,2021:73,2020:72}
logging.basicConfig(filename='logs/01.log',level=logging.INFO,filemode='w')
if len(sys.argv)>1 and sys.argv[1]=='test': YEARS=[2025]
def num(s):
    try: return float(s)
    except: return None
summ,res,laps=[],[],[]
for y in YEARS:
    url=f'https://www.jra.go.jp/datafile/seiseki/g1/afs/result/afs{y}.html'
    h=get(url)
    if not h: logging.error('fail %s',url); continue
    s=BeautifulSoup(h,'lxml'); txt=s.get_text('|',strip=True)
    m=re.search(r'(\d{4})年(\d+)月(\d+)日.{0,6}\s*(\d+)回(阪神|京都|中山|東京)(\d+)日',txt)
    date=f'{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}'; kai,place,day=int(m[4]),m[5],int(m[6])
    assert place=='阪神', (y,place)   # 京都混入防止
    wx=re.search(r'天候\|(\S+?)\|芝\|(\S+?)\|',txt); weather,going=wx[1],wx[2]
    tb=s.find_all('table')[0]; rows=tb.find_all('tr')[1:]
    nk_id=f'{y}09{kai:02d}{day:02d}11'; nurl=f'https://db.netkeiba.com/race/{nk_id}/'
    nh=get(nurl); nk={}
    if nh:
        nt=BeautifulSoup(nh,'lxml').find('table',class_='race_table_01')
        if nt:
            hd=[th.get_text(strip=True) for th in nt.find_all('tr')[0].find_all('th')]
            for r in nt.find_all('tr')[1:]:
                c=r.find_all('td'); a=r.find('a',href=re.compile('/horse/\\d+'))
                nk[c[hd.index('馬番')].get_text(strip=True)]={'id':re.search(r'/horse/(\d+)',a['href'])[1] if a else None,'odds':c[hd.index('単勝')].get_text(strip=True),'pop':c[hd.index('人気')].get_text(strip=True)}
    ftimes=[num(r.find('td',class_='f_time').get_text(strip=True)) for r in rows]
    ranks=sorted(x for x in ftimes if x is not None)
    for r,ft in zip(rows,ftimes):
        g=lambda k:(r.find('td',class_=k).get_text(' ',strip=True) if r.find('td',class_=k) else '')
        img=r.find('td',class_='waku').find('img'); waku=re.search(r'枠(\d)',img['alt'])[1] if img else '不明'
        lis=[li.get_text(strip=True) for li in r.select('.corner_list li')]
        hw=r.find('td',class_='h_weight'); sp=hw.find('span').get_text(strip=True) if hw.find('span') else ''
        bw=re.sub(r'\(.*','',hw.get_text(strip=True)); bw=bw.replace(sp,'')
        n=nk.get(g('num'),{})
        res.append(dict(開催年=y,着順=g('place'),枠番=waku,馬番=g('num'),馬名=g('horse'),馬ID=n.get('id') or '不明',
          馬URL=f"https://db.netkeiba.com/horse/{n['id']}/" if n.get('id') else '不明',性齢=g('age'),斤量=g('weight'),騎手名=g('jockey'),調教師=g('trainer'),
          タイム=g('time'),着差=g('margin'),通過順='-'.join(lis) if lis else '不明',四角順位=lis[-1] if lis else '不明',上がり3F=ft if ft is not None else '不明',
          上がり順位=(ranks.index(ft)+1) if ft is not None else '不明',馬体重=bw or '不明',増減=sp.strip('()') or '不明',
          単勝オッズ=n.get('odds') or '不明',単勝人気=g('pop')))
    lp=[float(x) for x in re.search(r'ハロンタイム\|([\d\. -]+)\|',txt)[1].split(' - ')]
    f3,l3=sum(lp[:3]),sum(lp[-3:]); mid=sum(lp[3:6]) if len(lp)>=6 else None
    diff=round(f3-l3,1); pace='スロー' if diff>=1.0 else ('ハイ' if diff<=-1.0 else 'ミドル')
    pci=round(sum(lp[:5])/5/(l3/3)*50,1)   # 独自定義: 前5F平均ラップ/後3F平均ラップ×50
    laps.append(dict(开催年=y) if False else dict(開催年=y,馬場状態=going,**{f'{(i+1)*200}m':v for i,v in enumerate(lp)},前半3F=round(f3,1),中盤2F=round(sum(lp[3:5]),1),後半3F=round(l3,1),ラスト4F=round(sum(lp[-4:]),1),PCI=pci))
    def pay(k,pat):
        mm=re.search(k+r'\|('+pat+r')\|([\d,]+)\|円',txt); return mm[2].replace(',','') if mm else '不明'
    top=[r for r in res if r['開催年']==y and r['着順'] in('1','2','3')]
    tm=re.search(r'\|(\d:\d\d\.\d)\|',txt)
    summ.append(dict(開催年=y,開催日=date,回次=f'第{KAI[y]}回',競馬場=place,距離='芝1600m外',天候=weather,馬場状態=going,頭数=len(rows),
      走破時計=top[0]['タイム'],前半3F=round(f3,1),後半3F=round(l3,1),前後半差=diff,ペース分類=pace,
      **{f'{i+1}着{k}':top[i][kk] for i in range(3) for k,kk in [('馬','馬名'),('人気','単勝人気'),('騎手','騎手名')]},
      単勝配当=pay('単勝',r'\d+'),馬連配当=pay('馬連',r'[\d-]+'),三連複配当=pay('3連複',r'[\d-]+'),ソースURL=url+' ; '+nurl))
    logging.info('%s ok %d rows nk=%d',y,len(rows),len(nk))
for n,d in [('races_summary',summ),('race_results_all',res),('race_laps',laps)]:
    pd.DataFrame(d).to_csv(f'data/processed/{n}.csv',index=False,encoding='utf-8-sig')
df=pd.DataFrame(res)
print('years',sorted(df.開催年.unique()),'rows',len(df),'不明cells',int((df=='不明').sum().sum()))
print('odds不明',int((df.単勝オッズ=='不明').sum()),'horseID不明',int((df.馬ID=='不明').sum()))
print(pd.DataFrame(summ).iloc[:2,:12].to_string(index=False))
if len(sys.argv)==1:
    p=json.load(open('state/progress.json')); p['phase1']='done'; json.dump(p,open('state/progress.json','w'),ensure_ascii=False,indent=1)
