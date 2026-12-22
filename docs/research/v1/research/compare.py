"""Within-page original vs. preview differences in percentage points."""
import csv,json
from collections import defaultdict
from pathlib import Path
import numpy as np
rng=np.random.default_rng(6772)
def read(path):return list(csv.DictReader(open(path+'.csv')))
summary={}
def pair(key,rows):
 counts=np.array(rows)
 assert (counts[:,0]>0).all()
 den,orig,pv=counts.sum(0)
 dist=counts[rng.integers(0,len(counts),(10000,len(counts)))].sum(1)
 delta=100*(dist[:,1]-dist[:,2])/dist[:,0]
 summary[key]=dict(pages=len(rows),n=int(den),original=int(orig),preview=int(pv),original_pct=100*orig/den,preview_pct=100*pv/den,delta=100*(orig-pv)/den,ci=np.quantile(delta,[.025,.975]).tolist())
 print(key,' '.join(str(round(q,3)) for q in [den,orig,pv,100*orig/den,100*pv/den,100*(orig-pv)/den,*summary[key]['ci']]))
def loadkey(path,fields):
 return {tuple(r[k] for k in fields):r for r in read(path)}
for filename,fields in [('template-results',['fold','page','index']),('recognition-pages',['fold','size','page'])]:
 P=loadkey(filename,fields);O=loadkey('original/'+filename,fields)
 assert P.keys()==O.keys()
 for fold in ['test','appendix']:
  if filename.startswith('template'):
   for method in ['large','song']:
    buckets=defaultdict(lambda:np.zeros(3))
    for k,x in P.items():
     y=O[k];assert all(x[f]==y[f] for f in ['label','circle','seen','shared'])
     if x['fold']==fold and x['shared']=='1':buckets[x['page']]+=[1,y[method]==y['label'],x[method]==x['label']]
    pair(fold+'_font_'+method,list(buckets.values()))
  else:
   for size in ['large','small']:
    a=[]
    for k,x in P.items():
     y=O[k];assert x['queries']==y['queries'] and x['seen']==y['seen']
     if x['fold']==fold and x['size']==size:a.append(list(map(int,[x['queries'],y['correct'],x['correct']])))
    pair(fold+'_mean_'+size,a)
Path('views.json').write_text(json.dumps(summary,indent=2)+'\n')
