"""Civil educational variable-width positive helical ridge, independent shaft journals."""
from pathlib import Path
import math,sys,os
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview26-corrected218/scripts',Path(os.environ.get('SPURV_SCRIPTS','/nonexistent'))) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,closed_loops,sample
V=cq.Vector
def params(mut=None):
 return {'a':19+(mut=='start'),'length':50+(mut=='length'),'turns':2+(0.05 if mut=='pitch' else 0),'h':-1 if mut=='hand' else 1,'phi':math.radians(15 if mut=='phase' else 0),'root':17.5,'crest':23+.4*(mut=='crest'),'w0':4+.5*(mut=='width0'),'w1':4 if mut=='constant_width' else 8+.5*(mut=='width1')}
def corners(p,k):
 theta=p['phi']+p['h']*2*math.pi*p['turns']*k;x=p['a']+p['length']*k;w=p['w0']+(p['w1']-p['w0'])*k
 return [V(x-w/2,r*math.cos(theta),r*math.sin(theta)) for r in (p['root'],p['crest'])]+[V(x+w/2,r*math.cos(theta),r*math.sin(theta)) for r in (p['crest'],p['root'])]
def ridge(p):
 ed=[]
 for r,sign in ((p['root'],-1),(p['crest'],-1),(p['crest'],1),(p['root'],1)):
  a=p['a']+sign*p['w0']/2;delta=p['length']+sign*(p['w1']-p['w0'])/2
  w=cq.Wire.makeHelix(delta/p['turns'],delta,r,lefthand=p['h']<0)
  w=w.rotate(V(0,0,0),V(1,1,1),120).rotate(V(0,0,0),V(1,0,0),math.degrees(p['phi'])).translate(V(a,0,0))
  ed.append(w.Edges()[0])
 for i,e in enumerate(ed):
  assert (e.startPoint()-corners(p,0)[i]).Length<1e-5 and (e.endPoint()-corners(p,1)[i]).Length<1e-5
 faces=[cq.Face.makeRuledSurface(ed[i],ed[(i+1)%4]) for i in range(4)]
 for k in (0,1):faces.append(cq.Face.makeFromWires(cq.Wire.makePolygon(corners(p,k),close=True)))
 shell=cq.Shell.makeShell(faces);s=cq.Solid.makeSolid(shell);assert s.isValid(),('bad helical shell',s.Volume());return s
def body(mut=None):
 p=params(mut);s=cq.Solid.makeCylinder(18,64,V(12,0,0),V(1,0,0))
 s=s.fuse(cq.Solid.makeCylinder(14+.4*(mut=='journal_d'),12,V(0,0,0),V(1,0,0)),cq.Solid.makeCylinder(12,12,V(76,.5*(mut=='journal_offset'),0),V(1,0,0))).clean()
 if mut!='missing_ridge':s=s.fuse(ridge(p)).clean()
 assert s.isValid() and len(s.Solids())==1,(mut,s.isValid(),len(s.Solids()))
 return s
def model(path,mut=None):
 s=body(mut);cq.exporters.export(s,str(path));return s
def normal_frame(k):
 # reference helix at analytical radius 20.5; direction +X and +theta.
 theta=4*math.pi*k;c=V(19+50*k,20.5*math.cos(theta),20.5*math.sin(theta))
 rad=V(0,math.cos(theta),math.sin(theta));t=V(50/(4*math.pi),-20.5*math.sin(theta),20.5*math.cos(theta)).normalized()
 return c,rad,t
def normal_section(s,k):
 # Actual OCP intersection with a plane perpendicular to the trajectory, coordinates local to reference station.
 from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
 from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
 c,rad,t=normal_frame(k);v=t.cross(rad)
 op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*c.toTuple()),gp_Dir(*t.toTuple())),False);op.Build();assert op.IsDone()
 return [[((q-c).dot(rad),(q-c).dot(v)) for q in sample(e)] for e in cq.Shape.cast(op.Shape()).Edges()]
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),normal_section(s,.25),normal_section(s,.75)
if __name__=='__main__':model(ROOT/'SPURV-0284.step')
