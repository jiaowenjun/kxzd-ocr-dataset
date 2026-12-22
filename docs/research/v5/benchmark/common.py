import os, json, csv, hashlib
from pathlib import Path
from collections import Counter, defaultdict
ROOT=Path(__file__).resolve().parents[4]
R=Path(__file__).resolve().parents[1]/'results'
T=Path(os.environ['TMPDIR'])
def load(p): return json.loads(Path(p).read_bytes())
def dump(p,v): (R/p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def table(p,rows):
    with (R/p).open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def rows(p):
    with (R/p).open() as f: return list(csv.DictReader(f))
def sha(b): return hashlib.sha256(b).hexdigest()
def key(n): return sha(('kx4-'+str(n)).encode())
def label(r):return load(ROOT/'data'/r['collection']/'labels/annotations'/('kwyd-%05d.json'%int(r['page'])))
def scan(r):
    raw=(ROOT/'data'/r['collection']/r['path']).read_bytes()
    assert sha(raw)==r['hash']
    return raw
def groups(d):
    g=defaultdict(list)
    for m in d['marks']:
        if m['class']=='book-title-box':g[m['source_overlay_id']]+=m['target_glyph_ids']
    return list(g.values())
def grid():
    for x in range(14,-1,-2):
        for a,w in [(1,1),(0,1),(.5,1),(0,2)]:
            for y in range(25-w):yield x+a,y,x+a+w,y+w
GRID=list(grid())
def reference(d):
    cells={c['glyph_id']:c for c in d['cells'] if not c['empty']}
    gs={g['id']:g for g in d['glyphs']}
    ix={k:i for i,k in enumerate(d['reading_order'])}
    tags={k:(3 if j==0 else 4) for group in groups(d) for j,k in enumerate(sorted(group,key=ix.get))}
    def obj(c,t,y):
        return [c['grid_bbox'],t,y,c['bbox_xyxy']]
    return [obj(cells[k],gs[k]['text'],tags.get(k,5 if gs[k]['circled'] else 2)) for k in d['reading_order']]+[obj(c,'',1) for c in d['cells'] if c['empty']]
