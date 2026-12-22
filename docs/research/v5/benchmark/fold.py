from common import *
from distance import edits
import numpy as np,cv2 as cv,onnxruntime as ort
cv.setNumThreads(1)
model=Path(os.environ['GUJI'])/'var/scratch/PP-OCRv6_medium_rec.onnx'
opts=ort.SessionOptions()
opts.intra_op_num_threads=2
opts.inter_op_num_threads=1
ortc=ort.InferenceSession(str(model),sess_options=opts,providers=['CPUExecutionProvider'])
cs=['']+ortc.get_modelmeta().custom_metadata_map['character'].split('\n')+[' ']
print(sha(model.read_bytes()),len(cs),flush=True)
out=[]
for r in rows('split.csv'):
    if r['panel']!='1' or r['split']!='test':continue
    d=label(r)
    ref=''.join((d['layout_detection']['fish_tail_column']['source_register'] or '').strip('{}').split())
    if not ref:continue
    a,b,c,e=map(round,next(o['bbox_xyxy'] for o in d['columns'] if o['class']=='fish-tail-column'))
    im=cv.imdecode(np.frombuffer(scan(r),np.uint8),1)
    strip=im[max(0,b):e,max(0,a):c]
    w=max(1,min(3200,round(48*strip.shape[0]/strip.shape[1])))
    arr=np.zeros((1,3,48,max(w,320)),np.float32)
    arr[0,:,:,:w]=cv.resize(cv.rotate(strip,cv.ROTATE_90_COUNTERCLOCKWISE),(w,48)).transpose(2,0,1)/127.5-1
    ids=ortc.run(None,{'x':arr})[0][0].argmax(-1)
    pred=''.join(cs[k] for i,k in enumerate(ids) if k and (not i or k!=ids[i-1]))
    h=''.join(pred.split())
    out.append(dict(page=r['page'],length=len(ref),predicted=len(h),edits=edits(ref,h),hyp=h))
    if len(out)%10==0:print(len(out),flush=True)
table('fold.csv',out)
print(len(out),sum(z['length'] for z in out),sum(z['edits'] for z in out))
