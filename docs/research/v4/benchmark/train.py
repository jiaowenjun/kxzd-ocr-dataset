"""Train one seed. Only training/validation labels and anonymous image patches are supplied."""
import json,sys,time,numpy as np,torch
from torch import nn
from torch.nn import functional as F
seed=int(sys.argv[1])
torch.manual_seed(seed)
torch.backends.cudnn.benchmark=False
torch.backends.cudnn.deterministic=True
device='cuda'
f=np.load('tiles.npz')
x=torch.from_numpy(f['x']).to(device).reshape(-1,1,32,32)
y=torch.from_numpy(f['y']).to(device).reshape(-1,3).long()
split=np.repeat(f['which'],x.shape[0]//len(f['which']))
train,val,test=[torch.tensor(np.where(split==s)[0],device=device) for s in ['train','val','test']]
assert y[test,:2].sum()==0
class Net(nn.Module):
    def __init__(self):
        super().__init__()
        layers=[]
        k=1
        for ch in [24,48,80]:
            layers.extend([nn.Conv2d(k,ch,3,padding=1,bias=False),nn.BatchNorm2d(ch),nn.ReLU(),nn.MaxPool2d(2)])
            k=ch
        self.conv=nn.Sequential(*layers,nn.Flatten(),nn.Linear(80*16,192),nn.BatchNorm1d(192),nn.ReLU(),nn.Dropout(.15))
        self.out=nn.Linear(195,1031)
    def forward(self,idx):
        a=self.conv(1-x[idx].float()/255)
        return self.out(torch.cat([a,F.one_hot(y[idx,2],3).float()],1))
net=Net().to(device)
opt=torch.optim.AdamW(net.parameters(),lr=.002)
epochs=12
scheduler=torch.optim.lr_scheduler.CosineAnnealingLR(opt,epochs)
w=torch.tensor([1,2,1,2,2,4.],device=device)
cw=torch.ones(1025,device=device)
cw[0]=.16
@torch.no_grad()
def infer(idx):
    net.eval()
    a=torch.cat([net(j) for j in idx.split(1024)])
    return a[:,:6].softmax(1),a[:,6:].argmax(1)
best=-1
log=[]
for e in range(epochs):
    now=time.time()
    net.train()
    for j in train[torch.randperm(len(train),device=device)].split(512):
        z=net(j)
        m=y[j,0]>1
        loss=F.cross_entropy(z[:,:6],y[j,0],weight=w)+F.cross_entropy(z[m,6:],y[j[m],1],weight=cw)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    scheduler.step()
    a,b=infer(val)
    u=a.argmax(1)
    correct=(u==y[val,0])&(u>1)&(b==y[val,1])&(b>0)
    score=float(2*correct.sum()/((u>1).sum()+(y[val,0]>1).sum()))
    log.append(dict(epoch=e+1,validation=score))
    print(seed,e+1,score,round(time.time()-now,2),flush=True)
    if score>best:
        best=score
        torch.save(net.state_dict(),f'net{seed}.pt')
net.load_state_dict(torch.load(f'net{seed}.pt',weights_only=True))
a,b=infer(test)
np.savez_compressed(f'out{seed}.npz',p=a.cpu().numpy(),c=b.cpu().numpy().astype(np.int16))
with open(f'log{seed}.json','w') as fp:
    json.dump(dict(seed=seed,device=torch.cuda.get_device_name(),torch=torch.__version__,numpy=np.__version__,log=log),fp,indent=2)
