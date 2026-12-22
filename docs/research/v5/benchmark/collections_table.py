from common import *
raw=rows('profiles.csv')
panel=rows('split.csv')
records=[]
for coll in dict.fromkeys(r['collection'] for r in raw):
    subset=[r for r in raw if r['collection']==coll]
    rec=dict(collection=coll,pages=len(subset))
    for k in ['cells','large','group','circle','scalar','frame']:
        rec[k]=sum(int(r[k]) for r in subset)
    rec['small']=rec['cells']-rec['large']
    records.append(rec)
table('collections.csv',records)
for folder in ('paper','paper-zh'):
    zh=folder=='paper-zh'
    titles=['分集','半叶','大字','小字','框组','圈记','正文标量','人工边线'] if zh else ['Collection','Pages','Large','Small','Groups','Circles','Scalars','Ruled*']
    out=[r'\begin{center}\small\setlength{\tabcolsep}{5pt}',r'\begin{tabular}{@{}lrrrrrrr@{}}\toprule',' & '.join(titles)+r'\\\midrule']
    for d in records:
        out.append(d['collection']+' & '+' & '.join(f'{d[k]:,}' for k in ['pages','large','small','group','circle','scalar','frame'])+r'\\')
    out+=[r'\bottomrule\end{tabular}\end{center}']
    (R.parent/folder/'collections.tex').write_text('\n'.join(out)+'\n')
