"""Independent reconstructed analytic areas, topology, curve/floor/window witnesses; not functional tests."""
from geometry import ROOT,read,sha,V
import math,cadquery as cq
def need(b,msg):
    if not b:raise AssertionError(msg)
def eq(x,y,t=1e-5):return abs(x-y)<t
def curve_int(r,a,b):
    f=lambda y:(y*math.sqrt(r*r-y*y)+r*r*math.asin(y/r))/2
    return f(b)-f(a)
def analytic():
    # Areas: left and right = integral(sqrt(78²-y²)-42), middle = integral(208-2sqrt(84²-y²)).
    side=curve_int(78,-30,30)-42*60;mid=208*60-2*curve_int(84,-30,30)
    # First wall thickness along X varies with Y. Its entire width removed from z20..30 only where |y|<5.
    win=10*(curve_int(84,-5,5)-curve_int(78,-5,5))
    return side,mid,win,140*80*44-side*(44-8)-mid*(44-16)-side*(44-24)-win
def audit(path):
    before=sha(path);s=read(path);b=s.BoundingBox()
    need(all(eq(x,y) for x,y in zip((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-70,70,-40,40,0,44))),'outer dimensions')
    side,mid,win,volume=analytic();need(eq(s.Volume(),volume,1e-4),('independent volume',s.Volume(),volume))
    # Cylindrical vertical curved boundaries; split window may subdivide one face, actual occurrence count checked after first real import.
    found=[]
    for f in s.Faces():
        if f.geomType()=='CYLINDER':
            c=f._geomAdaptor().Cylinder();q=c.Axis().Location();v=c.Axis().Direction();b=f.BoundingBox()
            need(abs(v.Z())>.999999,'vertical axis');found.append((c.Radius(),q.X(),q.Y(),b.zmin,b.zmax))
    targets=[(78,-104,0,8,44),(84,-104,0,16,44),(84,104,0,16,44),(78,104,0,24,44)]
    need(all(any(all(eq(x,y) for x,y in zip(a,z)) for a in found) for z in targets),('four curved wall addresses',found))
    flats=[]
    for f in s.Faces():
        if f.geomType()=='PLANE':
            b=f.BoundingBox()
            if abs(f.normalAt().z)>.999999 and eq(b.zmin,b.zmax):flats.append((b.zmin,f.Area(),f.normalAt().z))
    for z,area,normal in [(8,side,1),(16,mid,1),(24,side,1),(20,win/10,1),(30,win/10,-1)]:
        need(any(eq(a,z) and eq(b,area,1e-4) and eq(c,normal) for a,b,c in flats),('physical plane and area',z,area))
    # Actual void complement blank; exactly two resulting connected areas, union pocket1+2 and isolated pocket3.
    blank=cq.Solid.makeBox(140,80,44,V(-70,-40,0));void=blank.cut(s).clean().Solids()
    need(len(void)==2,'exact two connected void components')
    left=next(q for q in void if q.isInside(V(-45,0,40),1e-6));right=next(q for q in void if q.isInside(V(45,0,40),1e-6))
    need(left.isInside(V(0,0,40),1e-6) and not right.isInside(V(0,0,40),1e-6),'actual mapping component 1+2, component 3')
    need(eq(left.Volume(),side*36+mid*28+win,1e-4) and eq(right.Volume(),side*20,1e-4),'component volumes')
    n=0
    def probe(q,mat):
        nonlocal n
        need(s.isInside(V(*q),1e-6)==mat,('material/void',q,mat));n+=1
    for x,z in [(-45,8),(0,16),(45,24)]:
        for y in (-25,-15,0,15,25):
            for d,m in [(-.1,True),(.1,False)]:probe((x,y,z+d),m)
    # Window exactly through first wall at 10x10 projection; actual planar lip witnesses, all other relevant stations retained.
    for y in (-29,-20,-6,-5.1,-4.9,0,4.9,5.1,6,20,29):
      x0=-104+math.sqrt(78**2-y*y);x1=-104+math.sqrt(84**2-y*y)
      xx0=104-math.sqrt(84**2-y*y);xx1=104-math.sqrt(78**2-y*y)
      for z in (18,19.9,20.1,25,29.9,30.1,32,40,43):
        for a,b in [(x0,x1),(xx0,xx1)]:
            xc=(a+b)/2
            probe((xc,y,z),not(a<0 and abs(y)<5 and 20<z<30))
        if abs(y)<5 and 20<z<30:
            for j in range(1,10):probe((x0+(x1-x0)*j/10,y,z),False)
    need(before==sha(path),'input stable')
    return s,{'solid_volume_mm3':s.Volume(),'analytic_volume_mm3':volume,'pocket_side_area':side,'middle_area':mid,'window_volume':win,'cylinders':found,'horizontal_planar_faces':flats,'connected_void_components':2,'void_component_volumes':[left.Volume(),right.Volume()],'material_void_probes':n}
