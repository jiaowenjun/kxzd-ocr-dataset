"""Build the article's scan panels from v0.0.1 without local master fonts or images."""
from PIL import Image,ImageFont,ImageDraw
from fontTools.ttLib import TTFont
import gzip,io,json,sys,os
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
root=Path(sys.argv[1])
dest=Path(sys.argv[2]);dest.mkdir(exist_ok=True,parents=True)
md={x['page']:x for x in json.loads((root/'manifest.json').read_text())['pages']}
B='#18354B';T='#006860';R='#B03D1C';G='#465665'
@lru_cache(None)
def page(n):
 e=md[n];d=json.load(gzip.open(root/e['annotation']));im=Image.open(root/e['image']).convert('RGB')
 return d,im,im.width/e['width'],im.height/e['height']
def crop(n,box):
 _,im,s,t=page(n)
 return im.crop(tuple(round(x*(s if i%2==0 else t)) for i,x in enumerate(box)))
def datum(n,i):
 d=page(n)[0];g=d['glyphs'][i];c=next(c for c in d['cells'] if c['id']==g['cell_id'])
 return g,c
@lru_cache(None)
def bank(file):
 with TTFont(file) as ft:
  cmap=set(ft.getBestCmap());buf=io.BytesIO();ft.flavor=None;ft.save(buf)
 return cmap,buf.getvalue()
@lru_cache(None)
def getfont(ch,fam,px):
 patterns={'L':['guji-large-*.woff2','guji-plane*.woff2'],'W':['guji-wuyingdian-plane*.woff2'],'S':['guji-plane*.woff2']}[fam]
 for pat in patterns:
  for file in sorted((root/'fonts').glob(pat)):
   codes,b=bank(file)
   if ord(ch) in codes:return ImageFont.truetype(io.BytesIO(b),px,layout_engine=ImageFont.Layout.BASIC)
 raise ValueError((ch,fam))
def ink(ch,fam,width,height):
 face=getfont(ch,fam,140)
 mask=face.getmask(ch,mode='L')
 a=Image.frombytes('L',mask.size,bytes(mask));a=a.crop(a.getbbox())
 q=min(width/a.width,height/a.height)
 return a.resize((max(1,int(a.width*q)),max(1,int(a.height*q))),Image.Resampling.LANCZOS)
def paint(img,ch,fam,cx,cy,width,height,color='#171814'):
 a=ink(ch,fam,width,height);img.paste(color,(round(cx-a.width/2),round(cy-a.height/2),round(cx-a.width/2)+a.width,round(cy-a.height/2)+a.height),a)
def label(img,x,y,text,size,fill=B,bold=False,anchor='mm'):
 path=os.environ.get('LABEL_BOLD' if bold else 'LABEL_NORMAL','/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf')
 ImageDraw.Draw(img).text((x,y),text,fill,font=ImageFont.truetype(path,size),anchor=anchor)
def grid(n,u=80):
 d=page(n)[0];o=Image.new('RGB',(16*u+2,24*u+2),'#fffefb');dr=ImageDraw.Draw(o)
 for x in range(0,17,2):dr.line((u*x,0,u*x,u*24),'#302b24',3)
 dr.rectangle((0,0,16*u,24*u),outline='#302b24',width=4)
 gs={g['id']:g for g in d['glyphs']}
 for c in d['cells']:
  if c['empty']:continue
  g=gs[c['glyph_id']];x,y,X,Y=[z*u for z in c['grid_bbox']]
  text=g['text'];L=g['size_class']=='large';k=.69 if g['circled'] else .84 if L else .8
  for j,ch in enumerate(text):
   paint(o,ch,'L' if L else 'W',(x+X)/2,y+(Y-y)*(j+.5)/len(text),(X-x)*k,(Y-y)*k/len(text))
 for m in d['marks']:
  x,y,X,Y=[z*u for z in m['grid_bbox']];delta=u*.035
  if m['class']=='circle':dr.ellipse((x+4*delta,y+4*delta,X-4*delta,Y-4*delta),outline='black',width=3)
  else:
   dr.line((x+delta,y,x+delta,Y),'black',3);dr.line((X-delta,y,X-delta,Y),'black',3)
   for side,coord in [('top',y),('bottom',Y)]:
    if side not in m['open_edges']:dr.line((x+delta,coord,X-delta,coord),'black',3)
 return o
