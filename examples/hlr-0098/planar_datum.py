"""Address-limited review of four full-element planar datum signs, §6.4.
Does not infer derived axes or classify arbitrary drawing signs.
"""
import fitz,numpy as np,math,json,hashlib,tempfile
from pathlib import Path
U=72/25.4
XY={'0067':(190,110),'0071':(388,165),'0078':(483,125),'0098':(412,130)}
def need(b,msg):
 if not b:raise AssertionError(msg)
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def pts(dr):
 vv=[]
 if dr['type']!='f' or len(dr['items'])!=3:return []
 for it in dr['items']:
  if it[0]!='l':return []
  for p in it[1:]:
   q=(p.x/U,p.y/U)
   if not any(math.dist(q,r)<.01 for r in vv):vv.append(q)
 return vv if len(vv)==3 else []
def match(dr,expected):
 v=pts(dr);return len(v)==3 and all(any(math.dist(q,p)<.025 for p in v) for q in expected)
def exactline(dr,a,b,ww):
 if not dr.get('width') or abs(dr['width']/U-ww)>.005:return False
 return any(it[0]=='l' and ((math.dist((it[1].x/U,it[1].y/U),a)<.025 and math.dist((it[2].x/U,it[2].y/U),b)<.025) or (math.dist((it[2].x/U,it[2].y/U),a)<.025 and math.dist((it[1].x/U,it[1].y/U),b)<.025)) for it in dr['items'])
def point_dark(p,q,dpi=600):
 z=p.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=fitz.Rect((q[0]-.09)*U,(q[1]-.09)*U,(q[0]+.09)*U,(q[1]+.09)*U),colorspace=fitz.csGRAY,alpha=False)
 return sum(v<128 for v in z.samples)/len(z.samples)
def verify(path,i):
 x,y=XY[i];exp=[(x,y+3.1),(x-1.7,y),(x+1.7,y)]
 with fitz.open(path) as d:
  p=d[0];ds=p.get_drawings()
  need(sum(match(dr,exp) for dr in ds)==1,'planar datum base on real contour, apex to frame')
  need(any(exactline(dr,(x,y+3.1),(x,y+8),.22) for dr in ds),'unchanged stem from apex')
  support=[]
  for dr in ds:
   if not dr.get('width') or abs(dr['width']/U-.6)>.005:continue
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=it[1:];a=(a.x/U,a.y/U);b=(b.x/U,b.y/U)
    if abs(a[1]-y)<.025 and abs(b[1]-y)<.025 and min(a[0],b[0])<x-1.71 and max(a[0],b[0])>x+1.71:support.append((a,b))
  need(bool(support),'actual heavy plane support along triangle base')
  dark=[point_dark(p,(x+dx,y+dy)) for dx,dy in ((-1.0,.73),(1.0,.73),(0,2.4))]
  white=[point_dark(p,(x+dx,y+2.4)) for dx in(-1.0,1.0)]
  need(min(dark)>.8 and max(white)<.2,('actual filled triangle physical orientation',dark,white))
  return {'support_mm':support,'triangle_mm':exp,'ink_witness_dark':dark,'ink_witness_white':white}
