import math
from geometry import read,views,closed_loops,R,V
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_OUT
from OCP.BRepAdaptor import BRepAdaptor_Surface
def check_model(path):
    s=read(path);b=s.BoundingBox()
    assert all(abs(a-e)<1e-5 for a,e in zip([b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax],[0,160,-25,25,-25,25]))
    c=BRepClass3d_SolidClassifier(s.wrapped)
    def inside(x,y,z):
        c.Perform(gp_Pnt(x,y,z),1e-6);assert c.State() in (TopAbs_IN,TopAbs_OUT)
        return c.State()==TopAbs_IN
    n=0
    for a,b,d in R['axial_cylinders']:
        for x in [a+.12,(a+b)/2,b-.12]:
            for i in range(24):
                t=i*math.pi/12
                for r,expected in [(d/2-.06,True),(d/2+.06,False)]:
                    assert inside(x,r*math.cos(t),r*math.sin(t))==expected,('cylinder',x,r,t)
                    n+=1
    for x in [12,129.8,130.2,159.7]:
        for i in range(24):
            t=i*math.pi/12
            for r,ex in [(5.9,x<130),(6.1,True)]:
                assert inside(x,r*math.cos(t),r*math.sin(t))==ex,('bore',x,r,t)
                n+=1
    # Actual cylindrical radius and axial extents independently measured from imported surface.
    cyl=[]
    for f in s.Faces():
        if f.geomType()=='CYLINDER':
            a=BRepAdaptor_Surface(f.wrapped);cc=a.Cylinder();r=cc.Radius();axis=cc.Axis();p=axis.Location();d=axis.Direction();bb=f.BoundingBox()
            assert abs(abs(d.X())-1)<1e-7 and abs(p.Y())<1e-7 and abs(p.Z())<1e-7
            cyl.append((round(bb.xmin,5),round(bb.xmax,5),round(r,5)))
    assert sorted(cyl)==sorted([(a,b,d/2) for a,b,d in R['axial_cylinders']]+[(130,160,6)])
    vol=math.pi*(sum((b-a)*(d/2)**2 for a,b,d in R['axial_cylinders'])-30*36)
    assert abs(s.Volume()-vol)<1e-5
    # Check treatment address separately: every interval on actual radius25 and relief outside ranges.
    zones=[]
    for q in R['zones']:
        assert q['entire_circumference'] and q['diameter_mm']==50
        for a,b in q['intervals_mm']:
            assert any(r==25 and aa<=a<b<=bb for aa,bb,r in cyl)
            for x in [a+.1,(a+b)/2,b-.1]:
                for i in range(24):
                    t=i*math.pi/12
                    assert inside(x,24.99*math.cos(t),24.99*math.sin(t))
                    assert not inside(x,25.01*math.cos(t),25.01*math.sin(t));n+=2
            zones.append([q['address'],a,b])
    for i in range(24):
        t=i*math.pi/12
        assert not inside(59,24.99*math.cos(t),24.99*math.sin(t));n+=1
    g=views(s);cut=g[2];loops=closed_loops(cut['section'])
    assert len(loops)==1 and abs(cut['remaining_volume_mm3']-vol/2)<1e-5
    return s,{'solid_count':1,'volume_mm3':s.Volume(),'actual_cylinders':sorted(cyl),'actual_classification_probes':n,'treatment_geometry_intervals':zones,'cut_loops':len(loops),'remaining_volume_mm3':cut['remaining_volume_mm3']}
if __name__=='__main__':
    from geometry import ROOT
    print(check_model(ROOT/'SPURV-0249.step')[1])
