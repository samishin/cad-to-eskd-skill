"""Independent geometry-only gate for a limited conical sleeve; control plane optional."""
import argparse,hashlib,json,math,sys
from fractions import Fraction as F
from pathlib import Path
KEYS=('depth','flange_length','length','flange','bore','counter','cone_start','cone_end')
LIMITS=((5,8),(8,11),(44,51),(56,60),(14,18),(22,26),(39,43),(35,39))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(reason):raise ValueError('CONE_LIVE_GEOMETRY: '+reason)
def near(a,b,t=2e-6):return abs(a-b)<t
def exact_taper(g):
    d,h,H,R,b,c,r0,r1=map(lambda x:F(str(x)),g['size'])
    return (r0-r1)/(H-h)
def layout(g):
    z,h,H,R,b,c,a,e=g['size']
    if any(not l<=v<=u or abs(v-round(v,2))>1e-6 for v,(l,u) in zip(g['size'],LIMITS)):fail('Номиналы вне ограниченного А2 или более 2 десятичных знаков.')
    if not (h-z>=1.5 and R-a>=10 and c-b>=4 and a-e>=2 and e-b>=12):fail('Ступени/стенка вне проверяемой компоновки.')
    ratio=exact_taper(g);inv=1/ratio
    if not 8<=inv<=20 or (inv*100).denominator!=1:fail('Поддерживается точное 1:n, 8≤n≤20, не более двух десятичных знаков.')
    return {'profile':'conical_sleeve','bounds_mm':dict(zip(KEYS,LIMITS)),'nominal_precision_decimals':2,'control_plane_layout_mm':[15,30],'cone_ratio_denominator':float(inv),'axis':'Z, X=Y=0; base z=0, reducing radius toward +Z'}
