"""Nonfunctional civilian annular exhibit with opposite orthogonal half-cylinder pockets."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def gross():return cq.Solid.makeCylinder(34,20)
def cutA(mut=''):
 r=5;z=20 if mut!='A_embedded' else 14
 if mut=='A_opposite_face':z=0
 x=24 if mut=='A_stop' else 22
 h=8 if mut=='A_closed' else 20
 a=cq.Solid.makeCylinder(r,h,V(x,0,z),V(1,0,0))
 if mut=='A_mirror':a=a.rotate((0,0,0),(0,0,1),180)
 if mut=='A_rotate':a=a.rotate((0,0,0),(0,0,1),90)
 # straight planar rim trim surrogate: removes only to x32 (does not follow actual cylindrical outer boundary)
 if mut=='A_flat_trim':a=cq.Solid.makeCylinder(r,10,V(x,0,z),V(1,0,0))
 return a
def cutB(mut=''):
 r=4.5 if mut=='B_radius' else 4
 y=-35 if mut=='B_open' else -24
 h=21 if mut=='B_open' else 8 if mut=='B_length' else 10
 b=cq.Solid.makeCylinder(r,h,V(0,y,20 if mut=='B_opposite_face' else 0),V(0,1,0))
 if mut=='B_mirror':b=b.rotate((0,0,0),(0,0,1),180)
 if mut=='B_rotate':b=b.rotate((0,0,0),(0,0,1),-90)
 return b
def make_model(path,mut=''):
 s=gross().cut(cq.Solid.makeCylinder(11 if mut=='central_radius' else 10,20))
 s=s.cut(cutA(mut)).cut(cutB(mut))
 for i,x,y,r in [(1,-23,12,3),(2,-16,-21,2.5)]:
  if (i==1 and mut=='H1_missing') or (i==2 and mut=='H2_missing'):continue
  if mut==f'H{i}_mirror':x=-x
  if mut=='H_swap':r=2.5 if i==1 else 3
  h=18 if mut==f'H{i}_blind' else 20
  s=s.cut(cq.Solid.makeCylinder(r,h,V(x,y,0)))
 s=s.clean();assert len(s.Solids())==1 and s.isValid()
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views_raw(s):
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),J=hlr(s,(1,0,0),(0,1,0)),T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),A=cut_projection(s,1,0,-1,(1,0,0)),B=cut_projection(s,0,0,1,(0,1,0)),V=cut_projection(s,0,27,1,(0,1,0)),G=cut_projection(s,1,-19,-1,(1,0,0)))
def views(s):
 g=views_raw(s)
 # Only redundant projected overlapping subsets of the real cylinder/cylinder
 # rim are removed. Preserve the full continuous actual HLR row.
 for k in ('F','G'):
  d=g[k] if k=='F' else g[k]['full'];rows=d['sharp']
  cand=[q for q in rows if len(q)>2 and max(abs(x*x-(z-20)**2-1131) for x,z in q)<.003]
  assert len(cand)>=2
  best=max(cand,key=lambda q:max(v[1] for v in q)-min(v[1] for v in q))
  assert min(v[1] for v in best)<15.001 and max(v[1] for v in best)>19.999
  d['sharp']=[q for q in rows if q not in cand or q is best]
 # Bottom outer rim is genuinely complete; two smaller coincident projections
 # belong to a hidden top-side edge and are not separate visible paths.
 d=g['D'];rows=d['sharp'];cand=[q for q in rows if len(q)>2 and max(abs(math.hypot(*v)-34) for v in q)<1e-5]
 best=max(cand,key=len);assert math.dist(best[0],best[-1])<1e-5 and len(best)>1000
 d['sharp']=[q for q in rows if q not in cand or q is best]
 return g
if __name__=='__main__':make_model(ROOT/'SPURV-0413.step')
