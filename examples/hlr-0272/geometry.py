from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,closed_loops,basis,sample
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
A0=V(20,0,14);A1=V(30,28,50);B0=V(80,20,15);B1=V(52,60,25)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def make_model(path,mut=None):
    s=cq.Solid.makeBox(80+(1 if mut=='length' else 0),60,50)
    a0,a1,b0,b1=A0,A1,B0,B1
    if mut=='mirrorA':a0,a1=V(60,0,14),V(50,28,50)
    if mut=='shiftA':a0,a1=V(21,0,14),V(31,28,50)
    if mut=='shiftB':b0,b1=V(80,20,16),V(52,60,26)
    if mut=='wrong_exit':a1=V(32,28,50)
    if mut=='intersect':b0,b1=V(80,12,30),V(5,60,30)
    for k,p,q,r in [('A',a0,a1,4),('B',b0,b1,5)]:
        if mut=='diameter' and k=='A':r=4.5
        d=(q-p).normalized()
        if mut=='blind' and k=='B':length=(q-p).Length-3
        else:length=(q-p).Length+30
        s=s.cut(cq.Solid.makeCylinder(r,length,p-d*15,d))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
def axes(p,q):
    d=(q-p).normalized();h=V(d.x,d.y,0).normalized();n=V(h.y,-h.x,0)
    # First auxiliary has true axis length. Second has view normal to bore, same xdir perpendicular.
    # Choose second xdir as first auxiliary normal, oriented so its projected Y is upward.
    return d,h,n
def oblique_section(s,p,q):
    d,h,n=axes(p,q);normal=-d;x=n
    N,X,Y=basis(normal.toTuple(),x.toTuple());mid=(p+q)*.5
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*mid.toTuple()),gp_Dir(*N.toTuple())),False);op.Build()
    assert op.IsDone()
    section=[[(v.dot(X),v.dot(Y)) for v in sample(e)] for e in cq.Shape.cast(op.Shape()).Edges()]
    assert len(closed_loops(section))>=2
    return {'section':section,'normal':normal.toTuple(),'xdir':x.toTuple(),'midpoint':mid.toTuple()}
def views(s):
    out=[hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0))]
    for p,q in ((A0,A1),(B0,B1)):
        d,h,n=axes(p,q);out += [hlr(s,n.toTuple(),h.toTuple()),hlr(s,(-d).toTuple(),n.toTuple()),oblique_section(s,p,q)]
    return out
if __name__=='__main__':make_model(ROOT/'SPURV-0272.step')
