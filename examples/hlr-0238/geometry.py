from pathlib import Path
import math, json, hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def h(x):
    if x<=-30:return 18.
    if x<-24:return 28-math.sqrt(100-(x+30)**2)
    if x<-18:return 12+math.sqrt(100-(x+18)**2)
    if x<=14:return 22.
    if x<20:return 29.5-math.sqrt(56.25-(x-14)**2)
    if x<26:return 20.5+math.sqrt(56.25-(x-26)**2)
    return 28.
def make_model(path,mutation=None):
    base=cq.Solid.makeCylinder(50,8).cut(cq.Solid.makeCylinder(12+(1 if mutation=='bore' else 0),8))
    if mutation!='no_flat':
        base=base.cut(cq.Solid.makeBox(20,120,8,V(48 if mutation!='flat_shift' else 47,-60,0)))
    if mutation=='flat_rotate':base=base.rotate(V(0,0,0),V(0,0,1),90)
    def height(x):
        if mutation=='constant':return 22
        if mutation=='mirror':return h(-x)
        return h(x-(.5 if mutation=='shift_profile' else 0))+(0.5 if mutation=='raise_profile' else 0)
    xvals=[-50,-30,-24,-18,14,20,26,50]
    if mutation=='mirror':xvals=[-50,-26,-20,-14,18,24,30,50]
    if mutation=='shift_profile':xvals=[x+.5 for x in xvals]
    def p(x,z):return V(x,-60,z)
    ed=[]
    def line(x1,z1,x2,z2):ed.append(cq.Edge.makeLine(p(x1,z1),p(x2,z2)))
    line(-55,8,xvals[0],8)
    line(xvals[0],8,xvals[0],height(xvals[0]))
    for i,(a,b) in enumerate(zip(xvals,xvals[1:])):
        if i in (0,3,6) or mutation in ('constant','chord'):
            line(a,height(a),b,height(b))
        else:
            c=(a+b)/2;z=height(c)+(.2 if mutation=='wrong_curve' and i==1 else 0)
            ed.append(cq.Edge.makeThreePointArc(p(a,height(a)),p(c,z),p(b,height(b))))
    line(xvals[-1],height(xvals[-1]),xvals[-1],8)
    line(xvals[-1],8,-55,8)
    wire=cq.Wire.assembleEdges(ed)
    profile=cq.Solid.extrudeLinear(wire,[],V(0,120,0))
    ring=cq.Solid.makeCylinder(44+(1 if mutation=='outer_ring' else 0),24,V(0,0,8)).cut(cq.Solid.makeCylinder(22+(1 if mutation=='inner_ring' else 0),24,V(0,0,8)))
    s=base.fuse(ring.intersect(profile)).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,-24,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0238.step')
