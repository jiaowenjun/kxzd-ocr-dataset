"""Image-based diagnosis on the released WebP images. Run after audit.py."""
import json,sys,gzip,csv
from collections import Counter,defaultdict
from pathlib import Path
from imageview import grayscale
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
cv2.setNumThreads(1)
root=Path(sys.argv[1])
meta={int(r['page']):r['fold'] for r in csv.DictReader(open(Path(__file__).resolve().parent/'pages.csv'))}
entries=json.loads((root/'manifest.json').read_text())['pages']
def unit(x):
 return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-8)
# Sample the central 86% with 16x16 bilinear interpolation.
u=(np.arange(16,dtype='float32')+.5)/16*.86+.07
def process(e):
 d=json.loads(gzip.decompress((root/e['annotation']).read_bytes()))
 img=grayscale(root,e,d)
 cs={c['id']:c for c in d['cells']}
 glyph=[g for g in d['glyphs'] if len(g['text'])==1]
 if not glyph:return [],[],[]
 x,y,X,Y=np.array([cs[g['cell_id']]['bbox_xyxy'] for g in glyph],dtype='float32').T[:,:,None]
 xs=(x+(X-x)*u)*img.shape[1]/e['width']-.5
 ys=(y+(Y-y)*u)*img.shape[0]/e['height']-.5
 arr=cv2.remap(img,np.repeat(xs,16,axis=0),np.repeat(ys.flatten()[:,None],16,axis=1),cv2.INTER_LINEAR).reshape(-1,256).astype('float32')
 arr=unit(arr.mean(axis=1,keepdims=True)-arr)
 return [g['text'] for g in glyph],[g['size_class'] for g in glyph],arr
counts=defaultdict(Counter); sums=defaultdict(dict); out={};records=[]
with ThreadPoolExecutor(4) as pool:
 train=[e for e in entries if meta[e['page']]=='train']
 for num,(text,sz,a) in enumerate(pool.map(process,train)):
  for c,s,v in zip(text,sz,a):
   counts[s][c]+=1
   if c not in sums[s]:sums[s][c]=v.copy()
   else:sums[s][c]+=v
  if num%500==0:print('train',num,flush=True)
 for fold in ['dev','test','appendix']:
  items=[e for e in entries if meta[e['page']]==fold]
  data=list(pool.map(process,items))
  for size in ['small','large']:
   C=counts[size];labels=sorted(C);proto=unit(np.stack([sums[size][c] for c in labels]))
   idx={c:i for i,c in enumerate(labels)}
   test=[(e['page'],c,v) for e,(text,sz,a) in zip(items,data) for c,s,v in zip(text,sz,a) if s==size]
   pn,y,V=zip(*test);V=np.stack(V);true=np.array([idx.get(c,-1) for c in y]);freq=np.array([C[c] for c in y])
   pred=np.concatenate([(V[i:i+256]@proto.T).argmax(axis=1) for i in range(0,len(y),256)])
   ok=(pred==true); seen=freq>0
   def score(mask):return [int(mask.sum()),int(ok[mask].sum())]
   R=dict(training=C.total(),vocab=len(C),queries=len(y),types=len(set(y)),top1=int(ok.sum()),prior=y.count(C.most_common(1)[0][0]),seen=score(seen),rare=score(seen&(freq<=5)),mid=score((freq>5)&(freq<=100)),frequent=score(freq>100))
   out[fold+'_'+size]=R;print(fold,size,R,flush=True)
   ids=np.array(pn)
   for n in sorted(set(pn)):
    mask=ids==n
    records.append([fold,size,n,int(mask.sum()),int(seen[mask].sum()),int(ok[mask].sum())])
with open('recognition-pages.csv','w') as f:
 w=csv.writer(f);w.writerow(['fold','size','page','queries','seen','correct']);w.writerows(records)
Path('recognition.json').write_text(json.dumps(out,indent=2)+'\n')
