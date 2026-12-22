from common import *
from statistics import mean
import random,gzip
from distance import edits
random.seed(1729)
def cer(a):
    e=[int(r['edits']) for r in a]
    b=[int(r['length']) for r in a]
    values=[]
    for _ in range(2000):
        ix=random.choices(range(len(a)),k=len(a))
        values.append(sum(e[i] for i in ix)/sum(b[i] for i in ix))
    values.sort()
    return [len(a),sum(e),sum(b),sum(e)/sum(b),values[49],values[1949]]
fr=rows('frames.csv')
test=rows('ocr.csv')
invalid=[]
pages={r['page']:r for r in rows('split.csv')}
for r in test:
    if not r['algorithm']:
        n=r['page']
        item=load(Path(os.environ['GUJI'])/('var/ocr-cache/original/%04d.json'%int(n)))
        assert item['sha256']==pages[n]['hash'] and item['algorithm']==test[2]['algorithm']
        invalid.append(dict(page=n,failed=item['failed'],error=item.get('error','')))
table('rejected.csv',invalid)
report=dict(ocr=cer(test),returned=cer([r for r in test if r['algorithm']]),panel=cer([r for r in test if r['panel']=='1']),fold=cer(rows('fold.csv')),reasons=Counter(r['error'].split(':')[0] for r in invalid))
for k,a in [('human',[r for r in fr if r['human']=='1']),('test',[r for r in fr if r['split']=='test'])]:
    report[k]=[len(a),mean(float(r['iou']) for r in a),mean(float(r['mae']) for r in a)]
report['fonts']=[len(rows('fonts.csv'))]+[mean(float(r[k]) for r in rows('fonts.csv')) for k in ['base','edition']]
for c in ('亥集','補遺'):report[c]=cer([r for r in test if r['collection']==c])
dump('summary.json',report)
print(report)
