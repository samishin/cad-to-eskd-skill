"""One bend, with two independently authored types of window through its curved section."""
from pathlib import Path
import math,json
import cadquery as cq
from projection import section,loops,sample,visible_edges
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
def xz(r,a):
    a=math.radians(a)
    return r*math.sin(a),-r*math.cos(a)
def point(r,a,y=0):
    x,z=xz(r,a);return cq.Vector(x,y,z)
def flat():
    rn=R["inner_radius_mm"]+R["virtual_neutral_factor"]*R["thickness_mm"]
    ba=math.radians(R["bend_angle_deg"])*rn
    l1,l2=R["flange_from_tangent_mm"];ang=R["window"]["end_angle_deg"]
    return dict(rn=rn,ba=ba,length=l1+l2+ba,width=R["width_mm"],x0=l1+R["window"]["start_x"],x1=l1+rn*math.radians(ang),y0=R["width_mm"]/2+R["window"]["y0"],y1=R["width_mm"]/2+R["window"]["y1"],bend_center=l1+ba/2)
def blank():
    wp=cq.Workplane('XZ')
    p=(wp.moveTo(-36,-10).lineTo(0,-10).threePointArc(xz(10,45),xz(10,90)).lineTo(10,28).lineTo(8,28).lineTo(8,0)
         .threePointArc(xz(8,45),xz(8,0)).lineTo(-36,-8).close())
    return p.extrude(20,both=True).val()
def tool_wrap(start=-5,ang=45,width=8,center=0):
    wp=cq.Workplane('XZ',origin=(0,center,0))
    p=(wp.moveTo(start,-11).lineTo(0,-11).threePointArc(xz(11,ang/2),xz(11,ang)).lineTo(*xz(7,ang))
         .threePointArc(xz(7,ang/2),xz(7,0)).lineTo(start,-7).close())
    return p.extrude(width/2,both=True).val()
def make_model(path,mutation="wrapped"):
    s=blank()
    if mutation=="prism":
        xend=xz(10,45)[0];t=cq.Solid.makeBox(xend+5,8,12,cq.Vector(-5,-4,-12))
    elif mutation=="until_tangent":
        t=cq.Solid.makeBox(5,8,5,cq.Vector(-5,-4,-12))
    elif mutation=="wrong_angle":t=tool_wrap(ang=44)
    elif mutation=="shift_width":t=tool_wrap(center=.5)
    elif mutation=="shift_length":t=tool_wrap(start=-4.5,ang=45+.5/8.8*180/math.pi)
    elif mutation=="wrong_width":t=tool_wrap(width=9)
    else:
        assert mutation=="wrapped"
        t=tool_wrap()
    s=s.cut(t)
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
if __name__=="__main__":
    for m in ("wrapped","prism","until_tangent"):
        p=ROOT/("SPURV-0062.step" if m=="wrapped" else f"{m}.step");make_model(p,m)
        s=cq.importers.importStep(str(p)).val()
        print(m,s.Volume(),len(s.Faces()),'removed',blank().Volume()-s.Volume())
        for y in (0,10):
            e=section(s,(0,y,0),(0,1,0));print("cut",y,len(e),list(map(len,loops(e))))
    print(flat())
