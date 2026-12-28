"""Limited two distinct PCD patterns, exact cylinder topology + measured axial planar section."""
import argparse,hashlib,json,math,sys
from pathlib import Path
from math import hypot,atan2,degrees,sin,cos,radians,dist,pi
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(s):raise ValueError('POLAR_LIVE: '+s)
def near(a,b,t=2e-6):return abs(a-b)<t
def rounded(x,n=6):return round(x,n)
def group(points,diam):
    N=len(points)
    if N not in (4,6,8):fail('Количество в группе вне 4/6/8.')
    radii=[hypot(*p) for p in points];r=sum(radii)/N
    if max(abs(x-r) for x in radii)>1e-5:fail('Разные радиусы окружности центров.')
    r=round(r,3)
    angles=[degrees(atan2(y,x))%360 for x,y in points];step=360/N
    signed=[(a+180)%360-180 for a in angles]
    phase=min(signed,key=abs)
    if not 8<=abs(phase)<=step/2-3:fail('Неоднозначный/слишком близкий к разрезу угловой адрес.')
    phase=round(phase,3)
    expected=[(r*cos(radians(phase+k*step)),r*sin(radians(phase+k*step))) for k in range(N)]
    used=set()
    for i,p in enumerate(expected):
        hits=[j for j,q in enumerate(points) if dist(p,q)<1e-5 and j not in used]
        if len(hits)!=1:fail('Неравномерный шаг, лишнее или пропущенное отверстие.')
        used.add(hits[0])
    return {'diameter_mm':diam,'pcd_mm':2*r,'count':N,'phase_deg':phase,'step_deg':step,'centers_mm':[[round(x,6),round(y,6)] for x,y in expected]}
