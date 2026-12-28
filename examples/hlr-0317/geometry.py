from pathlib import Path
import math,sys,os,json
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview28-exact/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def arcpt(c,r,t):
 q=math.radians(t);return(c[0]+r*math.cos(q),c[1]+r*math.sin(q))
def data(mut=None):
 t=2+.3*(mut=='thickness');w=50+(mut=='width');r1=4+.5*(mut=='foot_radius');r2=6+.5*(mut=='left_radius');r3=11+.5*(mut=='right_radius')
 A=10+(mut=='foot_length');z2=24+(mut=='left_leg');x2=A+r1+r2;top=z2+r2;x3=x2+42+(mut=='top_length');z3=top-r3
 end=3+(mut=='right_end');return t,w,r1,r2,r3,A,z2,x2,top,x3,z3,end
def body(mut=None):
 t,w,r1,r2,r3,A,z2,x2,top,x3,z3,end=data(mut);q=t/2
 # Analytic two exact offset curves, traversed in opposite directions, with straight end caps.
 c1=(A,r1);c2=(x2,z2);c3=(x3,z3)
 def arc(wp,c,r,a,b):
  if mut=='chord_left' and c==c2:return wp.lineTo(*arcpt(c,r,b))
  if mut=='chord_right' and c==c3:return wp.lineTo(*arcpt(c,r,b))
  if mut=='chord_foot' and c==c1:return wp.lineTo(*arcpt(c,r,b))
  return wp.threePointArc(arcpt(c,r,(a+b)/2),arcpt(c,r,b))
 a=cq.Workplane('XZ').moveTo(0,q).lineTo(A,q)
 a=arc(a,c1,r1-q,-90,0).lineTo(A+r1-q,z2)
 a=arc(a,c2,r2+q,180,90).lineTo(x3,top+q)
 a=arc(a,c3,r3+q,90,0).lineTo(x3+r3+q,end)
 a=a.lineTo(x3+r3-q,end).lineTo(x3+r3-q,z3)
 a=arc(a,c3,r3-q,0,90).lineTo(x2,top-q)
 a=arc(a,c2,r2-q,90,180).lineTo(A+r1+q,r1)
 a=arc(a,c1,r1+q,0,-90).lineTo(0,-q).close()
 s=a.extrude(-w).val().clean()
 if mut=='mirror_foot':s=s.rotate(V(0,0,0),V(0,0,1),180).translate(V(x3+r3+q,w,0))
 if mut=='mirror_height':s=s.mirror('XY').translate(V(0,0,top))
 assert s.isValid() and len(s.Solids())==1
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,25,-1,(1,0,0)),cut_projection(s,0,12,1,(0,1,0)),cut_projection(s,0,68,1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0317.step')
