"""Exploratory mask ablation with known circle status. Run after templates.py."""
from collections import defaultdict
from templates import *
R=[r for r in csv.DictReader(open('template-results.csv')) if r['shared']=='1' and r['circle']=='1']
A=bank('guji-large-*.woff2')
shared=set()
for path in sorted((root/'fonts').glob('guji-plane*.woff2')):
 with TTFont(path) as f:shared.update(x for x in f.getBestCmap() if not chr(x).isspace())
keys=np.array(sorted(shared&set(A)))
assert len(keys)==47004
P=np.stack([A[o] for o in keys])
byid=defaultdict(list)
for r in R:byid[int(r['page'])].append(r)
records=[]
for e in entries:
 if e['page'] not in byid:continue
 d=json.loads(gzip.decompress((root/e['annotation']).read_bytes()))
 img=grayscale(root,e,d)
 sx=img.shape[1]/e['width'];sy=img.shape[0]/e['height']
 cs={c['id']:c for c in d['cells']}
 for r in byid[e['page']]:
  g=d['glyphs'][int(r['index'])]
  x,y,X,Y=cs[g['cell_id']]['bbox_xyxy'];dx=(X-x)*.07;dy=(Y-y)*.07
  q=255-img[round((y+dy)*sy):round((Y-dy)*sy),round((x+dx)*sx):round((X-dx)*sx)]
  yy,xx=np.indices(q.shape);h,w=q.shape
  mask=((yy+.5)/h-.5)**2+((xx+.5)/w-.5)**2<=.40**2
  cut=np.where(mask,q,0)
  records.append((r,feature(q),feature(cut)))
pred=keys[np.argmax(np.stack([q for r,x,q in records])@P.T,axis=1)]
raw=keys[np.argmax(np.stack([x for r,x,q in records])@P.T,axis=1)]
assert all(int(r['large'])==p for (r,_,_),p in zip(records,raw))
rows=[]
for (r,_,_),p in zip(records,pred):
 rows.append([r['page'],r['index'],r['label'],r['large'],p,int(p==int(r['label']))])
print(len(rows),sum(x[-1] for x in rows))
with open('ring-results.csv','w') as f:
 w=csv.writer(f);w.writerow('page index label original masked hit'.split());w.writerows(rows)
