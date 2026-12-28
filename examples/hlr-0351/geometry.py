"""SOURCE-ONLY 0351 civil educational bracket. CAD not executed or verified."""
from pathlib import Path
import hashlib,json,math
ROOT=Path(__file__).parent
RAW_SHA='4c75eaccaf5355fbebe9ea49525eb4e1593bf2d31eaf007afc8ce8c1929157d7'
def validate_authority(path=ROOT/'requirements.json'):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
    return json.loads(raw)
def make_model(path,mode=None,authority_path=ROOT/'requirements.json'):
    validate_authority(authority_path)
    import cadquery as cq
    from cadquery import Vector as V
    def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
    def ear(x,y,zc,r,th,yaw):
        c=V(x,y,zc);a=math.radians(yaw);u=V(math.cos(a),math.sin(a),0);n=V(-math.sin(a),math.cos(a),0);k=V(0,0,1)
        origin=c-n*(th/2)
        p=lambda uu,zz:origin+u*uu+k*(zz-zc)
        pa,pb,pc,pd=p(-r,8),p(r,8),p(r,zc),p(-r,zc)
        edges=[cq.Edge.makeLine(pa,pb),cq.Edge.makeLine(pb,pc),cq.Edge.makeThreePointArc(pc,p(0,zc+r),pd),cq.Edge.makeLine(pd,pa)]
        wire=cq.Wire.assembleEdges(edges)
        return cq.Solid.extrudeLinear(wire,[],n*th),c,n
    body=box(0,110,0,60,0,12)
    t1=11 if mode=='E1_thickness' else 10;t2=9 if mode=='E2_thickness' else 8
    h1=16.5 if mode=='E1_radius' else 16;h2=12.5 if mode=='E2_radius' else 12
    yaw={'E2_reflected_yaw':-35,'E2_parallel':0,'E2_orthogonal':90}.get(mode,35)
    a,c1,n1=ear(33,17,32,h1,t1,0);b,c2,n2=ear(82 if mode=='E2_shift' else 84,38,35,h2,t2,yaw)
    body=body.fuse(a).fuse(b)
    p1r=5 if mode=='swap_bore_nominals' else 6;p2r=6 if mode=='swap_bore_nominals' else 5
    body=body.cut(cq.Solid.makeCylinder(p1r,t1+.2 if mode!='P1_blind' else t1-2,c1-n1*(t1/2+.1),n1))
    if mode!='P1_counterbore_missing':body=body.cut(cq.Solid.makeCylinder(9 if mode!='P1_cbore_d' else 9.5,3.1 if mode!='P1_cbore_depth' else 4.1,c1-n1*(t1/2+.1),n1))
    p2=c2+V(0,0,-3) if mode=='P2_height' else c2
    if mode=='P2_wrong_axis':
        d=V(0,1,0);body=body.cut(cq.Solid.makeCylinder(p2r,30,p2-d*15,d))
    else:
        body=body.cut(cq.Solid.makeCylinder(p2r,t2+.2,p2-n2*(t2/2+.1),n2))
        if mode!='P2_chamfer_missing':body=body.cut(cq.Solid.makeCone(p2r+1,p2r,1,p2-n2*(t2/2),n2))
    m1=V(10,47,-.1);m2=V(99,7,-.1)
    if mode=='mount_swap':m1,m2=m2,m1
    body=body.cut(cq.Solid.makeCylinder(3.5,12.2,m1)).cut(cq.Solid.makeCylinder(6,4.1,V(m1.x,m1.y,8)))
    body=body.cut(cq.Solid.makeCylinder(4.5,12.2,m2))
    if mode=='M2_unintended_cbore':body=body.cut(cq.Solid.makeCylinder(6,4.1,V(m2.x,m2.y,8)))
    if mode!='G1_missing':body=body.cut(box(54,68 if mode=='G1_width' else 66,10,50,8 if mode=='G1_depth' else 9,13))
    body=body.clean()
    if not body.isValid() or len(body.Solids())!=1:raise ValueError('invalid single civil carrier')
    cq.exporters.export(body,str(path),exportType='STEP')
if __name__=='__main__':make_model(ROOT/'SPURV-0351.step')

def arbitrary_cut(s,p,t,x):
    import cadquery as cq
    from section_geometry import hlr,sample
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
    V=cq.Vector;y=t.cross(x)
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*p.toTuple()),gp_Dir(*t.toTuple())),False);op.Build();assert op.IsDone()
    edges=cq.Shape.cast(op.Shape()).Edges();sec=[[(q.dot(x),q.dot(y))for q in sample(e)]for e in edges]
    pts=[p+x*a+y*b for a,b in [(-300,-300),(300,-300),(300,300),(-300,300)]];wire=cq.Wire.makePolygon(pts+[pts[0]])
    remain=s.intersect(cq.Solid.extrudeLinear(wire,[],-t*300)).clean();assert remain.isValid() and remain.Solids()
    return {'section':sec,'full':hlr(remain,t.toTuple(),x.toTuple()),'origin':p.toTuple(),'normal':t.toTuple(),'xdir':x.toTuple()}

def views(s):
    import cadquery as cq
    from section_geometry import hlr,cut_projection
    V=cq.Vector;t=math.radians(35);u=V(math.cos(t),math.sin(t),0);n=V(-math.sin(t),math.cos(t),0)
    c=V(89,-40,0).normalized();cn=V(c.y,-c.x,0)
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-n).toTuple(),u.toTuple()),cut_projection(s,0,33,1,(0,1,0)),arbitrary_cut(s,V(84,38,0),u,n),arbitrary_cut(s,V(10,47,0),cn,c)
