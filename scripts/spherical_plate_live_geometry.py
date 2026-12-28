"""Constrained clipped plate; independent FreeCAD extraction, reconstruction and analytic volume."""
import argparse,hashlib,json,math,sys
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(s):raise ValueError('SPHERICAL_PLATE: '+s)
def eq(a,b,t=2e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def n(x):
    if not math.isfinite(x):fail('Не конечный номинал.')
    v=round(x,4)
    if abs(x-v)>2e-5:fail('Неподдерживаемая точность номинала.')
    return 0. if v==0 else v
def read(step,lib):
    before=sha(step);sys.path.insert(0,str(lib));import FreeCAD,Part
    V=FreeCAD.Vector;body=Part.read(str(step));single=body
    while single.ShapeType in ('Compound','CompSolid'):
        ch=single.childShapes()
        if len(ch)!=1:fail('Лишняя геометрия/корни.')
        single=ch[0]
    if single.ShapeType!='Solid' or len(body.Solids)!=1 or not body.isValid():fail('Требуется одно валидное тело.')
    bb=body.BoundBox;L=n(bb.XMax-bb.XMin);W=n(bb.YMax-bb.YMin);T=n(bb.ZMax)
    if not eq((bb.XMin,bb.XMax,bb.YMin,bb.YMax,bb.ZMin),(-L/2,L/2,-W/2,W/2,0)) or not(88<=L<=94 and 66<=W<=72 and 17<=T<=20):fail('Габарит/центр/ноль вне А2.')
    cyl=[];cones=[];planes=[];sph=[]
    def bounds(f):
        b=f.BoundBox;return [round(x,6) for x in (b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)]
    for f in body.Faces:
        a=f.Surface;bb=bounds(f)
        if isinstance(a,Part.Plane):planes.append({'bbox':bb,'area':f.Area})
        elif isinstance(a,Part.Cylinder):
            if abs(abs(a.Axis.z)-1)>1e-6:fail('Наклонная ось.')
            cyl.append({'r':n(a.Radius),'x':n(a.Center.x),'y':n(a.Center.y),'z0':round(bb[4],6),'z1':round(bb[5],6),'area':f.Area})
        elif isinstance(a,Part.Cone):
            if abs(abs(a.Axis.z)-1)>1e-6:fail('Наклонная зенковка.')
            # Reference radius position can differ after STEP translation; apex is invariant.
            cones.append({'x':n(a.Center.x),'y':n(a.Center.y),'angle_deg':n(2*abs(math.degrees(a.SemiAngle))),'apex_z':float(a.Apex.z),'z0':round(bb[4],6),'z1':round(bb[5],6),'area':f.Area})
        elif isinstance(a,Part.Sphere):
            sph.append({'r':n(a.Radius),'x':n(a.Center.x),'y':n(a.Center.y),'z':n(a.Center.z),'z0':round(bb[4],6),'z1':round(bb[5],6),'area':f.Area})
        else:fail('Неизвестная поверхность.')
    if len(cyl)!=4 or len(cones)!=3 or len(planes)!=8 or len(sph)!=1 or len(body.Faces)!=16:fail('Не совпал набор 16 аналитических граней.')
    sp=sph[0];r=sp['r'];sx,sy=sp['x'],sp['y'];seat_cyl=[c for c in cyl if c['x']==sx and c['y']==sy]
    if len(seat_cyl)!=1:fail('Сфера и ступень должны быть соосны.')
    sc=seat_cyl[0];zc=sc['z0'];D=2*sc['r'];step_depth=n(T-zc);dep=n(zc-sp['z0'])
    if not(-9<=sx<=-7 and sy==0 and 42<=D<=46 and 3.5<=step_depth<=4.5 and 17<=r<=19 and 4.5<=dep<=5.5 and sc['z1']==T and sp['z1']==zc and eq((sp['z'],),(zc+r-dep,))):fail('Сфера/ступень вне поддержанного класса.')
    mouth=math.sqrt(2*r*dep-dep**2)
    if abs(sp['area']-2*math.pi*r*dep)>1e-4 or abs(sc['area']-2*math.pi*D/2*step_depth)>1e-4 or mouth>=D/2:fail('Сферическая/цилиндрическая поверхность неполная.')
    # The clipped +X,+Y corner is measured from the right side termination.
    right=[p for p in planes if eq(p['bbox'][:2],(L/2,L/2))]
    if len(right)!=1:fail('Не определена правая грань.')
    cut=n(W/2-right[0]['bbox'][3])
    if not 10<=cut<=13:fail('Скошенный угол вне класса.')
    rest=[c for c in cyl if c!=sc];ports=[]
    for c in rest:
        k=[a for a in cones if a['x']==c['x'] and a['y']==c['y']]
        if len(k)!=1:fail('Неоднозначная ось зенковки.')
        a=k[0];ang=a['angle_deg']
        if not 0<ang<180:fail('Угол конуса вне (0,180).')
        h=T-a['z0'];rr=n(c['r']+h*math.tan(math.radians(ang/2)))
        if not (c['z0']==0 and c['z1']==a['z0'] and a['z1']==T and c['r']>0 and h>0 and rr>c['r']):fail('Несквозное/несоосное отверстие.')
        if abs(a['apex_z']-(a['z0']-c['r']/math.tan(math.radians(ang/2))))>2e-5 or abs(c['area']-2*math.pi*c['r']*c['z1'])>1e-4 or abs(a['area']-math.pi*(rr+c['r'])*math.hypot(rr-c['r'],h))>1e-4:fail('Конус/цилиндр не охватывает полную окружность.')
        x,y=c['x'],c['y']
        if 29<=x<=31 and -24<=y<=-22:k='K1';ok=5.5<=2*c['r']<=7 and 13<=2*rr<=15 and ang==90
        elif 27<=x<=29 and 16<=y<=18:k='K2';ok=7.5<=2*c['r']<=9 and 17<=2*rr<=19 and ang==90
        elif -34<=x<=-32 and -24<=y<=-22:k='K3';ok=4.5<=2*c['r']<=6 and 10<=2*rr<=12 and ang==120
        else:fail('Адрес отверстия вне схемы.')
        if not ok:fail('Диаметр/угол зенковки вне ограниченного класса.')
        ports.append({'id':k,'x':x,'y':y,'bore':2*c['r'],'sink':2*rr,'angle_deg':ang,'derived_depth':round((rr-c['r'])/math.tan(math.radians(ang/2)),8)})
    ports.sort(key=lambda q:q['id'])
    if [q['id'] for q in ports]!=['K1','K2','K3'] or ports[0]['y']!=ports[2]['y']:fail('К1 и К3 должны лежать на общей секущей плоскости.')
    # Independent analytic plane areas and bounds.
    base=L*W-cut*cut/2;ex=[([-L/2,L/2,-W/2,-W/2,0,T],L*T),([-L/2,-L/2,-W/2,W/2,0,T],W*T),([L/2,L/2,-W/2,W/2-cut,0,T],(W-cut)*T),([-L/2,L/2-cut,W/2,W/2,0,T],(L-cut)*T),([L/2-cut,L/2,W/2-cut,W/2,0,T],cut*T*math.sqrt(2)),([-L/2,L/2,-W/2,W/2,0,0],base-math.pi*sum((p['bore']/2)**2 for p in ports)),([-L/2,L/2,-W/2,W/2,T,T],base-math.pi*((D/2)**2+sum((p['sink']/2)**2 for p in ports))),([sx-D/2,sx+D/2,-D/2,D/2,zc,zc],math.pi*((D/2)**2-mouth**2))]
    if not all(any(eq(a,p['bbox']) and abs(b-p['area'])<1e-4 for p in planes) for a,b in ex):fail('Не совпали восемь независимых плоскостей.')
    poly=[(-L/2,-W/2),(L/2,-W/2),(L/2,W/2-cut),(L/2-cut,W/2),(-L/2,W/2)]
    expected=Part.Face(Part.makePolygon([V(x,y,0) for x,y in poly+poly[:1]])).extrude(V(0,0,T))
    expected=expected.cut(Part.makeCylinder(D/2,step_depth+1,V(sx,0,zc))).cut(Part.makeSphere(r,V(sx,0,zc+r-dep)))
    volume=base*T-math.pi*(D/2)**2*step_depth-math.pi*dep**2*(r-dep/3)
    for p in ports:
        x,y=p['x'],p['y'];u,v=p['bore']/2,p['sink']/2
        # Derive exact cone depth from radii/angle, not rounded axial length.
        h=(v-u)/math.tan(math.radians(p['angle_deg']/2));z=T-h
        expected=expected.cut(Part.makeCylinder(u,T+2,V(x,y,-1))).cut(Part.makeCone(u,v,h,V(x,y,z)))
        volume-=math.pi*u*u*z+math.pi*h*(u*u+u*v+v*v)/3
    expected=expected.removeSplitter();delta=[body.cut(expected).Volume,expected.cut(body).Volume]
    if not expected.isValid() or max(map(abs,delta))>1e-5:fail('Независимая BRep реконструкция не совпала.')
    if abs(body.Volume-volume)>1e-4:fail('Независимый объём не совпал.')
    sections=[]
    for y in (0.,ports[0]['y'],ports[1]['y']):
        pts=[V(x,y,z) for x,z in [(-L/2-1,-1),(L/2+1,-1),(L/2+1,T+1),(-L/2-1,T+1),(-L/2-1,-1)]]
        cut_shape=body.common(Part.Face(Part.makePolygon(pts)))
        if not cut_shape.Faces or any(len(f.Wires)!=1 for f in cut_shape.Faces):fail('Неподдерживаемый разрез.')
        sections.append({'offset_y_mm':y,'area_mm2':cut_shape.Area,'material_faces':len(cut_shape.Faces)})
    if sha(step)!=before:fail('STEP changed.')
    return {'status':'verified_geometry','step_sha256':before,'size_mm':{'length':L,'width':W,'thickness':T,'corner_cut':cut,'corner_angle_deg':45.},'seat':{'x':sx,'y':sy,'step_d':D,'step_depth':step_depth,'sphere_r':r,'sphere_depth':dep},'ports':ports,'sections':sections,'BRep_delta_mm3':delta,'analytic_volume_mm3':volume,'CAD_volume_mm3':body.Volume,'sphere_mouth_d_derived':2*mouth,'cylinders':cyl,'cones':cones,'sphere':sp}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);p=a.parse_args()
    try:print(json.dumps(read(p.step,p.freecad_lib),ensure_ascii=False))
    except (ValueError,RuntimeError,OSError,ArithmeticError,TypeError,KeyError,ImportError) as exc:a.exit(2,str(exc)+'\n')
