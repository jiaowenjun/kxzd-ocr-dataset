from common import *
from PIL import Image,ImageFont,ImageDraw
from io import BytesIO
from functools import lru_cache
INK='#17384c'
TEAL='#00796e'
RUST='#ad512f'
@lru_cache(None)
def face(n):return ImageFont.truetype('/System/Library/Fonts/Supplemental/Songti.ttc',n)
def graph(zh,path):
    im=Image.new('RGB',(1800,445),'white')
    d=ImageDraw.Draw(im)
    def box(x,y,w,msg,sec,col=INK):
        d.rounded_rectangle((x,y,x+w,y+108),17,fill='#f2f6f6',outline=col,width=3)
        d.text((x+w/2,y+32),msg,font=face(35),anchor='mm',fill=col)
        d.text((x+w/2,y+78),sec,font=face(28),anchor='mm',fill=col)
    def arrow(x,y,p,q):
        d.line((x,y,p,q),fill=TEAL,width=4)
        if y==q:d.polygon([(p,q),(p-16,q-10),(p-16,q+10)],fill=TEAL)
        else:d.polygon([(p,q),(p-10,q-16),(p+10,q-16)],fill=TEAL)
    def t(a,b):return a if zh else b
    for x,w,a,b in [(4,276,t('半叶','Half-leaf'),t('页号与扫描图','ID + scan')),(333,276,t('正文内框','Body frame'),t('原图像素','Scan pixels')),(662,318,t('大列与行段','Columns / runs'),t('大字与双行小字','Large / paired small')),(1033,321,t('字格','Cell'),t('网格与像素框','Grid + pixel box')),(1407,387,t('字形实例','Occurrence'),t('1 至多个标量','One or more scalars'))]:
        box(x,15,w,a,b)
        if x>4:arrow(x-51,69,x-5,69)
    arrow(142,124,142,309)
    box(4,311,468,t('版心与叶码','Fold and leaf number'),t('独立转写通道','Separate transcription'),TEAL)
    arrow(1193,124,1193,309)
    box(1015,311,348,t('显式空格','Explicit blank'),t('无字形实例','No occurrence'),RUST)
    arrow(1600,124,1600,309)
    box(1407,311,387,t('正文读序','Body order'),t('正文标量区间','Body scalar span'),TEAL)
    d.line((1470,124,1470,208,730,208),fill=TEAL,width=4)
    arrow(730,208,730,309)
    box(516,311,455,t('圈与框组','Circles and groups'),t('组含一个或多个框片','One or more fragments'),TEAL)
    im.save(path/'ontology.png')
def hist(zh,path):
    a=load(R/'audit.json')
    im=Image.new('RGB',(1800,425),'white')
    d=ImageDraw.Draw(im)
    for i,(x,y) in enumerate(a['tail']):
        for j,num in enumerate((x,y)):
            xx=32+900*j
            yy=90+80*i
            w=round(num/max(v[j] for v in a['tail'])*520)
            d.text((xx+97,yy+22),['1','2–5','6–10','>10'][i],font=face(34),anchor='rm',fill=INK)
            d.rectangle((xx+127,yy,xx+127+w,yy+44),fill=(TEAL,RUST)[j])
            d.text((xx+149+w,yy+21),format(num,','),font=face(32),anchor='lm',fill=INK)
    for j,v in enumerate(['不同码位','标量字次'] if zh else ['Distinct scalars','Scalar occurrences']):
        d.text((32+j*900,15),v,font=face(40),fill=INK)
    im.save(path/'tail.png')
def compare(zh,path):
    ref=load(R/'example-reference.json')
    pred=load(R/'example-prediction.json')
    row=next(r for r in rows('split.csv') if r['page']==ref['page'])
    img=Image.open(BytesIO(scan(row))).convert('RGB')
    box=ref['frame']
    x,y,z,w=box
    width=608
    ratio=width/(z-x)
    height=round((w-y)*ratio)
    @lru_cache(None)
    def font(f,n):return ImageFont.truetype(BytesIO(files[f]),n)
    files={i:(ROOT/'fonts'/f'guji-wuyingdian-plane{i}.ttf').read_bytes() for i in ('0','2','f')}
    im=Image.new('RGB',(4*width+90,height+98),'white')
    d=ImageDraw.Draw(im)
    im.paste(img.crop(tuple(map(round,box))).resize((width,height)),(0,80))
    for j,txt in enumerate(['原图正文','标注重排','扫描图预测','逐格差异'] if zh else ['Scan','Reference','Prediction','Cell errors']):
        offset=(width+30)*j
        d.text((offset+width//2,33),txt,font=face(43),fill=INK,anchor='mm')
        if j==0:continue
        canvas=Image.new('RGB',(width,height),'#faf9f3')
        dr=ImageDraw.Draw(canvas)
        def xy(b):
            a,c,e,f=b
            return (round((a-x)*ratio),round((c-y)*ratio),round((e-x)*ratio),round((f-y)*ratio))
        def obj(a):return {tuple(g):(t,k,b) for g,t,k,b in a['objects'] if k>1}
        if j==3:
            A,B=obj(ref),obj(pred)
            for g,(t,k,b) in A.items():
                color=('#dce9e5' if B[g][0]==t else '#eaac50') if g in B else '#bd5138'
                dr.rectangle(xy(b),fill=color,outline='white')
            for g,(t,k,b) in B.items():
                if g not in A:dr.rectangle(xy(b),outline='#1658a2',width=3)
        else:
            source=ref if j==1 else pred
            prev=None
            for g,t,k,b in source['objects']:
                a,c,e,f=xy(b)
                if k==1:continue
                n=int(.84*min(e-a,f-c)/max(len(t),1))
                if k==5:dr.ellipse((a+2,c+2,e-2,f-2),outline=INK,width=2)
                for h,ch in enumerate(t):
                    ff=face(n) if ch=='□' else font('0' if ord(ch)<65536 else 'f' if ord(ch)>0xeffff else '2',n)
                    dr.text(((a+e)//2,(c+f)//2+(h-(len(t)-1)/2)*n),ch,font=ff,fill=INK,anchor='mm')
                if k in (3,4):
                    dr.line((a,c,a,f),TEAL,2)
                    dr.line((e,c,e,f),TEAL,2)
                    if k==3:dr.line((a,c,e,c),TEAL,2)
                if prev and k!=4:dr.line(prev,TEAL,2)
                prev=(a,f,e,f) if k in (3,4) else None
            if prev:dr.line(prev,TEAL,2)
        im.paste(canvas,(offset,80))
    im.save(path/'comparison.png')
if __name__=='__main__':
    import sys
    for zh in (False,True):
        path=R.parent/('paper-zh' if zh else 'paper')/'figures'
        for name in sys.argv[1:]:globals()[name](zh,path)
