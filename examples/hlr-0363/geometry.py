"""One educational solid with independently actual inclined planes. No casting or machining claim."""
import math,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def prism(points,vec):
 pp=[V(*p) for p in points];w=cq.Wire.makePolygon(pp+[pp[0]]);return cq.Solid.extrudeLinear(w,[],V(*vec))
def base_shape(mut=None):
 k=-1 if mut=='outer_reverse' else 0 if mut=='outer_vertical' else 1
 return prism([(0,0,0),(120,0,0),(120+4*k,0,32),(-4*k,0,32)],(0,84,0))
def padP(mut=None):
 x0,x1,y0,y1=10,52,4,14
 a,b=(41,35) if mut=='P_reverse' else (35,41)
 return prism([(x0,y0,32),(x1,y0,32),(x1,y0,b),(x0,y0,a)],(0,y1-y0,0))
def padQ(mut=None):
 x0,x1,y0,y1=72,108,68,80
 if mut=='Q_shift':x0+=2;x1+=2
 a,b=(38,34) if mut=='Q_reverse' else (34,38)
 return prism([(x0,y0,32),(x0,y1,32),(x0,y1,b),(x0,y0,a)],(x1-x0,0,0))
def pocketU(mut=None):
 x0,x1,y0,y1=18,48,20,60
 if mut=='U_shift':x0+=2;x1+=2
 a,b=(13,8) if mut=='U_reverse' else (-1,-1) if mut=='U_through' else (8,13)
 return prism([(x0,y0,a),(x1,y0,b),(x1,y0,33),(x0,y0,33)],(0,y1-y0,0))
def pocketV(mut=None):
 pts=[(68,18),(103,18),(103,60 if mut=='V_rectangle' else 53),(68,60)]
 if mut=='V_reflect':pts=[(x,84-y) for x,y in pts]
 xy=prism([(x,y,-2) for x,y in pts],(0,0,36))
 if mut=='V_through':return xy
 f=lambda y:10+((84-y if mut=='V_reflect' else y)-18)/7
 if mut=='V_reverse':f=lambda y:16-(y-18)/7
 wedge=prism([(60,0,f(0)),(60,84,f(84)),(60,84,34),(60,0,34)],(60,0,0))
 return xy.intersect(wedge).clean()
def make_model(path,mut=None):
 s=base_shape(mut).fuse(padP(mut),padQ(mut)).cut(pocketU(mut),pocketV(mut)).clean()
 if mut=='mirror_all':s=s.mirror('YZ',(60,0,0))
 assert s.isValid() and len(s.Solids())==1,'actual solid'
 cq.exporters.export(s,str(path));return s
def read_model(path):
 s=cq.importers.importStep(str(path)).val();assert s.isValid() and len(s.Solids())==1;return s.Solids()[0]
def full_cut(s,axis,coord,observer,xdir):
 normal=tuple(observer if k==axis else 0 for k in range(3));lo=[-10.,-10.,-10.];hi=[130.,94.,50.]
 if observer==1:hi[axis]=coord
 else:lo[axis]=coord
 box=cq.Solid.makeBox(*(hi[k]-lo[k] for k in range(3)),V(*lo));r=s.intersect(box).clean()
 return hlr(r,normal,xdir),cut_projection(s,axis,coord,observer,xdir)
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),full_cut(s,1,8,-1,(1,0,0)),full_cut(s,0,85,1,(0,1,0)),full_cut(s,1,40,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0363.step')
