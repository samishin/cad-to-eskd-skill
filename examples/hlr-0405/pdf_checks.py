import math
import fitz,numpy as np
import drawing as dr
from sheet_style import U
near=lambda a,b,t=.0004:abs(a-b)<t
class PDF:
 def __init__(self,path,physical=True):
  self.doc=fitz.open(str(path));assert len(self.doc)==1;self.p=self.doc[0];self.physical=physical;self.paths=self.p.get_drawings(extended=True);self.tr=self.p.get_texttrace();self.lines=[];self.n=0;self.ink=0
  from collections import defaultdict
  self.buckets=defaultdict(list)
  from collections import OrderedDict
  self.tiles=OrderedDict()
  for q in self.paths:
   for it in q.get('items',[]):
    if it[0]=='l' and q.get('type') in ('s','fs'):
     a,b=[(v.x/U,v.y/U) for v in it[1:]];w=(q.get('width') or 0)/U;self.lines.append((a,b,w))
     for u,v in ((a,b),(b,a)):self.buckets[(round(u[0]*10),round(u[1]*10))].append((u,v,w))
 def close(self):self.doc.close()
 def has(self,a,b,w):
  x,y=round(a[0]*10),round(a[1]*10)
  return any(abs(v[2]-w)<.015 and max(math.dist(a,v[0]),math.dist(b,v[1]))<.025 for i in (-1,0,1) for j in (-1,0,1) for v in self.buckets.get((x+i,y+j),()))
 def raster(self,x,y,r=.1):
  q=self.p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 def dense(self,a,b):
  if not self.physical:return
  # Same 600dpi sample grid / same 5x5 pixel minimum, cached 1024px tiles
  # padded by three pixels so an intersection spanning tiles is not lost.
  n=max(1,math.ceil(math.dist(a,b)/.5))
  for j in range(n):
   t=(j+.5)/n;x=a[0]+t*(b[0]-a[0]);y=a[1]+t*(b[1]-a[1])
   ix=round(x*600/25.4);iy=round(y*600/25.4);k=(ix//1024,iy//1024)
   if k not in self.tiles:
    box=fitz.Rect(*[v*72/600 for v in (k[0]*1024-3,k[1]*1024-3,(k[0]+1)*1024+3,(k[1]+1)*1024+3)])
    pix=self.p.get_pixmap(dpi=600,clip=box,colorspace=fitz.csGRAY,alpha=False)
    buf=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.stride)[:,:pix.width]
    self.tiles[k]=(pix.x,pix.y,buf)
    if len(self.tiles)>20:self.tiles.popitem(last=False)
   else:self.tiles.move_to_end(k)
   ox,oy,buf=self.tiles[k];ix-=ox;iy-=oy
   assert buf[max(0,iy-2):iy+3,max(0,ix-2):ix+3].min()<150,('actual contour masked',x,y)
  self.ink+=n
 def contour(self,g,fn):
  for a,b in dr.segments(g,('sharp','silhouette')):
   a,b=fn(a),fn(b);assert self.has(a,b,.6),('actual CAD contour',a,b);self.n+=1;self.dense(a,b)
 def label(self,t,x,y,tol=.5):
  rr=[q for q in self.tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs((q['bbox'][0]+q['bbox'][2])/2/U-x)<tol and abs(q['chars'][0][2][1]/U-y)<.1]
  assert len(rr)==1,('address label',t,x,y)
 def left_text(self,t,x,y):
  rr=[q for q in self.tr if ''.join(chr(c[0]) for c in q['chars'])==t and abs(q['chars'][0][2][0]/U-x)<.03 and abs(q['chars'][0][2][1]/U-y)<.03];assert len(rr)==1,('addressed note',t)
 def tri(self,t,d,L,w):
  a,b=t[0]-L*d[0],t[1]-L*d[1];ex=(t,(a-w*d[1],b+w*d[0]),(a+w*d[1],b-w*d[0]))
  assert any(q.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.04 for it in q['items'] if it[0]=='l' for z in it[1:]) for v in ex) for q in self.paths),'directed arrow'
  if self.physical:assert self.raster(t[0]-L*.5*d[0],t[1]-L*.5*d[1]),'masked arrow'
 def mark(self,tip,d,o,lab,anchor):
  assert self.has(dr.add(tip,o,2.5),dr.add(tip,o,-5.5),.8),'cut stroke length8 and outer offset2.5';assert self.has(dr.add(tip,d,-15),tip,.3)
  self.tri(tip,d,5.2,5.2*math.tan(math.radians(9)));self.label(lab,*anchor)
 def hd(self,a,b,y,t):
  assert self.has((a,y),(b,y),.3);self.tri((a,y),(-1,0),2.7,.55);self.tri((b,y),(1,0),2.7,.55);self.label(t,(a+b)/2,y-1.6)
 def vd(self,x,a,b,t):
  assert self.has((x,a),(x,b),.3);self.tri((x,a),(0,-1),2.7,.55);self.tri((x,b),(0,1),2.7,.55)
  rr=[q for q in self.tr if ''.join(chr(c[0]) for c in q['chars'])==t and q['dir']==(0.,-1.) and abs(q['chars'][0][2][0]/U-(x-1.8))<.03 and abs((q['bbox'][1]+q['bbox'][3])/2/U-(a+b)/2)<.6];assert len(rr)==1,('vertical dimension',t)
 def leader(self,anchor,el,end,t):
  self.label(t,(el[0]+end[0])/2,el[1]-1.5);assert self.has(anchor,el,.3) and self.has(el,end,.3)
  dx,dy=anchor[0]-el[0],anchor[1]-el[1];m=math.hypot(dx,dy);self.tri(anchor,(dx/m,dy/m),2.7,.55)
 def hatch_roles(self,expected):
  idx=[i for i,q in enumerate(self.paths) if q['type']=='clip'];assert len(idx)==len(expected),'actual hatch clips'
  for i,sg in zip(idx,expected):
   q=self.paths[i+1];r=self.paths[i+2];u,v=q['items'][0][1:];assert math.copysign(1,(v.x-u.x)*(v.y-u.y))==sg and near(abs((v.x-u.x)/(v.y-u.y)),1) and near(q['width']/U,.3)
   assert near(abs((r['items'][0][1].x-u.x)/U),4 if sg<0 else 5),'actual hatch group pitch'
 def center(self,p):
  xx,yy=p
  assert any(abs(w-.3)<.015 and abs(a[1]-yy)<.04 and abs(b[1]-yy)<.04 and min(a[0],b[0])<xx-.1<xx+.1<max(a[0],b[0]) for a,b,w in self.lines),'actual horizontal centerline'
  assert any(abs(w-.3)<.015 and abs(a[0]-xx)<.04 and abs(b[0]-xx)<.04 and min(a[1],b[1])<yy-.1<yy+.1<max(a[1],b[1]) for a,b,w in self.lines),'actual vertical centerline'
  if self.physical:assert self.raster(xx-.3,yy) and self.raster(xx,yy-.3),'masked center mark'
