from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def radial(c,r,a):a=math.radians(a);return c[0]+r*math.cos(a),c[1]+r*math.sin(a)
def make_model(path,mut=None):
    t=2+(.2 if mut=='thickness' else 0);r1=3+(1 if mut=='radius1' else 0);r2=2+(1 if mut=='gap' else 0)
    w=60+(1 if mut=='width' else 0)
    hem_end=45+(2 if mut=='hem_interval' else 0);relief_end=65+(2 if mut=='relief_interval' else 0)
    def profile(start,length,wall,hem):
        c1=(0,-r1);z=-r1-wall;oy=-r1-t;iy=-r1
        p=cq.Workplane('YZ').moveTo(w,t).lineTo(0,t).threePointArc(radial(c1,r1+t,135),(oy,-r1)).lineTo(oy,z)
        if hem:
            c2=(oy+r2+t,z);o2=radial(c2,r2+t,360);i2=radial(c2,r2,360);ret=8+(1 if mut=='return_length' else 0)
            p=p.threePointArc(radial(c2,r2+t,270),o2).lineTo(o2[0],z+ret).lineTo(i2[0],z+ret).lineTo(*i2).threePointArc(radial(c2,r2,270),(iy,z))
        else:p=p.lineTo(iy,z)
        p=p.lineTo(iy,-r1).threePointArc(radial(c1,r1,135),(0,0)).lineTo(w,0).close()
        return p.extrude(length).val().translate(V(start,0,0))
    s=profile(0,hem_end,16,True).fuse(profile(hem_end,relief_end-hem_end,9+(1 if mut=='relief_depth' else 0),False),profile(relief_end,100-relief_end,16,False))
    if mut=='closed_hem':s=s.fuse(cq.Solid.makeBox(45,4.2,.6,V(0,-3.1,-11.3)))
    if mut!='no_side':
        lo=10+(1 if mut=='side_shift' else 0);hi=50+(1 if mut=='side_shift' else 0);rs=3;ls=12+(1 if mut=='side_height' else 0);c=(100,-rs)
        q=cq.Workplane('XZ').moveTo(100,t).threePointArc(radial(c,rs+t,45),(100+rs+t,-rs)).lineTo(100+rs+t,-rs-ls).lineTo(100+rs,-rs-ls).lineTo(100+rs,-rs).threePointArc(radial(c,rs,45),(100,0)).close()
        s=s.fuse(q.extrude(-(hi-lo)).val().translate(V(0,lo,0)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,20,1,(0,1,0)),cut_projection(s,0,55,1,(0,1,0)),cut_projection(s,0,80,1,(0,1,0)),cut_projection(s,1,30,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0276.step')
