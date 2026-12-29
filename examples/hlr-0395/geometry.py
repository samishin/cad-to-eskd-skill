"""Civilian exhibition double integral flange geometry; no operational claims."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
q=math.sqrt(1.04)
def blank(mut=''):
 cx=-3 if mut=='rim_mirror' else 0 if mut=='rim_coaxial' else 3
 slope=-.2 if mut=='slope_reverse' else 0 if mut=='horizontal_top' else .2
 intercept=36.6 if mut=='horizontal_top' else 36
 pp=[V(-60,-60,20),V(60,-60,20),V(60,-60,intercept+60*slope),V(-60,-60,intercept-60*slope)]
 wire=cq.Wire.makePolygon(pp,close=True);wedge=cq.Solid.extrudeLinear(wire,[],V(0,120,0))
 top=cq.Solid.makeCylinder(36,22,V(cx,0,28)).intersect(wedge)
 return cq.Solid.makeCylinder(40,8).fuse(cq.Solid.makeCylinder(30 if mut=='waist_enlarged' else 24,20,V(0,0,8))).fuse(top).clean()
def make_model(path,mut=''):
 s=blank(mut)
 if mut!='no_main':s=s.cut(cq.Solid.makeCylinder(14,50,V(1 if mut=='main_shift' else 0,0,0)))
 if mut!='no_lower1':s=s.cut(cq.Solid.makeCylinder(3,6 if mut=='lower_blind' else 8,V(-30,0,0)))
 if mut!='no_lower2':s=s.cut(cq.Solid.makeCylinder(4,8,V(0,30,0)))
 if mut!='no_upper1':s=s.cut(cq.Solid.makeCylinder(3 if mut=='upper_swap' else 2.5,22,V(-3 if mut=='upper_mirror' else 3,30,28)))
 if mut!='no_upper2':s=s.cut(cq.Solid.makeCylinder(2.5 if mut=='upper_swap' else 3,22,V(3,-30,28)))
 if mut!='no_upper3':s=s.cut(cq.Solid.makeCylinder(3.5,20 if mut=='upper_blind' else 22,V(32,0,30 if mut=='upper_blind' else 28)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 g=dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),N=hlr(s,(-.2/q,0,1/q),(1/q,0,.2/q)),A=cut_projection(s,1,0,-1,(1,0,0)),B=cut_projection(s,0,3,1,(0,1,0)))
 # For exact top face, recover actual STEP ellipses, not a generic HLR circle.
 face=[f for f in s.Faces() if f.geomType()=='PLANE' and abs(f.Center().z-36-.2*f.Center().x)<1e-5];assert len(face)==1
 face=face[0]; trows=[];nrows=[]
 for e in face.Edges():
  assert e.geomType()=='ELLIPSE'
  n=max(48,math.ceil(e.Length()/.14))
  xyz=[e.positionAt(i/n).toTuple() for i in range(n+1)]
  trows.append([(x,y) for x,y,z in xyz]);nrows.append([((x+.2*z)/q,y) for x,y,z in xyz])
 assert len(trows)==5
 top=g['T'];old=top['sharp'][:5]
 assert len(old)==5 and all(len(r)>20 and math.dist(r[0],r[-1])<1e-5 for r in old)
 # Match each old full loop to same projected axis/radius within observed HLR error.
 for a,b in zip(old,trows):
  cx=(min(x for x,y in b)+max(x for x,y in b))/2;cy=(min(y for x,y in b)+max(y for x,y in b))/2
  rad=(max(x for x,y in b)-min(x for x,y in b))/2
  assert max(abs(math.dist(v,(cx,cy))-rad) for v in a)<1.1
 # Lower hole at (-30,0) wholly blocked by upper face. Actual near-surface material
 # across all sampled vertices proves the full HLR rear loop not visible.
 hidden=[r for r in top['sharp'][5:] if len(r)>20 and all(abs(math.dist(v,(-30,0))-3)<1e-6 for v in r)]
 assert len(hidden)==1
 for x,y in hidden[0]:assert s.isInside(V(x,y,36+.2*x-.05),1e-7)
 top['old_top_loops']=old;top['hidden_lower_loop']=hidden[0];top['sharp']=trows+[r for r in top['sharp'][5:] if r not in hidden]
 g['N']={'sharp':nrows,'silhouette':[],'scope':'local additional view limited to actual upper face; no rear geometry'}
 g['F']['top_collinear_rows']=[r for r in g['F']['sharp'] if all(abs(z-36-.2*x)<1e-5 for x,z in r)]
 assert len(g['F']['top_collinear_rows'])>=2
 g['F']['sharp']=[r for r in g['F']['sharp'] if r not in g['F']['top_collinear_rows']]+[[(-33,29.4),(39,43.8)]]
 return g
if __name__=='__main__':make_model(ROOT/'SPURV-0395.step')
