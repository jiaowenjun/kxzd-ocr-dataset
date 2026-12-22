from common import *
import numpy as np,cv2 as cv
from PIL import Image,ImageFont,ImageDraw
from fontTools.ttLib import TTFont
from functools import lru_cache
from io import BytesIO
cv.setNumThreads(1)
@lru_cache(None)
def font(f):
    path=ROOT/'fonts'/f
    raw=path.read_bytes()
    return ImageFont.truetype(BytesIO(raw),92),TTFont(BytesIO(raw)).getBestCmap()
def crop(im):
    m=cv.threshold(np.asarray(im),0,255,cv.THRESH_BINARY_INV+cv.THRESH_OTSU)[1]
    x,y,w,h=cv.boundingRect(m)
    if w*h==0:return np.zeros((64,64),dtype=np.uint8)
    return cv.resize(m[y:y+h,x:x+w],(64,64),interpolation=cv.INTER_AREA)
def paint(f,c):
    im=Image.new('L',(152,152),255)
    ImageDraw.Draw(im).text((76,76),c,fill=0,font=f,anchor='mm')
    return crop(im)
def dice(a,b):
    a,b=a>127,b>127
    return 2*int((a&b).sum())/max(1,int(a.sum()+b.sum()))
if __name__=='__main__':
    a,m=font('guji-plane0.ttf')
    b,n=font('guji-wuyingdian-plane0.ttf')
    data=[]
    examples=[]
    for r in rows('split.csv'):
        if r['split']!='test' or r['panel']!='1':continue
        im=Image.open(BytesIO(scan(r))).convert('L')
        pool=[(j,t,box) for j,(g,t,y,box) in enumerate(reference(label(r))) if y==2 and len(t)==1 and g[2]-g[0]==1 and 0x4e00<=ord(t)<=0x9fff and ord(t) in m and ord(t) in n]
        for j,t,box in sorted(pool,key=lambda v:key(r['page']+'-'+str(v[0])))[:10]:
            s=im.crop(tuple(map(round,box)))
            x=crop(s)
            u,v=paint(a,t),paint(b,t)
            data.append(dict(page=r['page'],index=j,text=t,base=dice(x,u),edition=dice(x,v)))
            if len(examples)<5:examples.append([x,u,v])
    table('fonts.csv',data)
    band=Image.new('L',(5*120,3*120),255)
    for i,row in enumerate(examples):
        for j,p in enumerate(row):band.paste(Image.fromarray(255-p).resize((100,100)),(10+i*120,10+j*120))
    band.save(R/'font-band.png')
    print(len(data),len(set(r['page'] for r in data)),np.mean([r['base'] for r in data]),np.mean([r['edition'] for r in data]))
