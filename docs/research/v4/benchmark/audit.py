from common import *
import subprocess, re, math
G=Path(os.environ['GUJI'])
def git(*a):return subprocess.check_output(['git','-C',str(G),*a])
rev='f486dcfee0f5e22f86c79d84ac879a6de250a5c6'
path='datasets/kangxi-gold/annotations/'
log=git('log',rev,'--no-renames','--format=@%H','--name-only','--',path+'*.gj').decode()
hist=defaultdict(list)
for s in log.splitlines():
    if s.startswith('@'):commit=s[1:]
    if s.endswith('.gj'):hist[int(Path(s).stem)].append(commit)
# Reconstruct hashes directly from pinned Git blobs
files=git('ls-tree','-r',rev,'--',path).decode().splitlines()
p=subprocess.Popen(['git','-C',str(G),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
dig={}
for s in files:
    if not s.endswith('.gj'):continue
    p.stdin.write((s.split()[2]+'\n').encode())
    p.stdin.flush()
    size=int(p.stdout.readline().split()[2])
    dig[int(Path(s.split()[-1]).stem)]=sha(p.stdout.read(size))
    assert p.stdout.read(1)==b'\n'
p.stdin.close()
assert p.wait()==0
reg={int(g['cp'],16):g for g in json.loads(git('show',rev+':apps/guji-preview-grid/src/pua-registry.json'))['glyphs']}
pu=defaultdict(list)
freq=Counter()
pieces=Counter()
lens=Counter()
openings=Counter()
audit=[]
cov=[]
for i,r in enumerate(rows('split.csv')):
    d=label(r)
    n=int(r['page'])
    if i%500==0: print(i,n,flush=True)
    assert (r['human']=='1')==(d['annotation_status']['frame_edges']=='human_verified')
    assert (r['split']=='excluded')==(d['annotation_status']['transcription']=='draft')
    assert r['hash']==d['image']['sha256']
    text_hash=d['provenance']['source_text_sha256']
    audit.append(dict(page=n,pass1=int(r['split']!='excluded'),match=int(text_hash==dig.get(n)),changes=len(hist[n]),last=(hist[n] or [''])[0],source=text_hash))
    text=''.join(d['transcription'].split())
    freq.update(text)
    gs={g['id']:g for g in d['glyphs']}
    cs={c['id']:c for c in d['cells']}
    col=Counter(g['column_id'] for g in d['glyphs'])
    lens.update(col[c['id']] for c in d['columns'] if c['class']=='body-column')
    for j,k in enumerate(d['reading_order']):
        g=gs[k]
        for v in map(ord,g['text']):
            if 0xe000<=v<=0xf8ff or 0xf0000<=v<=0xffffd or 0x100000<=v<=0x10fffd:
                pu[v].append([n,j,g['cell_id'],g['size_class'],cs[g['cell_id']]['bbox_xyxy']])
    z=Counter()
    for m in d['marks']:
        if m['class']=='book-title-box':
            z[m['source_overlay_id']]+=1
            openings.update(m.get('open_edges',[]))
    pieces.update(z.values())
    cov.append(dict(page=n,collection=r['collection'],first=r['split']!='excluded',frame=r['human'],group=len(z),span=sum(v>1 for v in z.values()),scalar=len(text),columns=len(d['columns'])-1,cells=len(gs),large=sum(g['size_class']=='large' for g in gs.values()),circle=sum(g['circled'] for g in gs.values()),private=any(0xe000<=ord(c)<=0xf8ff or ord(c)>=0xf0000 for c in text),fold=int(bool(d['layout_detection']['fish_tail_column']['source_register'])),multi=any(len(g['text'])>1 for g in gs.values())))
table('history.csv',audit)
table('profiles.csv',cov)
dump('pua.json',[dict(code=f'U+{k:04X}',form=reg.get(k,{}).get('char'),description=reg.get(k,{}).get('description'),status='local record' if k in reg else 'source locator only',sites=v) for k,v in sorted(pu.items())])
def dist(counts):
    return [[sum(l<=n<=h for n in counts),sum(n for n in counts if l<=n<=h)] for l,h in [(1,1),(2,5),(6,10),(11,9999999)]]
def profile(a):
    a=sorted(a)
    return [round(sum(a)/len(a),3),*[a[int((len(a)-1)*q)] for q in (0,.1,.5,.9,1)]]
summary=dict(revision=rev,matched=sum(r['match'] for r in audit),commits=len({c for r in audit for c in hist[r['page']]}),multiple=sum(r['changes']>1 for r in audit),events=sum(r['changes'] for r in audit),types=len(freq),tail=dist(freq.values()),pieces=pieces,openings=openings,columns=profile(list(lens.elements())),pua=len(pu),descriptions=len(set(pu)&set(reg)),profiles={k:profile([r[k] for r in cov]) for k in ['cells','large','group','circle','scalar','columns']})
dump('audit.json',summary)
print(summary)
batch=[]
for c in dict.fromkeys(r['collection'] for r in cov):
    choices=[r for r in cov if r['first'] and r['collection']==c]
    idx=set()
    for kind in ('frame','private','multi','span','circle','fold','any','any','any','any'):
        pick=next((r for r in sorted(choices,key=lambda r:sha(('recheck'+str(r['page'])).encode())) if r['page'] not in idx and (kind=='any' or int(r[kind]))),None)
        if pick:
            idx.add(pick['page'])
            batch.append(dict(page=pick['page'],collection=c,reason=kind))
table('review-sample.csv',batch)
