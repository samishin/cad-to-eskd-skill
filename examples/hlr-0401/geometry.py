"""Nonfunctional civilian integral elliptical profile exhibit."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
L=(-3,2,20,24,18);U=(4,-2,-35,22,17)
def world(e,u,v):
 cx,cy,a,*_=e;a=math.radians(a);return (cx+u*math.cos(a)-v*math.sin(a),cy+u*math.sin(a)+v*math.cos(a))
def profile(e,z,h,clip=None,circle=False):
 cx,cy,a,A,B=e
 q=cq.Workplane('XY').workplane(offset=z)
 s=(q.circle(math.sqrt(A*B)) if circle else q.ellipse(A,B)).extrude(h).val()
 if clip is not None:
  if clip>0:s=s.cut(cq.Solid.makeBox(50,60,h,V(clip,-30,z)))
  else:s=s.cut(cq.Solid.makeBox(50+clip,60,h,V(-50,-30,z)))
 return s.rotate((0,0,0),(0,0,1),a).translate((cx,cy,0))
def definitions(mut=''):
 l=list(L);u=list(U)
 if mut=='lower_phase':l[2]=-20
 if mut=='upper_phase':u[2]=35
 if mut=='lower_shift':l[0]=-2
 if mut=='upper_rotate':u[2]+=180
 if mut=='axes_swap':l[3],l[4]=l[4],l[3]
 return l,u
def blank(mut=''):
 l,u=definitions(mut)
 return profile(l,0,9,circle=mut=='lower_circle').fuse(cq.Solid.makeCylinder(12,18,V(0,0,9))).fuse(profile(u,27,11,-17 if mut=='clip_mirror' else 16 if mut=='clip_change' else 17)).clean()
def make_model(path,mut=''):
 l,u=definitions(mut);s=blank(mut)
 if mut!='no_main':s=s.cut(cq.Solid.makeCylinder(4,30 if mut=='main_stop' else 38,V(1 if mut=='main_shift' else 0,0,0)))
 if mut!='no_lower':
  x,y=world(l,14 if mut=='lower_blind_mirror' else -14,0);s=s.cut(cq.Solid.makeCylinder(2.5,4 if mut=='lower_depth' else 3,V(x,y,0)))
 if mut!='no_upper':
  x,y=world(u,-14 if mut in ('upper_blind_mirror','clip_mirror') else 14,0);s=s.cut(cq.Solid.makeCylinder(2,11 if mut=='upper_through' else 3 if mut=='upper_depth' else 4,V(x,y,27 if mut=='upper_through' else 35 if mut=='upper_depth' else 34)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def radial(s,c):
 a=math.degrees(math.atan2(c[1],c[0]));q=s.rotate((0,0,0),(0,0,1),-a)
 g=cut_projection(q,1,0,-1,(1,0,0));g['source_azimuth_deg']=a
 return g
def views(s):
 return dict(T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),F=hlr(s,(0,-1,0),(1,0,0)),F2=hlr(s,(1,0,0),(0,1,0)),A=radial(s,world(L,-14,0)),B=radial(s,world(U,14,0)),G=cut_projection(s,2,1,1,(1,0,0)),C=cut_projection(s,2,36,1,(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0401.step')
