"""Fixed full-element planar datum orientation gate; no inferred derived-axis support."""
from pathlib import Path
import math,fitz
U=72/25.4
def check_planar_datum(path,x,y,w,h,stem_end,label):
 p=fitz.open(str(path))[0]
 correct=[(x-w,y),(x+w,y),(x,y+h)];wrong=[(x,y),(x-w,y+h),(x+w,y+h)]
 def pts(dr):
  q=[]
  for it in dr['items']:
   if it[0]!='l':return []
   q.extend((v.x/U,v.y/U) for v in it[1:])
  out=[]
  for v in q:
   if not any(math.dist(v,z)<.006 for z in out):out.append(v)
  return out
 def same(a,b):return len(a)==len(b) and all(any(math.dist(v,z)<.01 for z in b) for v in a)
 ds=p.get_drawings()
 fills=[pts(d) for d in ds if d.get('fill')==(0.,0.,0.)]
 assert sum(same(q,correct) for q in fills)==1 and not any(same(q,wrong) for q in fills),'wrong actual planar datum triangle orientation'
 def line(a,b,width):
  return any(abs((d.get('width') or 0)/U-width)<.015 and any(it[0]=='l' and same([(v.x/U,v.y/U) for v in it[1:]],[a,b]) for it in d['items']) for d in ds)
 assert line((x,y+h),(x,y+stem_end),.22),'datum stem changed or detached'
 # Actual thick support line covers the full base, not only apex.
 support=[]
 for d in ds:
  if abs((d.get('width') or 0)/U-.6)>.02:continue
  for it in d['items']:
   if it[0]=='l':
    a,b=[(v.x/U,v.y/U) for v in it[1:]]
    if abs(a[1]-y)<.015 and abs(b[1]-y)<.015 and min(a[0],b[0])<=x-w+.015 and max(a[0],b[0])>=x+w-.015:support.append((a,b))
 assert support,'no actual full-width planar contour under base'
 assert any(''.join(chr(c[0]) for c in tr['chars'])==label and fitz.Rect(tr['bbox']).intersects(fitz.Rect(*[z*U for z in (x-4,y+stem_end,x+4,y+stem_end+7)])) for tr in p.get_texttrace()),'datum frame label missing'
 def ink(xx,yy):
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (xx-.08,yy-.08,xx+.08,yy+.08)]),colorspace=fitz.csGRAY,alpha=False)
  return min(q.samples)<90
 # Two lateral solid witnesses adjacent to base, empty near apex edges, and apex stem.
 for xx in (x-.85,x,x+.85):assert ink(xx,y+.65),'physical datum triangle masked at base'
 for xx in (x-.8,x+.8):assert not ink(xx,y+h-.45),'physical old base remains near apex'
 assert ink(x,y+h+.6),'actual stem masked'
 return {'base_mm':correct[:2],'apex_mm':correct[2],'stem_mm':[(x,y+h),(x,y+stem_end)],'actual_support_segments':support,'label':label,'physical_black_points':4,'physical_white_points':2,'dpi':600,'scope':'selected planar full-element datum only'}