def compare():
 n=312;d,im,s,t=page(n);f=d['frame_annotation']['bbox_xyxy'];box=[f[0]-15,f[1]-15,f[2]+15,f[3]+15]
 a=crop(n,box).resize((642,960),Image.Resampling.LANCZOS)
 b=a.copy();dr=ImageDraw.Draw(b)
 def bbox(m):
  x,y,X,Y=m['bbox_xyxy'];return ((x-box[0])*642/(box[2]-box[0]),(y-box[1])*960/(box[3]-box[1]),(X-box[0])*642/(box[2]-box[0]),(Y-box[1])*960/(box[3]-box[1]))
 for c in d['cells']:
  if c['empty']:dr.rectangle(bbox(c),outline='#8150a1',width=3)
  else:dr.rectangle(bbox(c),outline=T if c['grid_bbox'][2]-c['grid_bbox'][0]==1 else '#1D49BC',width=2)
 for m in d['marks']:
  x,y,X,Y=bbox(m)
  dr.line((x,y,x,Y),R,4);dr.line((X,y,X,Y),R,4)
  for side,z in [('top',y),('bottom',Y)]:
   if side not in m['open_edges']:dr.line((x,z,X,z),R,4)
 c=grid(n).resize((630,948),Image.Resampling.LANCZOS)
 out=Image.new('RGB',(1992,1040),'white')
 for i,(txt,img) in enumerate(zip(['(a)  Scanned body','(b)  Projected cells and marks','(c)  Logical reconstruction'],[a,b,c])):
  x=675*i;label(out,x+321,30,txt,36,B,True);out.paste(img,(x+(642-img.width)//2,70+(960-img.height)//2))
 out.save(dest/'page.png')
def details():
 out=Image.new('RGB',(2000,630),'white')
 for j,(n,i,title,bot) in enumerate([(349,48,'Private use','U+E701'),(349,345,'Circled type','U+589E'),(540,171,'Stacked type','3 code points'),(3466,9,'Raised type','2 code points')]):
  g,c=datum(n,i);print(n,i,g['text'],c['grid_bbox'],g['text_span_cp'])
  x=500*j+250;label(out,x,37,title,43,B,True)
  label(out,x,103,f'Page {n}  /  index {i}',35,G)
  if j:ImageDraw.Draw(out).line((x-250,24,x-250,595),'#C4CFD6',3)
  z=crop(n,c['bbox_xyxy']).resize((196,196),Image.Resampling.LANCZOS)
  out.paste(z,(x-211,174));L=len(g['text']);box=Image.new('RGB',(196,196),'#fffcf5')
  for k,ch in enumerate(g['text']):
   mask=ink(ch,'W' if not j else 'L',112 if L>1 else 138,138)
   if L>1:mask=mask.resize((mask.width,round(mask.height/L)),Image.Resampling.LANCZOS)
   X=(196-mask.width)//2;Y=round(98+(k-(L-1)*.5)*140/L-mask.height/2)
   box.paste('#121212',(X,Y,X+mask.width,Y+mask.height),mask)
  if g['circled']:ImageDraw.Draw(box).ellipse((6,6,189,189),outline='black',width=4)
  out.paste(box,(x+15,174));label(out,x,435,bot,42,T,True)
  label(out,x,502,'Grid   ['+', '.join(str(y) for y in c['grid_bbox'])+']',35,G)
  label(out,x,563,'Span   ['+', '.join(str(y) for y in g['text_span_cp'])+')',35,G)
 out.save(dest/'examples.png')
if __name__=='__main__':compare();details()

def distribution():
 from reportlab.pdfgen import canvas
 from reportlab.lib.colors import HexColor as hc
 from reportlab.pdfbase import pdfmetrics
 from reportlab.pdfbase.ttfonts import TTFont as Face
 for name,filename in [('Reg','Arial'),('Bd','Arial Bold')]:
  pdfmetrics.registerFont(Face(name,os.environ.get('LABEL_BOLD' if name=='Bd' else 'LABEL_NORMAL','/System/Library/Fonts/Supplemental/'+filename+'.ttf')))
 c=canvas.Canvas(str(dest/'frequency.pdf'),pagesize=(454,143),initialFontName="Reg");c.setTitle('Code point frequency in KXZD')
 def txt(x,y,a,size=10,align=0,b=False,col=B):
  c.setFont('Bd' if b else 'Reg',size);c.setFillColor(hc(col));[c.drawString,c.drawCentredString,c.drawRightString][align](x,y,a)
 txt(0,130,'Occurrences',10,0,True);txt(90,130,'Share of 48,958 types',10,0,True);txt(280,130,'Share of 2,247,098 tokens',10,0,True)
 F=json.loads(Path('audit.json').read_text())['frequency_bins']
 for i,(tag,(_,__,a,b)) in enumerate(zip(['1','2-5','6-20','21-100','101-1,000','Over 1,000'],F)):
  y=109-i*20.5;txt(0,y,tag)
  for j,(n,color) in enumerate([(a/48958,T),(b/2247098,R)]):
   X=90+j*190;c.setFillColor(hc('#EDF1F3'));c.rect(X,y-1,126,9,fill=1,stroke=0)
   c.setFillColor(hc(color));c.rect(X,y-1,n*180,9,fill=1,stroke=0)
   txt(X+166,y,f'{n*100:.2f}%',9,2,True,color)
 c.save()
def pathway():
 n=312;d=page(n)[0]
 m=[m for m in d['marks'] if m['source_overlay_id']=='o10'];out=Image.new('RGB',(1940,528),'white')
 for j,(part,txt) in enumerate(zip(m,['End of column 5','Start of column 6'])):
  x,y,X,Y=part['bbox_xyxy']
  x1=12+535*j;h=Y-y
  q=crop(n,(x-130,y-30,X+130,Y+30));w=int(q.width*382/q.height)
  if w>480:w=480
  H=round(w*q.height/q.width);q=q.resize((w,H),Image.Resampling.LANCZOS)
  left=x1+(490-w)//2;top=288-H//2
  out.paste(q,(left,top))
  label(out,x1+245,32,txt,41,B,True)
  U=round(left+130*w/(260+X-x));V=round(top+30*H/(h+60));W=left+w-(U-left);Z=top+H-(V-top)
  dr=ImageDraw.Draw(out);dr.line((U,V,U,Z),R,6);dr.line((W,V,W,Z),R,6)
  b=Z if j else V;dr.line((U,b,W,b),R,6)
  label(out,x1+245,503,['Indices 93-95','Indices 96-97'][j],36,G)
 label(out,1510,32,'One title group',41,B,True)
 label(out,1506,132,'Page 312    /    overlay o10',39,T,True)
 labels=[]
 for k in range(5):
  g,_=datum(n,93+k);cx=1198+k*155
  paint(out,g['text'],'W',cx,267,126,126)
  label(out,cx,388,str(93+k),38,G)
 ImageDraw.Draw(out).line((1135,439,1570,439),R,8);ImageDraw.Draw(out).line((1604,439,1880,439),T,8)
 out.save(dest/'title.png')
if __name__=='__main__':distribution();pathway()
