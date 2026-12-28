"""Civil educational two-track guide roller with actual toroidal transitions."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    r=copy.deepcopy(R);t1=r['track1'];n=r['neck'];t2=r['track2'];rad=r['radii'];b=r['bore'];cb=r['counterbores'];L=r['length']
    if mutation=='length':L+=.3
    if mutation=='track1_d':t1['diameter']+=.3
    if mutation=='track2_d':t2['diameter']+=.3
    if mutation=='neck_d':n['diameter']+=.3
    if mutation=='track1_end':t1['end_tangent_x']+=.5
    if mutation=='neck_length':n['flat_length']+=.5
    if mutation=='radius1':rad[0]+=.2
    if mutation=='radius2':rad[1]+=.2
    if mutation=='radius3':rad[2]+=.2
    if mutation=='radius4':rad[3]+=.2
    if mutation=='chamfer_left':t1['chamfer']+=.3
    if mutation=='chamfer_right':t2['chamfer']+=.3
    if mutation=='bore':b['diameter']+=.2
    if mutation=='cb_left_d':cb[0]['diameter']+=.3
    if mutation=='cb_right_d':cb[1]['diameter']+=.3
    if mutation=='cb_left_depth':cb[0]['depth']+=.5
    if mutation=='cb_right_depth':cb[1]['depth']+=.5
    if mutation=='swap_cb':cb[0]['diameter'],cb[1]['diameter']=cb[1]['diameter'],cb[0]['diameter'];cb[0]['depth'],cb[1]['depth']=cb[1]['depth'],cb[0]['depth']
    R1=t1['diameter']/2;Rn=n['diameter']/2;R2=t2['diameter']/2;c1,c2=t1['chamfer'],t2['chamfer']
    a,b0,c,d=rad;x1=t1['end_tangent_x'];x2=x1+a+b0;x3=x2+n['flat_length'];x4=x3+c+d
    # Genuine circular arcs in a meridian plane, revolved around X.
    centers=[(x1,R1-a),(x2,Rn+b0),(x3,Rn+c),(x4,R2-d)]
    def arc_point(i,deg):u,v=centers[i];q=math.radians(deg);return (u+rad[i]*math.cos(q),v+rad[i]*math.sin(q))
    vec=lambda q:cq.Vector(q[0],q[1],0)
    edges=[]
    def line(p,q):edges.append(cq.Edge.makeLine(vec(p),vec(q)))
    def arc(i,a0,a1):edges.append(cq.Edge.makeThreePointArc(vec(arc_point(i,a0)),vec(arc_point(i,(a0+a1)/2)),vec(arc_point(i,a1))))
    line((0,0),(0,R1-c1));line((0,R1-c1),(c1,R1));line((c1,R1),arc_point(0,90));arc(0,90,0)
    line(arc_point(0,0),arc_point(1,180));arc(1,180,270);line(arc_point(1,270),arc_point(2,270));arc(2,270,360)
    line(arc_point(2,360),arc_point(3,180));arc(3,180,90);line(arc_point(3,90),(L-c2,R2));line((L-c2,R2),(L,R2-c2));line((L,R2-c2),(L,0));line((L,0),(0,0))
    wire=cq.Wire.assembleEdges(edges)
    s=cq.Solid.revolve(wire,[],360,cq.Vector(),cq.Vector(1,0,0))
    axis=cq.Vector(1,0,0)
    s=s.cut(cq.Solid.makeCylinder(b['diameter']/2,L+2,cq.Vector(-1,0,0),axis))
    s=s.cut(cq.Solid.makeCylinder(cb[0]['diameter']/2,cb[0]['depth']+1,cq.Vector(-1,0,0),axis))
    s=s.cut(cq.Solid.makeCylinder(cb[1]['diameter']/2,cb[1]['depth']+1,cq.Vector(L-cb[1]['depth'],0,0),axis)).clean()
    assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,35,1,(0,1,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0122.step')
