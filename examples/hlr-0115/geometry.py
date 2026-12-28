"""Civil educational three-bend sheet cover, formed geometry only."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);L=r['flat_lengths'];rr=r['inner_radii'];h=r['holes'];t=r['thickness'];w=r['width']
    if mutation=='thickness':t=2.2
    if mutation=='width':w=60.3
    if mutation=='flat1':L[0]+=.5
    if mutation=='flat2':L[1]+=.5
    if mutation=='flat3':L[2]+=.5
    if mutation=='flat4':L[3]+=.5
    if mutation=='radius1':rr[0]+=.3
    if mutation=='radius2':rr[1]+=.3
    if mutation=='radius3':rr[2]+=.3
    if mutation=='hole1_x':h[0]['x']+=.5
    if mutation=='hole1_y':h[0]['y']+=.5
    if mutation=='hole1_d':h[0]['diameter']+=.2
    if mutation=='hole2_z':h[1]['z']+=.5
    if mutation=='hole2_y':h[1]['y']+=.5
    if mutation=='hole2_d':h[1]['diameter']+=.2
    a,b,c=[q+t/2 for q in rr];x0=L[0];z1=a+L[1];x2=x0+a+b+L[2];z2=z1+b
    centers=[(x0,a),(x0+a+b,z1),(x2,z2-c)]
    ends=[]
    def side(off):
        radii=[a-off,b+off,c+off]
        p0=(0,off);p1=(x0,off)
        def p(i,deg):
            x,z=centers[i];r=radii[i];q=math.radians(deg);return (x+r*math.cos(q),z+r*math.sin(q))
        p2=p(0,0);p3=p(1,180);p4=p(1,90);p5=p(2,90);p6=p(2,0);p7=(p6[0],p6[1]-L[3])
        v=lambda q:cq.Vector(q[0],0,q[1])
        edges=[cq.Edge.makeLine(v(p0),v(p1)),cq.Edge.makeThreePointArc(v(p1),v(p(0,-45)),v(p2)),cq.Edge.makeLine(v(p2),v(p3)),cq.Edge.makeThreePointArc(v(p3),v(p(1,135)),v(p4)),cq.Edge.makeLine(v(p4),v(p5)),cq.Edge.makeThreePointArc(v(p5),v(p(2,45)),v(p6)),cq.Edge.makeLine(v(p6),v(p7))]
        return edges,p0,p7
    left,l0,l7=side(t/2);right,r0,r7=side(-t/2)
    v=lambda q:cq.Vector(q[0],0,q[1])
    wire=cq.Wire.assembleEdges(left+[cq.Edge.makeLine(v(l7),v(r7))]+right+[cq.Edge.makeLine(v(r0),v(l0))])
    s=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,w,0))
    p=h[0];s=s.cut(cq.Solid.makeCylinder(p['diameter']/2,t+4,cq.Vector(p['x'],p['y'],-t/2-2),cq.Vector(0,0,1)))
    p=h[1];s=s.cut(cq.Solid.makeCylinder(p['diameter']/2,t+4,cq.Vector(x0+a-t/2-2,p['y'],p['z']),cq.Vector(1,0,0))).clean()
    assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,18,-1,(1,0,0)),cut_projection(s,1,42,1,(-1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0115.step')
