"""Narrow fixed-address planar datum: GOST R 2.308-2023 sec.6.4; not general GDT classifier."""
from pathlib import Path
import math,hashlib,json,tempfile
from collections import Counter
import fitz,numpy as np
U=72/25.4
ADDR={'0063':(407,279,287,(386,478)),'0065':(420,265,273,(344,435.5)),'0084':(511,143,151,(335,535))}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pts(p):return tuple(float(v/U) for v in p)
def near(a,b,t=.055):return math.dist(a,b)<t
def triangle(p,x,y,inverted=False):
 a=((x,y),(x-1.7,y+3.1),(x+1.7,y+3.1)) if inverted else ((x-1.7,y),(x+1.7,y),(x,y+3.1))
 hits=[]
 for d in p.get_drawings():
  if d['type']!='f' or d.get('fill')!=(0.,0.,0.):continue
  vv=[]
  for it in d['items']:
   if it[0]!='l':continue
   for q in it[1:]:
    q=pts(q)
    if not any(near(q,r) for r in vv):vv.append(q)
  if len(vv)==3 and all(any(near(q,r) for r in vv) for q in a):hits.append(d)
 assert len(hits)==1,('addressed planar datum triangle missing/wrong orientation',a)
 return hits[0]
def check(page,case):
 x,y,frame,heavy=ADDR[case]
 tr=triangle(page,x,y)
 def line(a,b,lo,hi):
  for d in page.get_drawings():
   w=(d.get('width') or 0)/U
   if not lo<=w<=hi:continue
   for it in d['items']:
    if it[0]=='l' and (near(pts(it[1]),a) and near(pts(it[2]),b) or near(pts(it[1]),b) and near(pts(it[2]),a)):return True
  return False
 assert line((heavy[0],y),(heavy[1],y),.49,.62),'actual datum contour support missing'
 assert line((x,y+3.1),(x,frame),.17,.32),'original stem must connect apex to frame'

 fr=fitz.Rect(*[v*U for v in (x-4,frame,x+4,frame+7)])
 frames=[d for d in page.get_drawings() if d['type']=='s' and .20<=(d.get('width') or 0)/U<=.32 and any(it[0]=='re' and all(abs(it[1][k]-fr[k])<.055*U for k in range(4)) for it in d['items'])]
 assert len(frames)==1,'fixed datum frame rectangle missing'
 tx=page.get_text(clip=fr).strip();assert tx=='А','fixed datum frame letter missing'
 # Physical ink interior near base, narrow apex and original stem. Reject hidden fill.
 box=fitz.Rect(*[v*U for v in (x-2,y-.5,x+2,frame+.5)])
 z=page.get_pixmap(dpi=600,clip=box,colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(z.samples,dtype=np.uint8).reshape((z.height,z.stride))
 def dark(a,b):
  i,j=round(a*600/25.4)-z.x,round(b*600/25.4)-z.y
  return bool(np.min(im[j-1:j+2,i-1:i+2])<100)
 stations=[(x+u,y+.45) for u in (-1.1,-.55,0,.55,1.1)]+[(x,y+2.6),(x,y+3.6),(x,(y+3.1+frame)/2)]
 assert all(dark(*q) for q in stations),'physical datum triangle/stem masked'
 assert not dark(x+1.1,y+2.65) and not dark(x-1.1,y+2.65),'physical apex orientation wrong or foreign fill'
 return {'case':case,'datum':'А','base_support_mm':[[x-1.7,y],[x+1.7,y]],'apex_mm':[x,y+3.1],'fixed_stem_mm':[[x,y+3.1],[x,frame]],'physical_ink_stations':len(stations),'geometry_ref':'bottom plane Z0','scope':'one addressed planar datum only'}
def compare(old,new,case,out):
 x,y,frame,heavy=ADDR[case];box=(x-2.05,y-.55,x+2.05,y+3.65)
 with fitz.open(str(old)) as od,fitz.open(str(new)) as nd:
  o,p=od[0],nd[0];assert o.rect==p.rect
  triangle(o,x,y,True);r=check(p,case)
  def canon(d):return str({k:repr(v) for k,v in d.items() if k!='seqno'})
  oa,pa=Counter(map(canon,o.get_drawings(extended=True))),Counter(map(canon,p.get_drawings(extended=True)))
  assert sum((oa-pa).values())==sum((pa-oa).values())==1,'one path changed'
  assert [canon(q) for q in o.get_texttrace()]==[canon(q) for q in p.get_texttrace()],'all text unchanged'
  # Physical locality across whole A2, in bounded-memory tile strips.
  results={}
  for dpi in (300,600):
   changed=outside=0;scale=dpi/25.4
   for j in range(0,int(o.rect.height/U)+1,25):
    clip=fitz.Rect(0,j*U,o.rect.width,min(o.rect.height,(j+25)*U))
    if clip.is_empty:continue
    a,b=(q.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False) for q in (o,p))
    assert (a.x,a.y,a.width,a.height)==(b.x,b.y,b.width,b.height)
    d=np.frombuffer(a.samples,dtype=np.uint8).reshape(a.height,a.stride)!=np.frombuffer(b.samples,dtype=np.uint8).reshape(b.height,b.stride)
    changed+=int(d.sum())
    l,t=max(0,math.floor(box[0]*scale)-a.x),max(0,math.floor(box[1]*scale)-a.y);h,k=min(a.width,math.ceil(box[2]*scale)-a.x+1),min(a.height,math.ceil(box[3]*scale)-a.y+1)
    if h>l and k>t:d[t:k,l:h]=False
    outside+=int(d.sum())
   assert changed>0 and outside==0,('nonlocal raster changes',dpi,changed,outside)
   results[str(dpi)]={'changed_pixels':changed,'outside_approved_box':outside}
  out=Path(out);out.mkdir(parents=True,exist_ok=True)
  for label,q in [('before',o),('after',p)]:
   z=q.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-7,y-2,x+7,frame+9)]));z.save(str(out/(case+'-'+label+'.png')))
  return {'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(new),'witness':r,'one_vector_path_changed':True,'all_text_unchanged':True,'approved_box_mm':box,'raster':results}
