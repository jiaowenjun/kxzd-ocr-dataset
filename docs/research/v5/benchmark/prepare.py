from common import *
import cv2 as cv,numpy as np
from concurrent.futures import ThreadPoolExecutor
cv.setNumThreads(1)
def project(img):
    h,w=img.shape
    _,m=cv.threshold(cv.GaussianBlur(img,(3,3),0),0,1,cv.THRESH_BINARY_INV+cv.THRESH_OTSU)
    def projection(v,k):
        return np.convolve(v,np.ones(k)/k,'same')
    sy=projection(m[:,w//6:5*w//6].mean(1),9)
    def peak(v,a,b):
        l=int(a*len(v))
        return l+int(v[l:int(b*len(v))].argmax())
    top=peak(sy,.12,.31)
    bot=peak(sy,.79,.96)
    sx=projection(m[top+25:bot-25].mean(0),12)
    # Fit nine vertical rules jointly. Other ink also contributes.
    z=np.arange(9)
    left=np.arange(int(.012*w),int(.247*w),3)
    pitch=np.arange(.074*w,.117*w,1)
    xx=np.rint(left[:,None,None]+pitch[None,:,None]*z).astype(int)
    vals=sx[xx.clip(0,w-1)].sum(2)
    vals[(xx[:,:,-1]>=w)|(xx[:,:,-1]<.76*w)]=-1
    i,j=np.unravel_index(np.argmax(vals),vals.shape)
    l,r=xx[i,j,0],xx[i,j,-1]
    return list(map(int,[l,top,r,bot]))
def iou(a,b):
    x,y,u,v=a
    p,q,r,s=b
    inter=max(0,min(u,r)-max(x,p))*max(0,min(v,s)-max(y,q))
    return inter/((u-x)*(v-y)+(r-p)*(s-q)-inter)
def process(r):
    img=cv.imdecode(np.frombuffer(scan(r),np.uint8),0)
    box=project(img)
    d=label(r)
    gt=d['frame_annotation']['bbox_xyxy']
    record=dict(page=r['page'],human=r['human'],split=r['split'],box=' '.join(map(str,box)),iou=iou(box,gt),mae=float(np.mean(np.abs(np.subtract(box,gt)))))
    if r['panel']=='0':return record,None
    x,y,u,v=box
    tile=cv.resize(img[y:v,x:u],(512,768),interpolation=cv.INTER_AREA)
    tile=np.pad(tile,16,constant_values=255)
    arr=[]
    for a,b,c,e in GRID:
        m=int(16*(a+c))+16
        n=int(16*(b+e))+16
        t=20 if c-a==1 else 40
        arr.append(cv.resize(tile[n-t:n+t,m-t:m+t],(32,32),interpolation=cv.INTER_AREA))
    return record,np.array(arr)
def main():
    data=rows('split.csv')
    jobs=[r for r in data if r['panel']=='1']+[r for r in data if r['panel']=='0' and r['human']=='1']
    frames=[]
    freq=Counter()
    for r in jobs:
        if r['split']=='train' and r['panel']=='1':
            freq.update(g['text'] for g in label(r)['glyphs'])
    vocab={t:i+1 for i,(t,_) in enumerate(freq.most_common(1024))}
    dump('vocab.json',vocab)
    x=np.empty((608,len(GRID),32,32),np.uint8)
    y=np.zeros((608,len(GRID),3),np.int16)
    y[:,:,2]=np.array([0 if c-a==1 and int(a)==a else 1 if c-a==1 else 2 for a,b,c,e in GRID])
    which=[]
    with ThreadPoolExecutor(4) as pool:
        for i,(rec,img) in enumerate(pool.map(process,jobs)):
            frames.append(rec)
            if i%30==0:print(i,rec,flush=True)
            if img is None:continue
            r=jobs[i]
            which.append(r['split'])
            x[i]=img
            if r['split']=='test':continue
            mapping={tuple(b):(s,vocab.get(t,0)) for b,t,s,_ in reference(label(r))}
            y[i,:,:2]=np.array([mapping.get(b,(0,0)) for b in GRID])
    assert len(which)==608
    table('frames.csv',frames)
    np.savez(T/'tiles.npz',x=x,y=y,which=which)
    print('tiles',sha((T/'tiles.npz').read_bytes()),np.unique(y[:,:,0],return_counts=True))
if __name__=='__main__':main()
