"""Civil orthogonal opposed partial bend sheet bracket."""
from pathlib import Path
import math,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parents[1]/'recovery/preview22-exact/scripts',*ROOT.parents[1].glob('personal-skills/skill-*/scripts')) if (p/'section_geometry.py').is_file());sys.path.insert(0,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector
def make(path,mut=None):
    t=2+.2*(mut=='thickness');L=96+(mut=='base_length');W=70;rr=2+.5*(mut=='relief')
    w=cq.Workplane('XY').moveTo(0,0).lineTo(L,0).lineTo(L,64).lineTo(90+rr,64).threePointArc((90+rr-rr/math.sqrt(2),64+rr-rr/math.sqrt(2)),(90,64+rr)).lineTo(90,W).lineTo(0,W).close()
    s=w.extrude(t).val()
    a=math.radians(90-5*(mut=='up_angle'));b=math.radians(60+5*(mut=='down_angle'))
    def bend(r,angle,run,width,origin,xdir,normal,down):
        # local (outward, z); z in down case flips from CAD world.
        sign=-1 if down else 1
        zc=-r if down else r+t
        def p(rad,theta):return (rad*math.sin(theta),zc+(-sign)*rad*math.cos(theta))
        r0=r if not down else r+t;r1=r+t if not down else r
        q0=p(r0,angle);q1=p(r1,angle);qmid0=p(r0,angle/2);qmid1=p(r1,angle/2)
        d=(math.cos(angle),sign*math.sin(angle));e0=(q0[0]+run*d[0],q0[1]+run*d[1]);e1=(q1[0]+run*d[0],q1[1]+run*d[1])
        pl=cq.Plane(origin=origin,xDir=xdir,normal=normal)
        return cq.Workplane(pl).moveTo(*p(r0,0)).threePointArc(qmid0,q0).lineTo(*e0).lineTo(*e1).lineTo(*q1).threePointArc(qmid1,p(r1,0)).close().extrude(width).val()
    # xdir X, local y Z with normal -Y; extrusion starts y=64.
    up=bend(4+.5*(mut=='up_radius'),a,24+(mut=='up_run'),56-(mut=='up_width'),(L,64,0),(1,0,0),(0,-1,0),False)
    # xdir Y, local y Z with normal +X, starts x12.
    down=bend(5+.5*(mut=='down_radius'),b,30+(mut=='down_run'),78-(mut=='down_width'),(12,W,0),(0,1,0),(1,0,0),True)
    s=s.fuse(up).fuse(down).clean()
    s=s.cut(cq.Solid.makeCylinder(4,-(-t-2),V(22+(mut=='base_hole_x'),24,-1),V(0,0,1)))
    # on upright flange, capsule slot length 16 in Y, width 6 in Z
    cy=36+(mut=='slot_y');cz=18+(mut=='slot_z')
    cutter=cq.Solid.makeBox(20,10,6,V(94,cy-5,cz-3)).fuse(cq.Solid.makeCylinder(3,20,V(94,cy-5,cz),V(1,0,0))).fuse(cq.Solid.makeCylinder(3,20,V(94,cy+5,cz),V(1,0,0)))
    s=s.cut(cutter)
    n=V(0,math.sin(b),math.cos(b));d=V(0,math.cos(b),-math.sin(b));c=V(0,W,-5)
    for x,ss,rad in ((32+(mut=='down_hole_x'),16+(mut=='down_hole_s'),3),(68,22,4.5+.5*(mut=='down_hole_r'))):
        p=c+V(x,0,0)+n*3+d*ss
        s=s.cut(cq.Solid.makeCylinder(rad,10,p,n))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    b=math.radians(60)
    return (hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),
      cut_projection(s,1,36,-1,(1,0,0)),cut_projection(s,0,32,1,(0,1,0)),hlr(s,(0,math.sin(b),math.cos(b)),(1,0,0)))
if __name__=='__main__':make(ROOT/'SPURV-0229.step')