def read(path,lib,plane=None):
    before=sha(path);sys.path.insert(0,str(lib));import FreeCAD,Part
    V=FreeCAD.Vector
    body=Part.read(str(path))
    if not body.isValid() or len(body.Solids)!=1:fail('Нужно одно валидное тело.')
    solid=body.Solids[0]
    if len(body.Faces)!=len(solid.Faces) or len(body.Edges)!=len(solid.Edges) or len(body.Vertexes)!=len(solid.Vertexes):fail('Лишняя оболочка/свободная геометрия.')
    if len(body.Faces)!=8:fail('Ожидаются ровно три цилиндра, один конус и четыре кольцевых торца.')
    q=lambda x:round(float(x),8)
    cylinders=[];cones=[];planes=[]
    for f in body.Faces:
        a=f.Surface;lo,hi=q(f.BoundBox.ZMin),q(f.BoundBox.ZMax)
        if isinstance(a,Part.Plane):
            if abs(abs(a.Axis.z)-1)>1e-8 or not near(lo,hi):fail('Наклонный/неплоский торец.')
            n=f.normalAt(0,0);planes.append((lo,q(n.z),q(f.Area/math.pi)));continue
        if not isinstance(a,(Part.Cylinder,Part.Cone)) or abs(abs(a.Axis.z)-1)>1e-8 or q(a.Center.x)!=0 or q(a.Center.y)!=0:fail('Лишняя поверхность или несоосность.')
        if isinstance(a,Part.Cylinder):cylinders.append((q(a.Radius),lo,hi))
        else:
            ends=[(q(p.Point.z),q(p.Point.x**2+p.Point.y**2)) for p in f.Vertexes]
            low=[r for z,r in ends if z==lo];high=[r for z,r in ends if z==hi]
            if not low or not high:fail('Не определены круговые торцы конуса.')
            r0,r1=q(min(low)**.5),q(min(high)**.5)
            if not near(abs(math.tan(a.SemiAngle)),(r0-r1)/(hi-lo)):fail('Угол аналитического конуса не совпал с его торцами.')
            cones.append((lo,hi,r0,r1,q(abs(a.SemiAngle))))
    if len(cylinders)!=3 or len(cones)!=1 or len(planes)!=4:fail('Неверные типы поверхностей.')
    (b,b0,H),(c,c0,z),(R,R0,h)=sorted(cylinders);lo,hi,r0,r1,angle=cones[0]
    if not (b0==z and c0==R0==0 and lo==h and hi==H and 0<z<h<H and 0<b<c<r1<r0<R):fail('Не подтверждены ступени и направление конуса.')
    expected=[(0,-1,R*R-c*c),(z,-1,c*c-b*b),(h,1,R*R-r0*r0),(H,1,r1*r1-b*b)]
    if not all(sum(all(near(x,y,1e-5) for x,y in zip(p,e)) for p in planes)==1 for e in expected):fail('Не совпали площади/ориентации торцов.')
    rebuilt=Part.makeCylinder(R,h).fuse(Part.makeCone(r0,r1,H-h,V(0,0,h))).cut(Part.makeCylinder(b,H)).cut(Part.makeCylinder(c,z)).removeSplitter()
    difference=max(abs(body.cut(rebuilt).Volume),abs(rebuilt.cut(body).Volume))
    if difference>1e-6:fail('Не совпало полное BRep-тело.')
    analytic=math.pi*(R*R*h+(H-h)*(r0*r0+r0*r1+r1*r1)/3-c*c*z-b*b*(H-z))
    if abs(body.Volume-analytic)>1e-5:fail('Не совпал независимый аналитический объём.')
    rect=[V(x,0,k) for x,k in ((-R-2,-1),(R+2,-1),(R+2,H+1),(-R-2,H+1),(-R-2,-1))]
    sec=body.common(Part.Face(Part.makePolygon(rect)))
    def canon(w):
        p=[(q(k.Point.z),q(k.Point.x)) for k in w.OrderedVertexes]
        return min(tuple(a[i:]+a[:i]) for a in (p,p[::-1]) for i in range(len(p)))
    wires=sorted(canon(w) for w in sec.Wires)
    if list(map(len,wires))!=[8,8]:fail('Не подтверждены две восьмивершинные области истинного разреза.')
    out={'status':'verified_geometry','size':[z,h,H,2*R,2*b,2*c,2*r0,2*r1],'section':wires,'step_sha256':before,'axial_cylinders':cylinders,'analytic_cone':{'z_range_mm':[lo,hi],'radius_range_mm':[r0,r1],'semi_angle_rad':angle},'plane_witnesses':planes,'BRep_max_difference_mm3':difference,'analytic_volume_mm3':analytic,'CAD_volume_mm3':body.Volume}
    out['live_layout']=layout(out);ratio=exact_taper(out);out['nominal_taper_ratio']=str(ratio)
    if plane is not None:
        p=F(str(plane))
        if not (max(F(15),F(str(h))+5)<=p<=min(F(30),F(str(H))-5)) or (p*100).denominator!=1:fail('Контрольное сечение вне допустимой компоновки.')
        section=body.section(Part.makePlane(2*R+4,2*R+4,V(-R-2,-R-2,float(p))))
        if len(section.Edges)!=2 or not all(isinstance(e.Curve,Part.Circle) for e in section.Edges):fail('В заданном сечении нет двух кругов.')
        rr=sorted(q(e.Curve.Radius) for e in section.Edges)
        if not all(q(e.Curve.Center.x)==q(e.Curve.Center.y)==0 and near(e.Curve.Center.z,float(p)) for e in section.Edges):fail('Сечение не на заданной плоскости/оси.')
        actual=F(str(2*r0))-(p-F(str(h)))*ratio
        if not near(rr[0],b) or not near(2*rr[1],float(actual)):fail('Измеренный диаметр не совпал с аналитикой.')
        if (actual*1000).denominator!=1:fail('Диаметр в сечении не представляется точно с 3 знаками; ручная ветка.')
        out['control']={'plane_from_flange_mm':float(p),'diameter_at_plane_mm':float(actual),'part_section_circle_radii_mm':rr}
    if sha(path)!=before:fail('STEP изменился при проверке.')
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',type=Path);p.add_argument('--freecad-lib',type=Path,required=True);p.add_argument('--control-plane',type=float)
    a=p.parse_args()
    try:print(json.dumps(read(a.step,a.freecad_lib,a.control_plane),ensure_ascii=False))
    except (ValueError,OSError,TypeError,RuntimeError) as e:p.exit(2,str(e)+'\n')
