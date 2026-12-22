import numpy as np,csv,json
from collections import defaultdict,Counter
from pathlib import Path
def load(name):return list(csv.DictReader(open(name+'.csv')))
results=load('template-results')
pages=list(csv.DictReader(open(Path(__file__).resolve().parent/'pages.csv')))
R={};rng=np.random.default_rng(312)
for fold in ['test','appendix']:
 rows=[r for r in results if r['shared']=='1' and r['fold']==fold]
 for kind in ['all','plain','circle']:
  rr=[r for r in rows if kind=='all' or r['circle']==('1' if kind=='circle' else '0')]
  if not rr:continue
  groups=defaultdict(lambda:np.zeros(3));labels=defaultdict(lambda:np.zeros(3))
  for r in rr:
   z=[r['large']==r['label'],r['song']==r['label'],1]
   groups[int(r['page'])]+=z;labels[r['label']]+=z
  M=np.stack(list(groups.values()));L=np.stack(list(labels.values()))
  samples=M[rng.integers(len(M),size=(10000,len(M)))].sum(1)
  ci=np.quantile(100*(samples[:,0]-samples[:,1])/samples[:,2],[.025,.975])
  means=M.sum(0); per=np.mean(L[:,:2]/L[:,2:],axis=0)*100
  R[fold+'_'+kind]=dict(pages=len(M),types=len(L),micro=(100*means[:2]/len(rr)).tolist(),macro=per.tolist(),delta=100*(means[0]-means[1])/len(rr),ci=ci.tolist())
for name,x in R.items():print(name,x)
for fold in ['all','test','appendix']:
 a=[r for r in pages if fold=='all' or r['fold']==fold]
 for method in ['row','lane','band']:
  edges=sum(int(r['edges']) for r in a);ok=sum(int(r[method+'_ok']) for r in a);hits=sum(int(r[method+'_hit']) for r in a)
  print(fold,method,ok,round(100*ok/len(a),2),hits,edges,round(100*hits/edges,2))
for name,a in json.load(open('recognition.json')).items():
 print(name,*(round(100*x/a['queries'],2) for x in [a['seen'][0],a['prior'],a['top1']]),round(100*a['top1']/a['seen'][0],2))
if Path('ring-results.csv').exists():
 r=load('ring-results')
 print('rings',len(r),sum(int(x['hit']) for x in r),Counter((x['label'],x['hit'])for x in r))
Path('paired.json').write_text(json.dumps(R,indent=2)+'\n')
