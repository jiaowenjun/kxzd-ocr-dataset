from common import *
from distance import edits
import gzip
scores=[]
predictions={}
for r in rows('split.csv'):
    if r['split']!='test':continue
    n=int(r['page'])
    d=label(r)
    t=''.join(d['transcription'].split())
    f=Path(os.environ['GUJI'])/('var/ocr-cache/original/%04d.json'%n)
    c=load(f) if f.exists() else {}
    ok=c.get('ok') and c['sha256']==r['hash'] and c['model']=='paddle-onnx-original' and c['source']['kind']=='original' and c['page']==n
    h=''.join(c['markdown'].split()) if ok else ''
    predictions[n]=h
    scores.append(dict(page=n,collection=r['collection'],panel=r['panel'],length=len(t),predicted=len(h),edits=edits(t,h),algorithm=c['algorithm'] if ok else '',date=c.get('fetched_at','')))
    if len(scores)%100==0:print(len(scores),flush=True)
table('ocr.csv',scores)
(T/'ocr.json.gz').write_bytes(gzip.compress(json.dumps(predictions,ensure_ascii=False).encode(),mtime=0))
print(Counter(r['algorithm'] for r in scores),sum(r['edits'] for r in scores),sum(r['length'] for r in scores))
