"""Generate fictional civilian sketch-photo test fixtures; not an OCR dataset."""
from pathlib import Path
import math,random,json,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
ROOT=Path(__file__).parent
FONT='/usr/share/fonts/truetype/artifacts/caveat/Caveat_700Bold.ttf'
rng=random.Random(301)
im=Image.new('RGB',(960,760),(247,243,231));d=ImageDraw.Draw(im);font=ImageFont.truetype(FONT,35)
ink=(30,48,75)
def stroke(a,b,width=3):
    xs=np.linspace(a[0],b[0],max(3,int(math.dist(a,b)/12)));ys=np.linspace(a[1],b[1],len(xs))
    pts=[(x+(rng.random()-.5)*2,y+(rng.random()-.5)*2) for x,y in zip(xs,ys)]
    d.line(pts,fill=ink,width=width)
def arrow(a,b):
    stroke(a,b,2); dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);ux,uy=dx/m,dy/m
    for v in((-ux+.4*uy,-uy-.4*ux),(-ux-.4*uy,-uy+.4*ux)):stroke(b,(b[0]+13*v[0],b[1]+13*v[1]),2)
def dim(a,b):
    arrow(a,b);arrow(b,a)
ev={}
def label(key,text,xy):
    d.text(xy,text,font=font,fill=ink)
    b=d.textbbox(xy,text,font=font);ev[key]=(text,[b[0]-4,b[1]-4,b[2]+4,b[3]+4])
# deliberately non-proportional sketch (pixel aspect != nominal)
a,b,c,e=(195,200),(725,205),(720,490),(193,497)
for x,y in zip((a,b,c,e),(b,c,e,a)):stroke(x,y)
circle=(395,351);rr=39
pts=[(circle[0]+(rr+rng.uniform(-1.3,1.3))*math.cos(i*math.tau/100),circle[1]+(rr+rng.uniform(-1.3,1.3))*math.sin(i*math.tau/100)) for i in range(101)]
d.line(pts,fill=ink,width=3)
for p,q in [((345,351),(445,351)),((395,301),(395,401))]:stroke(p,q,1)
for p,q in [((195,200),(195,145)),((725,205),(725,145)),((195,200),(145,200)),((193,497),(145,497)),((395,351),(395,525)),((193,497),(193,525)),((395,351),(765,351)),((720,490),(765,490))]:stroke(p,q,2)
dim((195,155),(725,155));dim((150,200),(150,497));dim((193,520),(395,520));dim((760,351),(760,490))
arrow((545,310),(420,327))
label('length','80',(437,111));label('width','50',(91,327));label('x','30',(277,526));label('y','22',(778,399));label('diameter','Ø12',(530,267))
label('notes','пластина; вид сверху; мм',(190,30))
label('thickness','s=8',(160,600));label('through','1 отв. сквозное',(285,600))
label('datum','X справа от левого края, Y вверх от нижнего',(114,663))
label('edge','прямые края, без фасок; 1 отверстие',(180,708))
# homography output points; known to fixture generator for crop coordinates ONLY
src=np.array([[0,0],[960,0],[960,760],[0,760]],float)
variants={'flat':(src,(960,760)),'skew':(np.array([[70,48],[1000,100],[920,842],[40,770]],float),(1080,900))}
def homography(src,dst):
 A=[];B=[]
 for (x,y),(u,v) in zip(src,dst):
  A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]);B.extend([u,v])
 return np.append(np.linalg.solve(A,B),1).reshape(3,3)
for name,(corners,sz) in variants.items():
 H=homography(src,corners);inv=np.linalg.inv(H);inv/=inv[-1,-1]
 photo=im.transform(sz,Image.Transform.PERSPECTIVE,tuple(inv.ravel()[:8]),resample=Image.Resampling.BICUBIC,fillcolor=(130,128,125))
 if name=='skew':photo=photo.filter(ImageFilter.GaussianBlur(.35))
 path=ROOT/'fixtures'/f'{name}.jpg';photo.save(path,quality=91)
 notes=[]
 vals={'length':'80','width':'50','thickness':'8','diameter':'12','x':'30','y':'22'}
 for key,(txt,box) in ev.items():
  x0,y0,x1,y1=box;points=np.array([[x0,y0,1],[x1,y0,1],[x1,y1,1],[x0,y1,1]],float).T;z=H@points;z=z[:2]/z[2]
  crop=[max(0,int(np.floor(z[0].min()))),max(0,int(np.floor(z[1].min()))),min(sz[0],int(np.ceil(z[0].max()))),min(sz[1],int(np.ceil(z[1].max())))]
  notes.append({'field':key,'raw_text':txt,'nominal_mm':vals.get(key),'pixel_box':crop,'source':'synthetic_manual_transcription','state':'explicit_read'})
 item={'image_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'image_size_px':list(sz),'mode':'synthetic_test_only','observations':notes}
 (ROOT/'fixtures'/f'{name}.json').write_text(json.dumps(item,ensure_ascii=False,indent=2)+'\n')
