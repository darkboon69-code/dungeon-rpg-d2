import os, time, random, requests, hashlib
UA={'User-Agent':'Mozilla/5.0 (compatible; asahihai-research/1.0)'}
_last={}
def get(url, enc=None, retries=2):
    os.makedirs('data/raw',exist_ok=True)
    f='data/raw/'+hashlib.md5(url.encode()).hexdigest()+'.html'
    if os.path.exists(f): return open(f,encoding='utf-8').read()
    host=url.split('/')[2]
    for i in range(retries+1):
        w=_last.get(host,0)+random.uniform(2.0,3.0)-time.time()
        if w>0: time.sleep(w)
        try:
            r=requests.get(url,headers=UA,timeout=30); _last[host]=time.time()
            if r.status_code==200:
                r.encoding=enc or r.apparent_encoding
                open(f,'w',encoding='utf-8').write(r.text); return r.text
            if r.status_code in (403,429) or r.status_code>=500: time.sleep(5*2**i)
            else: break
        except requests.RequestException: time.sleep(5*2**i)
    return None
