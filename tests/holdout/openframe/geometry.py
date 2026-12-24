"""Diagnostic only; read real original STEP without modification."""
import sys,json,math
from pathlib import Path
sys.path.insert(0,"/usr/lib/freecad/lib")
import FreeCAD as A,Part as P
V=A.Vector
def near(a,b,t=1e-5):return abs(a-b)<t
def roundv(x):return round(x,6)
def circ_sections(s,x):
    sect=s.section(P.makePlane(200,200,V(x,-100,-50),V(1,0,0),V(0,1,0)))
    hits=[e for e in sect.Edges if isinstance(e.Curve,P.Circle) and e.Curve.Radius>10]
    keys={(roundv(e.Curve.Center.y),roundv(e.Curve.Center.z),roundv(e.Curve.Radius)) for e in hits}
    assert len(keys)==1
    cy,cz,r=keys.pop()
    if abs(x)==64:assert abs(sum(e.Length for e in hits)-math.tau*r)<1e-4
    return cy,cz,r
def read(n):
    s=P.read(n);assert s.isValid() and len(s.Solids)==1
    b=s.optimalBoundingBox(False,False)
    planar=[f for f in s.Faces if isinstance(f.Surface,P.Plane) and f.BoundBox.ZLength<1e-6]
    data={"solid_count":1,"faces":len(s.Faces),"volume_mm3":s.Volume,
          "bbox":[roundv(v) for v in (b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)]}
    if not n.endswith('BP.stp'):
        assert near(b.ZMin,-5) and any(near(f.BoundBox.ZMin,0) and f.Area>1000 for f in planar)
        assert any(near(f.BoundBox.ZMin,b.ZMax) and f.Area>500 for f in planar)
        hits=[circ_sections(s,x) for x in (-64,-60,60,64)]
        assert len(set(hits))==1
        data.update(height_mm=roundv(b.ZMax),port_diameter_mm=2*hits[0][2],port_axis_z_mm=hits[0][1],
                    ports_at_x_mm=[-64,-60,60,64])
        # These are spans of trimmed cylindrical faces, not a drilling depth.
        walls=[f for f in s.Faces if isinstance(f.Surface,P.Cylinder) and near(f.Surface.Radius,hits[0][2])
               and near(abs(f.Surface.Axis.x),1)]
        assert len(walls)==2
        data['port_wall_x_ranges']=[(roundv(f.BoundBox.XMin),roundv(f.BoundBox.XMax)) for f in walls]
    else:
        centers={(x,y) for x in (-75,75) for y in (-75,75)}
        sections={}
        for z,r in ((.25,3.5),(1,3.25),(5.25,3.25),(5.75,5.4),(11.25,5.4),(11.75,5.65)):
            edges=s.section(P.makePlane(300,300,V(-150,-150,z))).Edges
            hits={(roundv(e.Curve.Center.x),roundv(e.Curve.Center.y)):roundv(e.Curve.Radius)
                  for e in edges if isinstance(e.Curve,P.Circle) and near(abs(e.Curve.Center.x),75)
                  and near(abs(e.Curve.Center.y),75)}
            assert set(hits)==centers and all(near(v,r) for v in hits.values()),(z,hits)
            sections[str(z)]=list(hits.values())
        # Four shoulders, each one planar annulus between the two coaxial bores.
        shoulders=[f for f in planar if near(f.BoundBox.ZMin,5.5) and near(f.Area,math.pi*(5.4**2-3.25**2))]
        assert len(shoulders)==4
        assert {(roundv(f.CenterOfMass.x),roundv(f.CenterOfMass.y)) for f in shoulders}==centers
        assert any(near(f.BoundBox.ZMin,12) and f.Area>1000 for f in planar)
        for rad,z0,z1 in ((3.25,.5,5.5),(5.4,5.5,11.5)):
            walls=[f for f in s.Faces if isinstance(f.Surface,P.Cylinder) and
                   near(f.Surface.Radius,rad) and near(abs(f.Surface.Axis.z),1) and
                   near(abs(f.Surface.Center.x),75) and near(abs(f.Surface.Center.y),75)]
            assert len(walls)==4
            assert {(roundv(f.Surface.Center.x),roundv(f.Surface.Center.y)) for f in walls}==centers
            assert all(near(f.BoundBox.ZMin,z0) and near(f.BoundBox.ZMax,z1) for f in walls)
        for z0,z1 in ((0,.5),(11.5,12)):
            cones=[f for f in s.Faces if isinstance(f.Surface,P.Cone) and
                   near(abs(f.Surface.Center.x),75) and near(abs(f.Surface.Center.y),75) and
                   near(f.BoundBox.ZMin,z0) and near(f.BoundBox.ZMax,z1)]
            assert len(cones)==4
            assert {(roundv(f.Surface.Center.x),roundv(f.Surface.Center.y)) for f in cones}==centers
        outer=[f for f in s.Faces if isinstance(f.Surface,P.Cylinder) and near(f.Surface.Radius,125)
               and near(abs(f.Surface.Axis.z),1) and near(f.Surface.Center.x,0) and near(f.Surface.Center.y,0)]
        assert len(outer)==4
        data.update(pitch_xy_mm=[150,150],through_diameter_mm=6.5,recess_diameter_mm=10.8,
          shoulder_z_mm=5.5,mouth_z_mm=12,recess_depth_mm=6.5,straight_recess_wall_mm=6,
          sections=sections,od_mm=2*outer[0].Surface.Radius,bbox_width_mm=b.XLength)
    return data
if __name__=="__main__":
 print(json.dumps({n:read(n+'.stp') for n in ('OF-LL-65','OF-LL-80','OF-LL-BP')},indent=2))
