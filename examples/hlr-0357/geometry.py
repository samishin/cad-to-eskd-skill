"""Civilian nonflight decorative teaching assembly. Exact analytic arcs, not sheet-forming process."""
from pathlib import Path
import math,json
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text()); V=cq.Vector
S=R['shell'];RA=R['rail']
NAMES=('O1_PANEL','O2_RAIL')
def n(t):
 t=math.radians(t);return (-math.sin(t),math.cos(t))
def v(p,x=0):return V(x,*p)
def radial(c,r,t):
 t=math.radians(t);return(c[0]+r*math.cos(t),c[1]+r*math.sin(t))
def offset(p,t,d):
 q=n(t);return tuple(a+d*b for a,b in zip(p,q))
def path_segments(d):
 segs=[]
 for row in reversed(S['left_outward_curve_traversed_reverse_from_main_start']):
  q=dict(row);q['start_yz'],q['end_yz']=row['end_yz'],row['start_yz']
  if row['type']=='circle_arc':q['tangent_begin_deg']=row['tangent_end_deg']-180;q['tangent_end_deg']=row['tangent_begin_deg']-180
  else:q['tangent_begin_deg']=q['tangent_end_deg']=90
  segs.append(q)
 for row in S['main_curve']+S['right_outward_curve']:
  q=dict(row)
  if row['type']=='line':q['tangent_begin_deg']=q['tangent_end_deg']=-90 if row['id']=='R2' else -180
  segs.append(q)
 ans=[]
 for q in segs:
  a,b=q['start_yz'],q['end_yz'];t0,t1=q['tangent_begin_deg'],q['tangent_end_deg'];p0,p1=offset(a,t0,d),offset(b,t1,d)
  if q['type']=='line':ans.append(cq.Edge.makeLine(v(p0),v(p1)));continue
  C=q['center_yz'];nn=n((t0+t1)/2);sign=1 if t1<t0 else -1
  pm=tuple(c+(sign*q['mid_radius']+d)*k for c,k in zip(C,nn));ans.append(cq.Edge.makeThreePointArc(v(p0),v(pm),v(p1)))
 return ans
def shell(d=1):
 a,b=path_segments(d),path_segments(-d)
 edges=a+[cq.Edge.makeLine(a[-1].endPoint(),b[-1].endPoint())]+b+[cq.Edge.makeLine(b[0].startPoint(),a[0].startPoint())]
 w=cq.Wire.assembleEdges(edges);return cq.Solid.extrudeLinear(w,[],V(150,0,0))
def rail(x=20,X=130,lo=71,hi=78,rr=79,ri=75,C=None):
 C=C or RA['center_yz']
 def p(r,t):return v(radial(C,r,t),x)
 m=(lo+hi)/2
 es=[cq.Edge.makeThreePointArc(p(rr,lo),p(rr,m),p(rr,hi)),cq.Edge.makeLine(p(rr,hi),p(ri,hi)),cq.Edge.makeThreePointArc(p(ri,hi),p(ri,m),p(ri,lo)),cq.Edge.makeLine(p(ri,lo),p(rr,lo))]
 return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(es),[],V(X-x,0,0))
def make_model(path,mut=None):
 a=cq.Assembly(name='SPURV_0357')
 p=shell(.9 if mut=='thin' else 1); rr=rail(x=22,X=132) if mut=='rail_shift' else rail(lo=70,hi=77) if mut=='rail_angle' else rail(rr=78,ri=math.sqrt(78**2-(79**2-75**2))) if mut=='rail_gap' else rail(rr=79.05,ri=math.sqrt(79.05**2-(79**2-75**2))) if mut=='rail_penetration' else rail()
 a.add(p,name=NAMES[1] if mut=='swapped_ids' else NAMES[0])
 if mut!='missing_rail':a.add(rr,name=NAMES[0] if mut=='swapped_ids' else NAMES[1])
 if mut=='duplicate_rail':a.add(rr.translate(V(200,0,0)),name='O3_UNKNOWN')
 a.save(str(path),exportType='STEP',mode='default');return a
def read_occurrences(path):
 a=cq.Assembly.importStep(str(path));d={}
 for c in a.children:
  assert not c.children and c.name not in d;d[c.name]=c.toCompound()
 return a,d
def views(a,d):
 w=a.toCompound()
 # end view and projection from top, two genuinely removed sections in YZ plane
 return hlr(w,(1,0,0),(0,1,0)),hlr(w,(0,0,-1),(1,0,0)),{NAMES[0]:cut_projection(d[NAMES[0]].Solids()[0],0,10,1,(0,1,0))},{n:cut_projection(d[n].Solids()[0],0,75,1,(0,1,0)) for n in NAMES}
if __name__=='__main__':make_model(ROOT/'SPURV-0357.step')
