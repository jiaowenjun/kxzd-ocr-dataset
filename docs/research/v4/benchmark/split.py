from common import *
import re
out=[]
seen={}
for c in load(ROOT/'data/catalog.json')['collections']:
    m=ROOT/'data'/c['manifest']
    a=m.parent/'labels/annotations'
    pages={int(p.stem[5:]) for p in a.glob('kwyd-*.json')}
    split='train' if c['order']<=10 else 'val' if c['order']==11 else 'test'
    pool=[]
    for e in load(m)['pages']:
        n=e['page']
        if n not in pages:continue
        with (a/(e['page_id']+'.json')).open('rb') as f:b=f.read(2300)
        status=re.search(rb'"transcription"\s*:\s*"(\w+)"',b)[1].decode()
        assert status in ['first','draft']
        s=split if status=='first' else 'excluded'
        h=e['image']['sha256']
        assert seen.setdefault(h,s)==s
        r=dict(page=n,collection=c['name'],split=s,panel=0,human=int(b'human_verified' in b),path=e['image']['path'],hash=h)
        out.append(r)
        if s==split:pool.append(r)
        else:print('drop',r)
    for r in sorted(pool,key=lambda r:key(r['page']))[:dict(train=40,val=48,test=80)[split]]:r['panel']=1
    print(c['name'],len(pool),flush=True)
assert len(out)==6824 and sum(r['human'] for r in out)==411
table('split.csv',out)
print(Counter(r['split'] for r in out))
