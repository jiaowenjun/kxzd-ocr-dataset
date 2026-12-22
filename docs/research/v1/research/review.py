"""Typeset the Chinese review with embedded TrueType Chinese fonts on macOS."""
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as hc
from pathlib import Path
from PIL import Image
import re,sys
FONT='/System/Library/Fonts/'
for nm,file,i in [('Song','Supplemental/Songti.ttc',6),('HB','STHeiti Medium.ttc',1),('HR','STHeiti Light.ttc',1),('EN','Supplemental/Arial.ttf',0),('EB','Supplemental/Arial Bold.ttf',0)]:
 fm.registerFont(TTFont(nm,FONT+file,subfontIndex=i))
W,H=A4;X=49;L=W-2*X
N='#172F40';T='#006760';R='#9E4526';G='#455C67';D='#20323B'
c=canvas.Canvas('../KXZD-literature-review-zh.pdf',pagesize=A4,initialFontName='HR')
c.setTitle('从识字到复原一页书 | 古籍 OCR 数据集研究进展与武英殿本的定位');c.setAuthor('Jiao Wenjun')
def write(x,y,t,face='Song',sz=11,color=D,right=False):
 c.setFillColor(hc(color));c.setFont(face,sz);(c.drawRightString if right else c.drawString)(x,H-y,t)
def line(x,y,x2,y2,cl='#CBD6D8',w=.65):
 c.setLineWidth(w);c.setStrokeColor(hc(cl));c.line(x,H-y,x2,H-y2)
def wrap(t,font,sz,w):
 tokens=re.findall(r"[a-zA-Z0-9]+(?:[.,/\-][a-zA-Z0-9]+)*%?|\[[0-9, ]+\]|.",t)
 result=[];row=''
 for z in tokens:
  if fm.stringWidth(row+z,font,sz)>w and row:
   if z in '。？！，、”）】》；.' and len(row)>1:
    result.append(row[:-1].rstrip());row=row[-1]+z
   elif row[-1] in '（“《【':
    result.append(row[:-1].rstrip());row=row[-1]+z
   else:result.append(row.rstrip());row=z.lstrip()
  else:row+=z
 if row:result.append(row.rstrip())
 return result
def header(i,h,title):
 write(X,36,'古籍 OCR 数据集研究综述','HB',10,T)
 write(W-X,36,'KXZD    /    '+h,'HR',9.4,G,True);line(X,47,W-X,47,N,1.1)
 write(X,89,title,'HB',25 if i==1 else 22.5,N)
 line(X,H-47,W-X,H-47)
 write(X,H-28,'Jiao Wenjun     /     2026.12.19','EN',9,G)
 write(W-X,H-28,f'{i:02d}    /    06','EB',9.4,T,True)
 c.bookmarkPage('p'+str(i));c.addOutlineEntry(title,'p'+str(i))
def table(y,rows,widths):
 for k,row in enumerate(rows):
  parts=[wrap(s,'HB' if k==0 else 'HR',10.2,w-13) for w,s in zip(widths,row)]
  ht=max(map(len,parts))*14+12
  if k==0 or k%2==0:
   c.setFillColor(hc(N if k==0 else '#EFF4F4'));c.rect(X,H-y-ht,L,ht,fill=1,stroke=0)
  x=X
  for w,p in zip(widths,parts):
   for h,t in enumerate(p):write(x+6,y+16+14*h,t,'HB' if k==0 else 'HR',10.2,'#FFFFFF' if not k else T if x==X else D)
   x+=w
  y+=ht
 line(X,y,W-X,y,T,.9)
 return y+9
doc=Path('review.md').read_text()
for i,src in enumerate(doc.split('\n---\n'),1):
 rows=[s.strip() for s in src.splitlines() if s.strip()]
 header(i,next(s[2:]for s in rows if s.startswith('@ ')),rows[0][2:])
 y=101;fsize=[0,12.2,12,11.95,11.9,11.9][i];lh=[0,21.5,20.5,20.3,20.5,20.3][i]
 for k,s in enumerate(rows):
  if s.startswith('## '):y+=17;write(X,y,s[3:],'HR',14,T);y+=15
  elif s.startswith(('@','# ')):continue
  elif s.startswith('### '):y+=21;write(X,y,s[4:],'HB',13.2,T);y+=4
  elif s.startswith('!'):
   f=Path('../paper/figures')/s[2:];im=Image.open(f);wi=L if i==1 else L*.98;h=wi*im.height/im.width;y+=10
   c.drawImage(str(f),X+(L-wi)/2,H-y-h,wi,h);y+=h+1
  elif s.startswith('|'):
   if rows[k-1].startswith('|'):continue
   trows=[]
   for z in rows[k:]:
    if not z.startswith('|'):break
    trows.append([a.strip() for a in z.strip('|').split('|')])
   w={2:(119,159),3:(94,141),5:(92,199)}[i]
   y=table(y+7,trows,[*w,L-sum(w)])
  else:
   small=s.startswith('~ ');fs,leading,font,color=(9.35,14,'HR',G) if small else (fsize,lh,'Song',D)
   for r in wrap(s[2:]if small else s,font,fs,L):
    y+=leading;write(X,y,r,font,fs,color)
   y+=8 if i==1 else 8
 print(i,y);c.showPage()
header(6,'文献与资料','参考文献与数据来源')
write(X,114,'点击条目可打开论文或作者资料。序号与英文稿一致，预印本采用本次查阅版本。','HR',10.5,G)
refs=[]
for a in Path('../paper/references.tex').read_text().splitlines():
 if not a.startswith('\\bibitem'):continue
 name,a=a.split('} ',1);name=name.split('{')[-1]
 doi=re.search(r'\\doi\{(.*?)\}',a);url=re.search(r'\\(?:href|url)\{(.*?)\}',a);arx=re.search(r'\\arx\{(.*?)\}',a)
 address=('https://doi.org/'+doi[1] if doi else 'https://arxiv.org/abs/'+arx[1] if arx else url[1])
 if name=='mega':address='https://github.com/SCUT-DLVCLab/MegaHan97K'
 text=re.split(r'\\(?:doi|href|arx|url)\{',a)[0].replace('\\emph{','').replace('}','').replace('--','-').strip()
 refs.append((text,address))
y=132
for k,(t,url) in enumerate(refs,1):
 p=wrap(t,'EN',9.65,L-33)
 write(X,y+10,'[%d]'%k,'EB',9.5,T)
 for h,r in enumerate(p):write(X+28,y+10+h*12,r,'EN',9.65,D)
 c.linkURL(url,(X,H-y-12*len(p),W-X,H-y+2),relative=0,thickness=0)
 y+=len(p)*12+8
print('refs',y);c.showPage();c.save()
