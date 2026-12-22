"""Paired full-inventory retrieval, intentionally using release-derived font resources."""
from pathlib import Path
from imageview import grayscale
import sys,io,json,gzip,csv
import numpy as np,cv2
from fontTools.ttLib import TTFont
from PIL import ImageFont
cv2.setNumThreads(1)
root=Path(sys.argv[1])
meta={int(r['page']):r['fold'] for r in csv.DictReader(open(Path(__file__).resolve().parent/'pages.csv'))}
entries=json.loads((root/'manifest.json').read_text())['pages']
hog=cv2.HOGDescriptor((36,36),(12,12),(6,6),(6,6),8)
def feature(a):
 # White ink in a black field. Crop to the nonzero support of the Otsu mask.
 b=cv2.threshold(a,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
 x,y,w,h=cv2.boundingRect(b)
 if w*h==0:return np.zeros(800,np.float32)
 img=np.pad(cv2.resize(b[y:y+h,x:x+w],(32,32),interpolation=cv2.INTER_AREA),2)
 v=hog.compute(img).ravel()
 return v/max(np.linalg.norm(v),1e-8)
def bank(pattern):
 out={}
 for path in sorted((root/'fonts').glob(pattern)):
  with TTFont(path) as font:
   table=font.getBestCmap()
   buf=io.BytesIO();font.flavor=None;font.save(buf);buf.seek(0)
   face=ImageFont.truetype(buf,80,layout_engine=ImageFont.Layout.BASIC)
   for x in table:
    if chr(x).isspace():continue
    mask=face.getmask(chr(x),mode='L')
    if not mask.getbbox():continue
    out[x]=feature(np.array(mask,dtype=np.uint8).reshape(mask.size[::-1]))
 print(pattern,len(out),flush=True)
 return out
def run():
 A=bank('guji-large-*.woff2'); B=bank('guji-plane*.woff2')
 keys=np.array(sorted(set(A)&set(B)))
 P=[np.stack([b[x] for x in keys]) for b in [A,B]]
 queries=[];vals=[];train=set()
 for e in entries:
  n=e['page'];fold=meta[n]
  if fold=='dev':continue
  d=json.loads(gzip.decompress((root/e['annotation']).read_bytes()))
  gs=[g for g in d['glyphs'] if g['size_class']=='large' and len(g['text'])==1]
  if fold=='train':
   train.update(ord(g['text']) for g in gs);continue
  img=grayscale(root,e,d)
  cs={c['id']:c for c in d['cells']}
  for g in gs:
   x,y,X,Y=cs[g['cell_id']]['bbox_xyxy'];dx=(X-x)*.07;dy=(Y-y)*.07
   sx=img.shape[1]/e['width'];sy=img.shape[0]/e['height']
   q=255-img[round((y+dy)*sy):round((Y-dy)*sy),round((x+dx)*sx):round((X-dx)*sx)]
   o=ord(g['text']);vals.append(feature(q))
   queries.append([fold,n,g['reading_order'],o,int(g['circled']),int(o in train),int(o in A and o in B)])
 print(len(keys),len(queries),flush=True)
 V=np.stack(vals)
 for bankmat in P:
  for i in range(0,len(V),128):
   sim=V[i:i+128]@bankmat.T
   for j,p in enumerate(sim):
    row=queries[i+j];cand=np.argpartition(-p,4)[:5]
    row.extend([int(keys[p.argmax()]),int(row[3] in keys[cand])])
 with open('template-results.csv','w') as f:
  w=csv.writer(f);w.writerow('fold page index label circle seen shared large large5 song song5'.split());w.writerows(queries)
 S={'shared':len(keys)}
 for fold in ['test','appendix']:
  rows=np.array([r[1:] for r in queries if r[0]==fold])
  M=rows[:,5]>0
  groups={'all':M,'new':M&(rows[:,4]==0),'seen':M&(rows[:,4]>0),'circle':M&(rows[:,3]>0),'plain':M&(rows[:,3]==0)}
  R={'excluded':int((~M).sum())}
  for name,m in groups.items():
   sub=rows[m];a=sub[:,6]==sub[:,2];b=sub[:,8]==sub[:,2]
   R[name]=[len(sub),int(a.sum()),int(sub[:,7].sum()),int(b.sum()),int(sub[:,9].sum()),int((a&~b).sum()),int((b&~a).sum())]
  S[fold]=R
 print(S)
 Path('templates.json').write_text(json.dumps(S,indent=2)+'\n')
if __name__=='__main__':run()
