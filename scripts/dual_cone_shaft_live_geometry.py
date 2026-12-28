"""Constrained civil opposed-cone shaft; FreeCAD extraction, BRep reconstruction and independent quadrature."""
import argparse,hashlib,json,math,sys
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(s):raise ValueError('DUAL_CONE_SHAFT: '+s)
def eq(a,b,t=2e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def n(x):
    if not math.isfinite(x):fail('Не конечный номинал.')
    v=round(x,4)
    if abs(x-v)>2e-5:fail('Неподдерживаемая точность номинала.')
    return 0. if v==0 else v
def simpson(fn,a,b,N=4096):
    h=(b-a)/N
    return h/3*(fn(a)+fn(b)+sum((4 if i%2 else 2)*fn(a+i*h) for i in range(1,N)))
def slot_metrics(r,w,t,z):
    k=w/2
    if not(0<k<r and 0<z<math.sqrt(r*r-k*k) and t>0):fail('Неверные границы паза до quadrature.')
    top=lambda a:math.sqrt(r*r-(k*math.sin(a))**2)
    cross=k*math.sqrt(r*r-k*k)+r*r*math.asin(k/r)-2*k*z
    volume=t*cross+simpson(lambda a:k*k*math.cos(a)**2*(top(a)-z),-math.pi/2,math.pi/2)
    lost=simpson(lambda a:(t+k*math.cos(a))*r*k*math.cos(a)/top(a),-math.pi/2,math.pi/2)
    end_area=simpson(lambda a:k*(top(a)-z),-math.pi/2,math.pi/2)
    return {'cross_area':cross,'removed_volume':volume,'lost_cylinder_area':lost,'round_end_area':end_area,'side_height':math.sqrt(r*r-k*k)-z,'floor_area':t*w+math.pi*k*k/2}
def read(step,lib):
    before=sha(step);sys.path.insert(0,str(lib));import FreeCAD,Part
    V=FreeCAD.Vector;body=Part.read(str(step));single=body
    while single.ShapeType in ('Compound','CompSolid'):
        ch=single.childShapes()
        if len(ch)!=1:fail('Лишняя геометрия/корни.')
        single=ch[0]
    if single.ShapeType!='Solid' or len(body.Solids)!=1 or not body.isValid():fail('Требуется одно валидное тело.')
    bb=body.BoundBox;L=n(bb.XMax);r=n(bb.YMax)
    if not eq((bb.XMin,bb.YMin,bb.ZMin,bb.ZMax),(0,-r,-r,r)) or not(78<=L<=84 and 17.5<=r<=19):fail('Габарит/ось/ноль вне A2.')
    ax=[];slots=[];cones=[];planes=[]
    def bbox(f):
        b=f.BoundBox;return [round(getattr(b,k),6) for k in ('XMin','XMax','YMin','YMax','ZMin','ZMax')]
    for f in body.Faces:
        a=f.Surface;bb=bbox(f)
        if isinstance(a,Part.Plane):planes.append({'bbox':bb,'area':f.Area})
        elif isinstance(a,Part.Cylinder):
            if eq((abs(a.Axis.x),abs(a.Axis.y),abs(a.Axis.z)),(1,0,0)) and eq((a.Center.y,a.Center.z),(0,0)):
                ax.append({'r':n(a.Radius),'x0':n(bb[0]),'x1':n(bb[1]),'area':f.Area,'bbox':bb})
            elif eq((abs(a.Axis.x),abs(a.Axis.y),abs(a.Axis.z)),(0,0,1)):
                slots.append({'r':n(a.Radius),'x':n(a.Center.x),'y':n(a.Center.y),'z0':n(bb[4]),'z1':n(bb[5]),'area':f.Area,'bbox':bb})
            else:fail('Несоосная цилиндрическая грань.')
        elif isinstance(a,Part.Cone):
            if not eq((abs(a.Axis.x),abs(a.Axis.y),abs(a.Axis.z),a.Center.y,a.Center.z),(1,0,0,0,0)):fail('Наклонный/несоосный конус.')
            ang=abs(float(a.SemiAngle))
            if not math.isfinite(ang) or not 0<ang<math.pi/2:fail('Угол конуса вне (0,90).')
            lo,hi=n(bb[0]),n(bb[1]);apex=float(a.Apex.x)
            rr=[n(abs((x-apex)*math.tan(ang))) for x in (lo,hi)]
            cones.append({'x0':lo,'x1':hi,'r0':rr[0],'r1':rr[1],'angle_deg':math.degrees(ang),'area':f.Area,'bbox':bb})
        else:fail('Неизвестная поверхность.')
    if len(ax)!=4 or len(slots)!=1 or len(cones)!=2 or len(planes)!=7 or len(body.Faces)!=14:fail('Не совпал набор 14 аналитических граней.')
    ax.sort(key=lambda c:c['x0']);cones.sort(key=lambda c:c['x0'])
    a,b,d,c=ax;co1,co2=cones;k=slots[0];r1,r2,r4,r3=[v['r'] for v in ax]
    X=[a['x0'],a['x1'],b['x0'],b['x1'],d['x0'],d['x1'],c['x1']]
    if not eq((X[0],X[6],c['x0']),(0,L,X[5])) or not eq((co1['x0'],co1['x1'],co2['x0'],co2['x1']),(X[1],X[2],X[3],X[4])) or not eq((co1['r0'],co1['r1'],co2['r0'],co2['r1']),(r1,r2,r2,r3)) or not (r1>r2 and r3>r2):fail('Не подтверждены направление конусов и переходы.')
    if not (17<=X[1]<=20 and 32<=X[2]<=36 and 50<=X[3]<=55 and 60<=X[4]<=64 and 64<=X[5]<=69 and 3.5<=X[5]-X[4]<=5.5 and 8<=X[4]-X[3]<=12 and 9<=r2<=11 and 15<=r3<=17 and 11<=r4<=13.5 and r1==r and r1>r3>r4>r2):fail('Номиналы/проточка вне класса.')
    t,w,z=k['x'],2*k['r'],k['z0']
    if not (9<=t<=11 and 7<=w<=9 and 12<=z<=14 and k['y']==0 and k['z1']==r1 and t+w/2<X[1] and 3.5<=r1-z<=6.5):fail('Паз вне класса: центр, ширина, дно, знак или станция.')
    if not eq(k['bbox'],(t,t+w/2,-w/2,w/2,z,r1)):fail('Паз не является открытой полуокружностью +Z.')
    m=slot_metrics(r1,w,t,z)
    if abs(k['area']-m['round_end_area'])>.03 or abs(a['area']-(2*math.pi*r1*X[1]-m['lost_cylinder_area']))>.03:fail('Грубое расхождение FreeCAD площадей усечённых поверхностей.')
    # FreeCAD default Area/Volume approximate trimmed analytic surfaces; a separate
    # high-precision OCP gate is mandatory even in prepare, using adaptive integration.
    for j in (b,c,d):
        if abs(j['area']-2*math.pi*j['r']*(j['x1']-j['x0']))>1e-4:fail('Неполный цилиндр.')
    for j in cones:
        rr,ss=j['r0'],j['r1'];l=j['x1']-j['x0']
        if abs(j['area']-math.pi*(rr+ss)*math.hypot(l,rr-ss))>1e-4:fail('Неполный конус.')
    top=math.sqrt(r1*r1-(w/2)**2)
    ex=[([0,0,-r1,r1,-r1,top],math.pi*r1*r1-m['cross_area']),([X[6],X[6],-r3,r3,-r3,r3],math.pi*r3*r3),([X[4],X[4],-r3,r3,-r3,r3],math.pi*(r3*r3-r4*r4)),([X[5],X[5],-r3,r3,-r3,r3],math.pi*(r3*r3-r4*r4)),([0,t,-w/2,-w/2,z,top],t*m['side_height']),([0,t,w/2,w/2,z,top],t*m['side_height']),([0,t+w/2,-w/2,w/2,z,z],m['floor_area'])]
    if not all(any(eq(a,p['bbox']) and abs(v-p['area'])<1e-4 for p in planes) for a,v in ex):fail('Не совпали семь независимых адресных плоскостей.')
    axis=V(1,0,0)
    def cyl(r,a,b):return Part.makeCylinder(r,b-a,V(a,0,0),axis)
    def cone(r,s,a,b):return Part.makeCone(r,s,b-a,V(a,0,0),axis)
    expected=cyl(r1,*X[:2]).fuse(cone(r1,r2,*X[1:3])).fuse(cyl(r2,*X[2:4])).fuse(cone(r2,r3,*X[3:5])).fuse(cyl(r4,*X[4:6])).fuse(cyl(r3,*X[5:7]))
    slot=Part.makeBox(t+1,w,r1+2-z,V(-1,-w/2,z)).fuse(Part.makeCylinder(w/2,r1+2-z,V(t,0,z)))
    expected=expected.cut(slot).removeSplitter();delta=[body.cut(expected).Volume,expected.cut(body).Volume]
    if not expected.isValid() or max(map(abs,delta))>1e-5:fail('Независимая BRep реконструкция не совпала.')
    vol=math.pi*(r1*r1*X[1]+(r1*r1+r1*r2+r2*r2)*(X[2]-X[1])/3+r2*r2*(X[3]-X[2])+(r2*r2+r2*r3+r3*r3)*(X[4]-X[3])/3+r4*r4*(X[5]-X[4])+r3*r3*(L-X[5]))-m['removed_volume']
    if abs(body.Volume-vol)>.3:fail('Грубое расхождение FreeCAD объёма усечённого тела; независимый адаптивный OCP обязателен.')
    sections=[]
    for axis0 in (1,2):
        pts=[V(x,0,z) if axis0==1 else V(x,z,0) for x,z in [(-1,-r1-1),(L+1,-r1-1),(L+1,r1+1),(-1,r1+1),(-1,-r1-1)]]
        cut=body.common(Part.Face(Part.makePolygon(pts)))
        if not cut.Faces or any(len(f.Wires)!=1 for f in cut.Faces):fail('Неподдерживаемый разрез.')
        sections.append({'axis':axis0,'offset_mm':0.,'area_mm2':cut.Area,'material_faces':len(cut.Faces)})
    if sha(step)!=before:fail('STEP changed.')
    return {'status':'verified_geometry','step_sha256':before,'stations_mm':{f'x{i}':x for i,x in enumerate(X[1:],1)},'diameters_mm':{'d1':2*r1,'d2':2*r2,'d3':2*r3,'d4':2*r4},'slot':{'width':w,'end_center_x':t,'floor_z':z},'section_areas':sections,'cone_angles_deg':[math.degrees(math.atan((r1-r2)/(X[2]-X[1]))),math.degrees(math.atan((r3-r2)/(X[4]-X[3])))],'BRep_delta_mm3':delta,'analytic_volume_mm3':vol,'CAD_volume_mm3':body.Volume,'slot_metrics':m,'axial_cylinders':ax,'cones':cones,'slot_cylinder':k}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);p=a.parse_args()
    try:print(json.dumps(read(p.step,p.freecad_lib),ensure_ascii=False))
    except (ValueError,RuntimeError,OSError,ArithmeticError,TypeError,KeyError,ImportError) as exc:a.exit(2,str(exc)+'\n')