def read(path,lib):
    before=sha(path);sys.path.insert(0,str(lib));import FreeCAD,Part
    V=FreeCAD.Vector;body=Part.read(str(path))
    if not body.isValid() or len(body.Solids)!=1 or len(body.Faces)!=len(body.Solids[0].Faces):fail('Один валидный солид без лишней геометрии.')
    t=round(body.BoundBox.ZLength,6)
    if not 16<=t<=20 or not near(body.BoundBox.ZMin,0):fail('Толщина/ориентация за проверенными границами.')
    cyl=[];planes=[]
    for f in body.Faces:
        a=f.Surface
        if isinstance(a,Part.Plane):
            if not near(abs(a.Axis.z),1) or not any(near(f.CenterOfMass.z,z) for z in (0,t)):fail('Неподдерживаемая плоскость.')
            planes.append(round(f.CenterOfMass.z,6));continue
        if not isinstance(a,Part.Cylinder) or not near(abs(a.Axis.z),1) or not near(f.BoundBox.ZMin,0) or not near(f.BoundBox.ZMax,t):fail('Только сквозные параллельные цилиндры.')
        r=round(a.Radius,6);x,y=round(a.Center.x,8),round(a.Center.y,8)
        if abs(f.Area-2*pi*r*t)>1e-4:fail('Неполная цилиндрическая поверхность.')
        cyl.append((r,x,y))
    if sorted(planes)!=[0,t] or len(cyl)!=len(set(cyl)):fail('Неполные торцы/дубли поверхностей.')
    centr=[c for c in cyl if hypot(c[1],c[2])<1e-6]
    if len(centr)!=2:fail('Не найдены ровно две соосные поверхности.')
    R,b=sorted([c[0] for c in centr],reverse=True)
    if not 68<=R<=72 or not 14<=b<=17:fail('Наружный диаметр/расточка вне ограниченного А2.')
    off=[c for c in cyl if c not in centr];by={}
    for r,x,y in off:by.setdefault(r,[]).append((x,y))
    single=[(r,p[0]) for r,p in by.items() if len(p)==1]
    if len(by)!=3 or len(single)!=1:fail('Нужны два разных диаметра групп и один отдельный установочный цилиндр.')
    pr,pin=single[0]
    if not 2<=pr<=3 or not 20<=pin[0]<=24 or not near(pin[1],0):fail('Установочное отверстие положительного X и центр оси Y=0.')
    groups=sorted([group(p,2*r) for r,p in by.items() if r!=pr],key=lambda q:q['pcd_mm'])
    if len(groups)!=2:fail('Две группы обязательны.')
    inner,outer=groups
    if not 60<=inner['pcd_mm']<=68 or not 94<=outer['pcd_mm']<=106 or not 5.5<=inner['diameter_mm']<=7 or not 7.5<=outer['diameter_mm']<=9 or inner['count']!=4 or outer['count'] not in (6,8):fail('PCD/диаметр/численность вне узкой компоновки.')
    if not outer['phase_deg']>0 or not inner['phase_deg']<0:fail('Ориентация фазы: внешний плюс, внутренний минус; иные ручные.')
    if any(abs(v-round(v,2))>1e-6 for v in [2*R,2*b,t,2*pr,pin[0],*(v for q in groups for v in (q['pcd_mm'],q['diameter_mm'],q['phase_deg']))]):fail('Номиналы до 2 десятичных знаков.')
    # All holes outside the cut ray except centered bore and unique pin; no overlapping real holes.
    for q in groups:
        if min(abs(y)-q['diameter_mm']/2 for x,y in q['centers_mm'])<2:fail('Отверстие группы задевает линию полного разреза.')
    cuts=[(b,0,0),*off]
    for i,(r,x,y) in enumerate(cuts):
        if R-hypot(x,y)-r<3:fail('Малая периферийная перемычка.')
        for rr,xx,yy in cuts[i+1:]:
            if hypot(x-xx,y-yy)-r-rr<1.5:fail('Недостаточная номинальная перемычка.')
    target=Part.makeCylinder(R,t)
    for r,x,y in cuts:target=target.cut(Part.makeCylinder(r,t,V(x,y,0)))
    delta=max(abs(target.cut(body).Volume),abs(body.cut(target).Volume))
    volume=pi*t*(R*R-sum(r*r for r,_,_ in cuts))
    if delta>1e-5 or abs(body.Volume-volume)>1e-5:fail('Независимая BRep/аналитическая сверка.')
    poly=Part.Face(Part.makePolygon([V(x,0,z) for x,z in [(-R-1,-1),(R+1,-1),(R+1,t+1),(-R-1,t+1),(-R-1,-1)]]))
    sect=body.common(poly);lines=sorted([sorted([round(v.Point.x,6),round(v.Point.z,6)] for v in e.Vertexes) for e in sect.Edges])
    intervals=[(-R,-b),(b,pin[0]-pr),(pin[0]+pr,R)]
    expected=sorted([sorted([list(a),list(c)]) for x,y in intervals for a,c in zip([(x,0),(y,0),(y,t),(x,t)],[(y,0),(y,t),(x,t),(x,0)])])
    if len(lines)!=12 or lines!=expected:fail('Реальный разрез не совпал с тремя материальными полосами.')
    if sha(path)!=before:fail('STEP изменён.')
    return {'status':'verified_geometry','step_sha256':before,'outer_diameter_mm':2*R,'bore_diameter_mm':2*b,'thickness_mm':t,'pin_diameter_mm':2*pr,'pin_radius_mm':pin[0],'groups':{'G1':outer,'G2':inner},'section_edges_xz':lines,'section_intervals_x':intervals,'analytic_volume_mm3':volume,'CAD_volume_mm3':body.Volume,'BRep_delta_mm3':delta,'normal':'view_from_positive_Z; pin ray +X; angles CCW'}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);p=a.parse_args()
    try:print(json.dumps(read(p.step,p.freecad_lib),ensure_ascii=False))
    except (ValueError,RuntimeError,OSError) as exc:a.exit(2,str(exc)+'\n')
