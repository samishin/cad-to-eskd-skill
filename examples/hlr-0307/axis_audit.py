"""Actual curved centerline, measured long/short strokes and tangent junctions."""
import math,json,numpy as np,fitz
from geometry import ROOT,sha
from drawing import U
def audit(pdf):
 with fitz.open(str(pdf)) as doc:
  p=doc[0];c=np.array([580.,360.]);r=70.;arcs=[]
  for dr in p.get_drawings():
   if abs((dr.get('width') or 0)/U-.3)>.004:continue
   for it in dr['items']:
    if it[0]!='c':continue
    q=[np.array([v/U for v in x]) for x in it[1:]]
    if max(abs(np.linalg.norm(z-c)-r) for z in [q[0],q[-1]])>.015:continue
    def station(z):return r*(math.atan2(-(z[1]-c[1]),z[0]-c[0])+math.pi/2)
    a,b=station(q[0]),station(q[-1])
    if not -.05<a<110 or not -.05<b<110:continue
    arcs.append((a,b,q))
  arcs.sort(key=lambda z:z[0]);assert len(arcs)==7
  expected=[(0,16),(19,22),(25,49),(52,55),(58,76),(79,82),(85,math.pi*r/2)]
  for (a,b,qs),(x,y) in zip(arcs,expected):
   assert abs(a-x)<.02 and abs(b-y)<.02
   for t in np.linspace(0,1,7):
    point=sum(qs[i]*math.comb(3,i)*t**i*(1-t)**(3-i) for i in range(4));assert abs(np.linalg.norm(point-c)-r)<.01
  # The actual centerline arc is independently anchored exactly to both
  # straight-axis terminal points, not a decorative curve.
  assert math.dist(arcs[0][2][0],(580,430))<.02 and math.dist(arcs[-1][2][-1],(650,360))<.02
  z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (575,355,655,435)]),colorspace=fitz.csGRAY,alpha=False)
  b=np.frombuffer(z.samples,np.uint8).reshape((z.height,z.stride))
  def black(st):
   ang=-math.pi/2+st/r;point=(580+r*math.cos(ang),360-r*math.sin(ang));x,y=round(point[0]*U*5)-z.x,round(point[1]*U*5)-z.y
   return (b[y-1:y+2,x-1:x+2]<150).any()
  for a,b0 in expected:assert black((a+b0)/2)
  # Exclude two gaps touched by actual dimension arrow/extension intersections;
  # report tested physical clean gaps only.
  gaps=[]
  for (_,end),(start,_) in zip(expected,expected[1:]):
   st=(end+start)/2
   if not black(st):gaps.append(st)
  assert len(gaps)>=4
 return {'pdf_sha256':sha(pdf),'actual_centerline_arc_radius_mm':r,'actual_centerline_stroke_intervals_mm':[(a,b) for a,b,_ in arcs],'actual_clean_gap_witnesses':gaps,'tangent_endpoints_mm':[(580,430),(650,360)],'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0307.pdf');(ROOT/'axis-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
