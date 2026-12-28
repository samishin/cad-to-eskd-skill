"""One fixed derived datum A on diameter of the actual 40 mm middle cylindrical seat."""
import math,fitz
U=72/25.4
def check_axis_datum(path,s):
 # Actual address, never infer from diameter label alone.
 found=[]
 for f in s.Faces():
  if f.geomType()!='CYLINDER':continue
  c=f._geomAdaptor().Cylinder();loc=c.Axis().Location();d=c.Axis().Direction();b=f.BoundingBox()
  if abs(c.Radius()-20)<1e-5 and abs(loc.Y())<1e-5 and abs(loc.Z())<1e-5 and abs(abs(d.X())-1)<1e-5 and abs(b.xmin-24)<1e-5 and abs(b.xmax-65)<1e-5:found.append(f)
 assert len(found)==1,'actual derived axis address requires middle cylindrical seat R20 X24–65'
 p=fitz.open(str(path))[0];ds=p.get_drawings()
 def same(a,b):return len(a)==len(b) and all(any(math.dist(v,z)<.012 for z in b) for v in a)
 def pts(dr):
  q=[]
  for it in dr['items']:
   if it[0]!='l':return []
   q.extend((v.x/U,v.y/U) for v in it[1:])
  out=[]
  for v in q:
   if not any(math.dist(v,z)<.006 for z in out):out.append(v)
  return out
 fills=[pts(d) for d in ds if d.get('fill')==(0.,0.,0.)]
 expected=[(180.3,192),(183.7,192),(182,188.9)]
 old=[(192,278),(190.3,274.9),(193.7,274.9)]
 assert sum(same(q,expected) for q in fills)==1 and not any(same(q,old) for q in fills),'wrong actual derived datum triangle/base orientation'
 def line(a,b,width):
  return any(abs((d.get('width') or 0)/U-width)<.015 and any(it[0]=='l' and same([(v.x/U,v.y/U) for v in it[1:]],[a,b]) for it in d['items']) for d in ds)
 assert line((182,198),(182,278),.22),'actual Ø40 dimension line absent'
 assert line((182,198),(182,192),.22) and line((182,188.9),(182,184),.22),'actual collinear extension/stem absent'
 assert not line((182,278),(192,278),.22),'old offset perpendicular connector retained'
 for y in (198,278):
  assert any(abs((d.get('width') or 0)/U-.6)<.02 and any(it[0]=='l' and abs(it[1].y/U-y)<.02 and abs(it[2].y/U-y)<.02 and min(it[1].x,it[2].x)/U<182<max(it[1].x,it[2].x)/U for it in d['items']) for d in ds),'actual Ø40 transverse contour missing'
 for y,sg in ((198,1),(278,-1)):
  assert any(same(q,[(182,y),(181.45,y+sg*2.7),(182.55,y+sg*2.7)]) for q in fills),'actual Ø40 anchor arrow absent'
 # No unrelated thick contour crossing the leader between the base and frame.
 for d in ds:
  if (d.get('width') or 0)/U<.5:continue
  for it in d['items']:
   if it[0]!='l':continue
   a,b=[(v.x/U,v.y/U) for v in it[1:]]
   if min(a[0],b[0])<=182<=max(a[0],b[0]) and abs(a[0]-b[0])>.001:
    z=a[1]+(b[1]-a[1])*(182-a[0])/(b[0]-a[0]);assert not 184.05<z<197.95,'unrelated contour crosses derived datum'
 tr=p.get_texttrace();tstr=lambda q:''.join(chr(c[0]) for c in q['chars'])
 for t,box in (('А',(178,177,186,184)),('⌀40h6',(174,251,182,265)),('(-0,016)',(173,242,182,252))):
  assert any(tstr(q)==t and fitz.Rect(q['bbox']).intersects(fitz.Rect(*[v*U for v in box])) for q in tr),'actual address text missing'
 def ink(xx,yy):
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (xx-.08,yy-.08,xx+.08,yy+.08)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<90
 for x,y in ((181.15,191.35),(182,191.35),(182.85,191.35),(182,185.8),(182,195),(182,198.8)):assert ink(x,y),'actual physical datum or anchor masked'
 for x in (181.2,182.8):assert not ink(x,189.35),'inverted filled triangle near apex'
 return {'actual_cylinder':{'diameter_mm':40,'x_stations_mm':[24,65],'axis':[1,0,0],'axis_yz':[0,0]},'dimension_anchor_mm':[(182,198),(182,278)],'continuation_mm':[(182,198),(182,192)],'triangle_mm':expected,'stem_mm':[(182,188.9),(182,184)],'frame_mm':[178,177,186,184],'physical_black_points':6,'physical_white_points':2,'dpi':600,'scope':'selected derived axis only'}
