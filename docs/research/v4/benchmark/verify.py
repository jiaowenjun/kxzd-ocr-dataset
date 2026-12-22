"""Recompute test counts from saved outputs, independently enumerating all box pairs."""
from common import *
from distance import edits
import evaluate as ev
import numpy as np,gzip
from scipy.stats import kendalltau
voc={v:k for k,v in load(R/'vocab.json').items()}
ocr=json.loads(gzip.decompress((R/'ocr.json.gz').read_bytes()))
stats={r['page']:r for r in rows('ocr.csv')}
frames={r['page']:r for r in rows('frames.csv')}
runs=[]
for seed in (17,29):
    data=np.load(R/f'out{seed}.npz')
    runs.append((rows(f'pages{seed}.csv'),data['p'].reshape(-1,760,6),data['c'].reshape(-1,760)))
i=0
for row in rows('split.csv'):
    if row['split']!='test':continue
    n=row['page']
    d=label(row)
    t=''.join(d['transcription'].split())
    assert edits(t,ocr[n])==int(stats[n]['edits'])
    if row['panel']=='0':continue
    cs={a['glyph_id']:a for a in d['cells'] if a['glyph_id']}
    gs={a['id']:a for a in d['glyphs']}
    idx={gid:j for j,gid in enumerate(d['reading_order'])}
    grid=lambda k:tuple(cs[k]['grid_bbox'])
    ordered={grid(k):idx[k] for k in idx}
    mark={tuple(grid(k) for k in sorted(g,key=idx.get)) for g in groups(d)}
    circ={grid(k) for k in gs if gs[k]['circled']}
    for scores,p,c in runs:
        z=scores[i]
        assert z['page']==n
        b=[a for a in ev.decode(p[i],c[i],list(map(int,frames[n]['box'].split())),voc) if a[2]>1]
        A=np.array([cs[k]['bbox_xyxy'] for k in cs])
        B=np.array([x[3] for x in b]).reshape(-1,4)
        lo=np.maximum(A[:,None,:2],B[:,:2])
        hi=np.minimum(A[:,None,2:],B[:,2:])
        inter=np.maximum(0,hi-lo).prod(axis=2)
        area=lambda a:(a[:,2:]-a[:,:2]).prod(axis=1)
        overlap=inter/(area(A)[:,None]+area(B)-inter)
        pairs=[(overlap[j,k],j,k) for j,k in zip(*np.where(overlap>=.5))]
        a1,b1=set(),set()
        for _,j,k in sorted(pairs,reverse=True):
            if j not in a1 and k not in b1:a1.add(j);b1.add(k)
        assert len(a1)==int(z['det_tp'])
        assert len(circ&{tuple(x[0]) for x in b if x[2]==5})==int(z['circle_tp'])
        assert len(mark & ev.spans(b))==int(z['group_tp'])
        s=[ordered[tuple(x[0])] for x in b if tuple(x[0]) in ordered]
        if len(s)>1:
            inv=sum(sum(v<t for v in s[j+1:]) for j,t in enumerate(s))
            assert abs(1-4*inv/(len(s)*(len(s)-1))-float(z['tau']))<1e-10
        assert edits(t,''.join(x[1] for x in b))==int(z['edits'])
    i+=1
assert i==160 and len(ocr)==800
print('OCR distances 800, two runs x 160 pages, exhaustively matched boxes, groups, circles, inversion counts and body edits verified.')
