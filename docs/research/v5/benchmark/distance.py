def edits(a,b):
    if not a:return len(b)
    eq={}
    for i,c in enumerate(a):eq[c]=eq.get(c,0)|(1<<i)
    top=1<<(len(a)-1)
    score=len(a)
    p,n=-1,0
    for c in b:
        e=eq.get(c,0)
        x=e|n
        z=(((e&p)+p)^p)|e
        h=n|~(z|p)
        l=p&z
        score+=bool(h&top)-bool(l&top)
        h=(h<<1)|1
        p=(l<<1)|~(x|h)
        n=h&x
    return score
