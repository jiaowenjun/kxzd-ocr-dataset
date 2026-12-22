"""Audit unmodified KXZD v0.0.1. Usage: python audit.py /path/to/site"""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import sys,json,csv,gzip,statistics,bisect
from fontTools.ttLib import TTFont
from PIL import Image
import io
root=Path(sys.argv[1])
def sha(data): return sha256(data).hexdigest()
manifest=(root/'manifest.json').read_bytes()
m=json.loads(manifest)
def save(name,data): Path(name+'.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
assert m['version']=='0.0.1'
assert sorted(m['blank']+[e['page'] for e in m['pages']])==list(range(m['start'],m['end']+1))
def private(x): return 0xe000<=x<=0xf8ff or 0xf0000<=x<=0xffffd or 0x100000<=x<=0x10fffd
A=defaultdict(Counter); counts=Counter(); pages=[]; freq=Counter(); cls=defaultdict(Counter); pua=defaultdict(list)
split=defaultdict(Counter); errors=defaultdict(list); sets=defaultdict(set); sig=sha256()
for e in m['pages']:
 n=e['page']; data=(root/e['annotation']).read_bytes();sig.update(data);d=json.loads(gzip.decompress(data))
 img=(root/e['image']).read_bytes();pv=e['preview']
 assert sha(img)==pv['sha256'] and Image.open(io.BytesIO(img)).size==(pv['width'],pv['height'])
 assert all(d['image'][k]==e[k] for k in ['width','height','sha256']) and d['page_id']==f'kwyd-{n:05}'
 volume=d['source']['source_image_path'].split('/')[0];v=int(volume.split('.')[0]);fold='train' if v<11 else 'dev' if v==11 else 'test' if v==12 else 'appendix'
 sets[fold].add(e['sha256']); A['volume'][volume]+=1
 for k,x in d['annotation_status'].items():A[k][x]+=1
 for k in ['grid_profile','split_group']:A[k][d['page_layout'][k]]+=1
 A['frame_shapes'][d['frame_annotation']['geometry']['type']]+=1
 A['register_status'][d['layout_detection']['fish_tail_column']['register_status']]+=1
 A['edge_count'][len(d.get('frame_edges',[]))]+=1
 cells={c['id']:c for c in d['cells']}; gs={g['id']:g for g in d['glyphs']}; order=d['reading_order']; t=d['text']
 def check(cond,label):
  if not cond:errors[label].append(n)
 check(len(cells)==len(d['cells']) and len(gs)==len(d['glyphs'])==len(order) and set(order)==set(gs),'ids')
 check(''.join(gs[j]['text'] for j in order)==t,'ordered text')
 check(''.join(d['transcription'].split())==t,'whitespace')
 check(all(c['empty']==(c['glyph_id'] is None) and (c['empty'] or gs[c['glyph_id']]['cell_id']==c['id']) for c in cells.values()),'reverse')
 check(all(c['bbox_xyxy'] and c['grid_bbox'] for c in cells.values()),'dual')
 check(all(cells[g['cell_id']]['glyph_id']==j for j,g in gs.items()),'forward')
 counts['raised']+=sum(c['grid_bbox'][1]<0 for c in cells.values())
 check(all(0<=x<X<=16 and (0<=y<Y<=24 or (y==-2 and Y==0 and X-x==2)) for x,y,X,Y in (c['grid_bbox'] for c in cells.values())),'extent')
 check(all(0<=x<X<=e['width'] and 0<=y<Y<=e['height'] for x,y,X,Y in (c['bbox_xyxy'] for c in cells.values())),'pixel extent')
 pos=0; seq=[]; gates=defaultdict(list); large=0
 for i,j in enumerate(order):
  g=gs[j]; val=g['text'];s=g['size_class']; c=cells[g['cell_id']];x,y,X,Y=c['grid_bbox'];col=g['column_id']
  check(g['text_span_cp']==[pos,pos+len(val)] and g['reading_order']==i,'span');pos+=len(val)
  if s=='large':large+=1
  if X-x==2:gates[col].append(y)
  seq.append((col,-(X+x),y,i))
  A['size'][s]+=1;A['length'][len(val)]+=1;cls[s].update(val)
  counts['circled']+=int(g['circled']);counts['ligature']+=int(g['ligature'])
  counts['ink']+=int(g['ink_bbox_xyxy'] is not None);counts['roles']+=int(g['semantic_role'] is not None)
  for ch in val:
   if private(ord(ch)):pua[f'U+{ord(ch):04X}'].append([n,j,s])
 freq.update(t);split[fold].update(t)
 A['cell_status'].update(c['geometry_status'] for c in cells.values())
 A['column'].update(c['class'] for c in d['columns']); A['region'].update(c['class'] for c in d['regions'])
 titles=Counter(); circle=set(); titlecols=defaultdict(set)
 for mark in d['marks']:
  kind=mark['class']; A['mark'][kind]+=1
  check(bool(mark['target_glyph_ids']) and set(mark['target_glyph_ids'])<=gs.keys(),'targets')
  if kind=='circle':circle.update(mark['target_glyph_ids'])
  if kind=='book-title-box':
   titles[mark['source_overlay_id']]+=1
   titlecols[mark['source_overlay_id']].add(mark['column_id'])
 check(circle=={j for j,g in gs.items() if g['circled']},'circle')
 counts['cross_main']+=sum(len(cols)>1 for cols in titlecols.values())
 row=dict(page=n,group=v,fold=fold,glyphs=len(gs),cp=len(t),large=large,blank=len(cells)-len(gs),titles=len(titles),fragmented=sum(q>1 for q in titles.values()),circles=len(circle),frame=d['frame_annotation']['annotation_source'],multi=sum(len(g['text'])>1 for g in gs.values()),mixed=int(0<large<len(gs)),edges=len(gs)-1)
 for cuts in gates.values():cuts.sort()
 for label,fun in [('lane',lambda r:r[:3]),('row',lambda r:(r[0],r[2],r[1])),('band',lambda r:(r[0],bisect.bisect_left(gates[r[0]],r[2])+bisect.bisect_right(gates[r[0]],r[2]),r[1],r[2]))]:
  pred=[r[3] for r in sorted(seq,key=fun)]
  assert len({fun(r) for r in seq})==len(seq)
  row[label+'_ok']=int(pred==list(range(len(gs))))
  row[label+'_hit']=sum(b==a+1 for a,b in zip(pred,pred[1:]))
 pages.append(row);counts.update({k:v for k,v in row.items() if isinstance(v,int) and k not in ['page','group']})
 if len(pages)%1000==0:print(len(pages),flush=True)
with open('pages.csv','w') as f:
 writer=csv.DictWriter(f,fieldnames=pages[0]);writer.writeheader();writer.writerows(pages)
save('pua-locations',pua)
def dist(C):
 return dict(types=len(C),tokens=C.total(),singletons=sum(q==1 for q in C.values()),private_types=sum(private(ord(ch)) for ch in C),private_tokens=sum(q for ch,q in C.items() if private(ord(ch))),planes={k:[len([ch for ch in C if ord(ch)>>16==k]),sum(q for ch,q in C.items() if ord(ch)>>16==k)] for k in sorted(set(ord(ch)>>16 for ch in C))})
fonts=defaultdict(set); real=defaultdict(set)
for path in sorted((root/'fonts').glob('guji-*.woff2')):
 name='large' if 'large' in path.name else 'wuying' if 'wuying' in path.name else 'song'
 with TTFont(path) as font:
  for x,g in font.getBestCmap().items():
   fonts[name].add(chr(x))
   if font['glyf'][g].numberOfContours!=0:real[name].add(chr(x))
def diff(c,f):
 return [len(c.keys()-f),sum(c[x] for x in c.keys()-f),[f'U+{ord(x):04X}' for x in sorted(c.keys()-f)][:20]]
F={k:dict(cmap=len(f),contours=len(real[k]),missing={s:diff(c,real[k]) for s,c in cls.items()},body=diff(freq,real[k])) for k,f in fonts.items()}
F['union']=diff(freq,set.union(*real.values()))
groups={k:dict(pages=sum(p['fold']==k for p in pages),**dist(c),unseen=diff(c,split['train'].keys())[:2]) for k,c in split.items()}
for a in sets:
 for b in sets:
  if a!=b:assert not sets[a]&sets[b]
S=dict(manifest=sha(manifest),gz_sha256=sig.hexdigest(),pages=len(pages),counts=counts,categories=A,errors=errors,chars=dist(freq),large=dist(cls['large']),small=dist(cls['small']),fonts=F,groups=groups,frequency_bins=[[lo,hi,sum(lo<=q<=hi for q in freq.values()),sum(q for q in freq.values() if lo<=q<=hi)] for lo,hi in [(1,1),(2,5),(6,20),(21,100),(101,1000),(1001,10**9)]])
save('audit',S);print(json.dumps(S,ensure_ascii=False))
