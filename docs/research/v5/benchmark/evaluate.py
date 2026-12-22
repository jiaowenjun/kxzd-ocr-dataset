from common import *
from distance import edits
import numpy as np
from scipy.stats import kendalltau
from scipy.spatial import cKDTree
from prepare import iou
def decode(p,c,box,vocab):
    taken=set()
    cols=defaultdict(list)
    a,b,u,v=box
    for i in np.argsort(p.max(1)*-1,kind='stable'):
        role=int(p[i].argmax())
        if not role:continue
        x,y,r,s=GRID[i]
        col=int((16-r)//2)
        # Half-unit grid for centred small cells
        mask={(xx,yy) for xx in range(int(2*x),int(2*r)) for yy in range(y,s)}
        if mask&taken:continue
        taken.update(mask)
        if (role in (3,4) and r-x>1) or (role==5 and r-x==1):role=2
        xy=[a+x*(u-a)/16,b+y*(v-b)/24,a+r*(u-a)/16,b+s*(v-b)/24]
        cols[col].append([[x,y,r,s],'' if role==1 else vocab.get(int(c[i]),'□'),role,xy])
    out=[]
    for k in sorted(cols):
        pair=[]
        def flush():
            out.extend(sorted(pair,key=lambda z:(-z[0][0],z[0][1])))
            pair.clear()
        for row in sorted(cols[k],key=lambda z:z[0][1]):
            x,y,r,s=row[0]
            if r-x>1 or x%1:
                flush()
                out.append(row)
            else:pair.append(row)
        flush()
    return out
def spans(a):
    seq=[]
    for row in a:
        k=tuple(row[0])
        if row[2]==4 and seq and seq[-1]:seq[-1].append(k)
        elif row[2] in (3,4):seq.append([k])
        elif row[2]!=1:seq.append([])
    return {tuple(z) for z in seq if z}
def measures(gt,pr,truegroups=None):
    z={}
    def f(name,g,h):
        z[name+'_tp']=len(g&h)
        z[name+'_ref']=len(g)
        z[name+'_pred']=len(h)
    def occupied(a):return {tuple(row[0]):row for row in a if row[2]>1}
    A,B=occupied(gt),occupied(pr)
    assert len(A)==sum(x[2]>1 for x in gt)
    for role,key in [(1,'blank'),(5,'circle')]:
        f(key,*({tuple(t[0]) for t in a if t[2]==role} for a in (gt,pr)))
    g,h=truegroups if truegroups is not None else spans(gt),spans(pr)
    f('group',g,h)
    f('bound',*({(v[j],j) for v in a for j in (0,-1)} for a in (g,h)))
    f('slot',A.keys(),B.keys())
    f('large',*({k for k in u if k[2]-k[0]==2} for u in (A,B)))
    f('joint',*({(k,x[1]) for k,x in u.items()} for u in (A,B)))
    keys=A.keys()&B.keys()
    z['unk']=sum(t[1]=='□' for t in B.values())
    z['oov']=sum(t[1] not in VOC for t in A.values())
    z['known']=sum(k in keys and t[1]==B[k][1] and t[1] in VOC for k,t in A.items())
    z['center']=sum(np.linalg.norm((np.array(A[k][3])-B[k][3]).reshape(2,2).mean(0))/np.sqrt((A[k][3][2]-A[k][3][0])*(A[k][3][3]-A[k][3][1])) for k in keys)
    order={k:i for i,k in enumerate(A)}
    z['tau']=float(kendalltau(range(len(keys)),[order[k] for k in B if k in keys]).statistic) if len(keys)>1 else None
    t,w=[''.join(x[1] for x in a) for a in [gt,pr]]
    z.update(length=len(t),edits=edits(t,w))
    def box(a):return np.array([x[3] for x in a.values()]).reshape(-1,4)
    aa,bb=box(A),box(B)
    def mid(q):return (q[:,:2]+q[:,2:])/2
    radius=max(np.max(q[:,2:]-q[:,:2],initial=0) for q in (aa,bb))*1.5
    pairs=cKDTree(mid(aa)).query_ball_tree(cKDTree(mid(bb)),radius)
    aa1,bb1=set(),set()
    for score,i,j in sorted(((iou(aa[i],bb[j]),i,j) for i,row in enumerate(pairs) for j in row),reverse=True):
        if score<.5:break
        if i not in aa1 and j not in bb1:aa1.add(i);bb1.add(j)
    z.update(det_tp=len(aa1),det_ref=len(A),det_pred=len(B))
    return z
def aggregate(rows):
    s=Counter()
    for row in rows:s.update({k:v for k,v in row.items() if isinstance(v,(int,float))})
    res=dict(pages=len(rows),cer=s['edits']/s['length'],tau=s['tau']/sum(r['tau'] is not None for r in rows),center=s['center']/s['slot_tp'],oov=s['oov']/s['slot_ref'],iv=s['known']/(s['slot_ref']-s['oov']),unknown=s['unk']/s['slot_pred'])
    for k in ['slot','det','blank','large','circle','group','bound','joint']:
        t,g,h=(s[k+x] for x in ('_tp','_ref','_pred'))
        res[k]=dict(tp=t,ref=g,pred=h,f=2*t/(g+h) if g+h else None,p=t/h if h else None,r=t/g if g else None)
    return res
def interval(a,b):
    rng=np.random.default_rng(1729)
    ids=rng.integers(len(a),size=(2000,len(a)))
    return np.quantile(np.array(a)[ids].sum(1)/np.array(b)[ids].sum(1),[.025,.975]).tolist()
if __name__=='__main__':
    VOC=load(R/'vocab.json')
    vox={v:k for k,v in VOC.items()}
    panel=[r for r in rows('split.csv') if r['panel']=='1' and r['split']=='test']
    frames={r['page']:r for r in rows('frames.csv')}
    report={}
    for seed in [17,29]:
        z=np.load(R/f'out{seed}.npz')
        metrics=[]
        for r,p,c in zip(panel,z['p'].reshape(160,760,6),z['c'].reshape(160,760),strict=True):
            page=r['page']
            box=list(map(int,frames[page]['box'].split()))
            d=label(r)
            gt=reference(d)
            gg={k:tuple(t[0]) for k,t in zip(d['reading_order'],gt)}
            ix={k:i for i,k in enumerate(d['reading_order'])}
            exact={tuple(gg[k] for k in sorted(group,key=ix.get)) for group in groups(d)}
            pred=decode(p,c,box,vox)
            ref=dict(page=page,objects=gt,groups=sorted(exact),fold=d['layout_detection']['fish_tail_column']['source_register'],marks=d['marks'],frame=d['frame_annotation']['bbox_xyxy'])
            check=json.loads(json.dumps(ref))
            assert ''.join(x[1] for x in check['objects'])==''.join(d['transcription'].split())
            assert len(check['objects'])==len(d['cells']) and len(check['groups'])==len(groups(d))
            if seed==17 and page==panel[0]['page']:
                dump('example-reference.json',ref)
                dump('example-prediction.json',dict(page=page,objects=pred,groups=sorted(spans(pred)),frame=box))
            metrics.append(dict(page=page,collection=r['collection'],**measures(gt,pred,exact)))
        table(f'pages{seed}.csv',metrics)
        result=aggregate(metrics)
        result['ci']={k:interval([2*r[k+'_tp'] for r in metrics],[r[k+'_ref']+r[k+'_pred'] for r in metrics]) for k in ['joint','slot','group','circle','det']}
        result['cerCI']=interval([r['edits'] for r in metrics],[r['length'] for r in metrics])
        result['collections']={coll:aggregate([r for r in metrics if r['collection']==coll]) for coll in ['亥集','補遺']}
        report[seed]=result
        print(seed,result['cer'],result['joint'],result['group'])
    dump('reconstruction.json',report)
