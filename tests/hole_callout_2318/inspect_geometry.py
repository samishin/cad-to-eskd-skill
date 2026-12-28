"""Independent actual STEP reimport and analytical cylinder/cone/void witness."""
import math
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder,GeomAbs_Cone,GeomAbs_Plane
from geometry import R
def pos(p):return (p.X(),p.Y(),p.Z())
def close(a,b,t=.00004):return abs(a-b)<t
def axis_xy(a,d):
    assert close(abs(d[2]),1) and close(d[0],0) and close(d[1],0),'not axial surface'
    return a[:2]
def audit_model(path):
    s=cq.importers.importStep(str(path)).val()
    assert s.isValid() and len(s.Solids())==1
    bb=s.BoundingBox();assert all(close(a,b) for a,b in zip((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,120,0,80,0,20)))
    rows=[]
    for f in s.Faces():
        surf=BRepAdaptor_Surface(f.wrapped);t=surf.GetType();b=f.BoundingBox()
        if t==GeomAbs_Cylinder:
            c=surf.Cylinder();z=axis_xy(pos(c.Axis().Location()),pos(c.Axis().Direction()))
            rows.append({'kind':'cyl','xy':z,'radius':c.Radius(),'z_low':b.zmin,'z_high':b.zmax})
        elif t==GeomAbs_Cone:
            c=surf.Cone();z=axis_xy(pos(c.Axis().Location()),pos(c.Axis().Direction()))
            # Radius at low/high stations measured from actual bounding and vertex locations.
            a=pos(c.Axis().Location());d=pos(c.Axis().Direction());angle=abs(c.SemiAngle())
            radius=lambda h:abs(c.RefRadius()+((h-a[2])/d[2])*math.tan(c.SemiAngle()))
            rows.append({'kind':'cone','xy':z,'angle':math.degrees(angle)*2,'z_low':b.zmin,'z_high':b.zmax,'r_low':radius(b.zmin),'r_high':radius(b.zmax)})
        else:assert t==GeomAbs_Plane,'unexpected surface class'
    actual=[]
    def find(kind,xy):
        return sorted([x for x in rows if x['kind']==kind and math.dist(x['xy'],xy)<.00004],key=lambda q:q['z_low'])
    expected_volume=120*80*20;probes=0
    for q in R['holes']:
        t=q['type'];xy=q['center_mm'];r=q['d1_mm']/2;cs=find('cyl',xy);ks=find('cone',xy)
        if t==1:
            exp=[(r,0,20)];cones=[];expected_volume-=math.pi*r*r*20
        elif t==2:
            z=20-q['l1_mm'];h=r/math.tan(math.radians(q['drill_included_angle_deg']/2));exp=[(r,z,20)];cones=[(q['drill_included_angle_deg'],z-h,z,0,r)]
            expected_volume-=math.pi*r*r*(q['l1_mm']+h/3)
        elif t==3:
            z=20-q['l3_mm'];a=q['d2_mm']/2;exp=[(r,0,z),(a,z,20)];cones=[];expected_volume-=math.pi*(r*r*z+a*a*(20-z))
        else:
            a=q['d2_mm']/2;h=(a-r)/math.tan(math.radians(q['phi_deg']/2));z=20-h;exp=[(r,0,z)];cones=[(q['phi_deg'],z,20,r,a)]
            expected_volume-=math.pi*(r*r*z+h*(r*r+r*a+a*a)/3)
        assert len(cs)==len(exp) and len(ks)==len(cones),('addressed surface count',q['id'],cs,ks)
        for c,v in zip(cs,exp):assert all(close(c[k],n) for k,n in zip(('radius','z_low','z_high'),v)),('actual cylinder',q['id'],c,v)
        for c,v in zip(ks,cones):assert all(close(c[k],n) for k,n in zip(('angle','z_low','z_high','r_low','r_high'),v)),('actual cone',q['id'],c,v)
        # Reopened STEP material/void witness independently from face extraction.
        for z in (0.25,4.5,8.5,10.5,12.5,15.5,17.5,19.5):
            rr=None
            for rad,lo,hi in exp:
                if lo<z<hi:rr=rad
            for _,lo,hi,rlo,rhi in cones:
                if lo<z<hi:rr=rlo+(rhi-rlo)*(z-lo)/(hi-lo)
            if rr is None:
                assert s.isInside(cq.Vector(*xy,z),1e-6),'blind floor lost';probes+=1
            else:
                for a in (0,math.pi/2,math.pi,3*math.pi/2):
                    for radius,material in ((rr*.45,False),(rr+.3,True)):
                        p=cq.Vector(xy[0]+radius*math.cos(a),xy[1]+radius*math.sin(a),z)
                        assert s.isInside(p,1e-6)==material,('material probe',q['id'],z,radius);probes+=1
        actual.append({'id':q['id'],'type':t,'center_mm':xy,'cylinders':cs,'cones':ks})
    assert len(rows)==sum(len(q['cylinders'])+len(q['cones']) for q in actual),'unassigned hole surface'
    assert close(s.Volume(),expected_volume,.0006),('volume',s.Volume(),expected_volume)
    assert len(s.Faces())==14,'unexpected plane/cavity topology'
    return s,{'holes':actual,'solid_count':1,'volume_mm3':s.Volume(),'analytical_volume_mm3':expected_volume,'material_void_probes':probes,'actual_reimported':True}
