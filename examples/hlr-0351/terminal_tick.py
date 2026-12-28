"""Three explicitly addressed legacy cut-terminal corrections. Not generic arrow detector.
Actual §6.5 distance and 2.303 Table1 length/width; old head style belongs to original profile.
"""
from pathlib import Path
import math,fitz,numpy as np
U=72/25.4
# Independently recovered from paired source cut planes and actual projected coordinates.
# Independently source-derived paired original stations, corrections only along their own plane.
S3=math.sqrt(3)
def pair(c,theta,dist):
 e=(math.sin(math.radians(theta)),math.cos(math.radians(theta)))
 return [((*((c[0]+sg*dist*e[0],c[1]+sg*dist*e[1])),sg*e[0],sg*e[1]))for sg in(-1,1)]
b286=pair((100+2*79,140-36*(1-S3/2)),30,19)
c286=pair((100+2*(85.5884572681199+7.5),140-2*(9+15*S3/2)),60,19)
n=(-math.sin(math.radians(35)),math.cos(math.radians(35)))
T=lambda q:(65+2*q[0],335-2*q[1])
b351=[T((84+n[0]*v,38+n[1]*v))for v in(-51,32)]
cc=(89/math.hypot(89,40),-40/math.hypot(89,40));ca=(cc[0],-cc[1])
c351=[T((x,47+(x-10)*(-40/89)))for x in(-2,125)]
ADDRESSES={'0286':[(430,121,0,-1,'А1'),(430,159,0,1,'А1')]+[(*q,'А2')for q in b286]+[(*q,'А3')for q in c286], '0351':[(131,204,0,-1,'А'),(131,343,0,1,'А')]+[(*q,sg*n[0],-sg*n[1],'Б')for sg,q in zip((-1,1),b351)]+[(c351[0][0]-3*ca[0],c351[0][1]-3*ca[1],-ca[0],-ca[1],'В'),(*c351[1],*ca,'В')]}
WIDTH={k:.8 for k in ADDRESSES}
SHIFTS={'0286':[1]*6,'0351':[0,0,0,0,3,0]}
def add(q,u,t):return (q[0]+u[0]*t,q[1]+u[1]*t)
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def xy(x):return (x.x/U,x.y/U)
def draw_tick(s,q,o,old_half,mutation,first=False,*,width=.65,first_vector=None):
 if mutation=='terminal_old' or (mutation=='terminal_old_one' and first):outer=inner=old_half
 elif mutation=='terminal_short':outer,inner=2.5,4.5
 elif mutation=='terminal_wrong_side':outer,inner=5.7,2.5
 elif mutation=='terminal_long':outer,inner=2.5,18.5
 else:outer,inner=2.5,5.7
 a,b=sorted((add(q,o,outer),add(q,o,-inner)));
 if first_vector is not None and dot(sub(a,q),first_vector)<dot(sub(b,q),first_vector):a,b=b,a
 s.line(a,b,width)
def vertices(dr):
 if not (len(dr['items']) in(2,3) and all(t[0]=='l'for t in dr['items'])):return []
 out=[]
 for t in dr['items']:
  for p in t[1:]:
   x=xy(p)
   if not any(math.dist(x,y)<.005 for y in out):out.append(x)
 return out if len(out)==3 else []
def line(dr):return tuple(map(xy,dr['items'][0][1:])) if len(dr['items'])==1 and dr['items'][0][0]=='l' else None
def raster_ink(page,q,o,lo,hi,w):
 n=(-o[1],o[0]);points=[add(add(q,o,a),n,b)for a in(lo,hi)for b in(-w,w)];box=fitz.Rect((min(x for x,y in points)-.1)*U,(min(y for x,y in points)-.1)*U,(max(x for x,y in points)+.1)*U,(max(y for x,y in points)+.1)*U);pix=page.get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);sc=1200/25.4;xx=(pix.x+np.arange(pix.width)+.5)/sc;yy=(pix.y+np.arange(pix.height)+.5)/sc;X=xx[None,:]-q[0];Y=yy[:,None]-q[1];t=X*o[0]+Y*o[1];a=X*n[0]+Y*n[1];mask=(t>=lo)&(t<=hi)&(abs(a)<=w);im=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride));return int(((im<140)&mask).sum()),int(mask.sum())
def audit_pdf(pdf,sid):
 with fitz.open(pdf)as doc:
  assert len(doc)==1;p=doc[0];D=p.get_drawings();rows=[];seen=set()
  for x,y,ox,oy,label in ADDRESSES[sid]:
   q=(x,y);o=(ox,oy);n=(-oy,ox);hh=[];tt=[];ss=[]
   for i,dr in enumerate(D):
    if dr.get('fill')==(0.,0.,0.):
     v=vertices(dr);hits=[z for z in v if math.dist(z,q)<.035]
     if len(hits)==1:hh.append((i,v,hits[0]))
    aa=line(dr)
    if aa and dr.get('color')==(0.,0.,0.):
     a,b=aa;w=(dr.get('width')or 0)/U
     if abs(w-WIDTH[sid])<.008 and abs(dot(sub(a,q),n))<.035 and abs(dot(sub(b,q),n))<.035 and dot(sub(a,q),o)*dot(sub(b,q),o)<0:tt.append((i,a,b,w,dr))
     if .17<=w<=.40 and min(math.dist(a,q),math.dist(b,q))<.035 and abs(dot(sub(a,q),o))<.035 and abs(dot(sub(b,q),o))<.035:ss.append((i,a,b,w))
   assert len(hh)==len(tt)==len(ss)==1,('terminal role uniqueness',sid,q,len(hh),len(tt),len(ss));h,v,tip=hh[0];i,a,b,w,dr=tt[0];j,sa,sb,sw=ss[0];assert not {h,i,j}&seen,'terminal physical path reused';seen|={h,i,j}
   # Source-pinned old direction/contour checks remain in profile. Independent exact new signed end witnesses on actual tip.
   ends=sorted(dot(sub(z,tip),o)for z in(a,b));length=math.dist(a,b);assert 2<=ends[1]<=3 and 8<=length<=20 and ends[1]<abs(ends[0]),('terminal distance/length/side',sid,q,ends,length)
   assert abs(ends[1]-2.5)<.004 and abs(ends[0]+5.7)<.004 and abs(length-8.2)<.004 and .60<=w<=.9,('terminal exact address/width',sid,q,ends,length,w)
   assert dr.get('dashes') in(None,'[] 0')and dr.get('stroke_opacity',1)==1,'terminal not opaque solid'
   ink=raster_ink(p,tip,o,ends[0]+.14,ends[1]-.14,w/2-.06);assert ink[0]==ink[1]>100,('actual terminal ink masked',sid,q,ink)
   rows.append({'section':label,'tip_mm':tip,'outward_vector':o,'actual_signed_endpoints_mm':ends,'actual_length_mm':length,'width_mm':w,'ink1200':ink,'path_indexes':{'tick':i,'head':h,'shaft':j}})
  return rows
