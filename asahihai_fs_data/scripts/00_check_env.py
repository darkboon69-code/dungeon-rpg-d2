import importlib, subprocess, sys, json, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
pk = {'requests':'requests','bs4':'beautifulsoup4','lxml':'lxml','pandas':'pandas','openpyxl':'openpyxl'}
miss=[]
for m,p in pk.items():
    try: importlib.import_module(m)
    except ImportError: miss.append(p)
if miss: subprocess.check_call([sys.executable,'-m','pip','install','-q']+miss)
for d in ['state','data/raw','data/processed','logs','output']: os.makedirs(d,exist_ok=True)
if not os.path.exists('state/progress.json'):
    json.dump({'phase0':'done','phase1':'pending','phase2':'pending','phase3':'pending','phase4':'pending'},open('state/progress.json','w'),ensure_ascii=False,indent=1)
else:
    p=json.load(open('state/progress.json')); p['phase0']='done'; json.dump(p,open('state/progress.json','w'),ensure_ascii=False,indent=1)
print('installed:',miss or 'none'); print(open('state/progress.json').read().replace('\n',' '))
