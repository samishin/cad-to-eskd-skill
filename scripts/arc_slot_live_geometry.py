"""Constrained round plate with two actual circular swept slots; FreeCAD BRep only."""
import argparse,hashlib,json,math,sys
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(s):raise ValueError('ARC_SLOT: '+s)
def eq(a,b,t=2e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def polar(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
def read(step,lib):
    before=sha(step);sys.path.insert(0,str(lib));import FreeCAD,Part
    V=FreeCAD.Vector;body=Part.read(str(step));single=body
    while single.ShapeType in ('Compound','CompSolid'):
        ch=single.childShapes()
        if len(ch)!=1:fail('Лишняя геометрия/корни.')
        single=ch[0]
    if single.ShapeType!='Solid' or len(body.Solids)!=1 or not body.isValid():fail('Требуется одно валидное тело.')
    bb=body.BoundBox;R=round(-bb.XMin,6);T=round(bb.ZMax,6);fx=round(bb.XMax,6)
    if not eq((bb.YMin,bb.YMax,bb.ZMin),(-R,R,0)) or not(54<=R<=57 and 11<=T<=14 and R-9<=fx<=R-6):fail('Наружный диск/лыска или ноль вне диапазона.')
    cyl=[];cones=[];planes=[]
    for f in body.Faces:
        a=f.Surface;b=f.BoundBox
        if isinstance(a,Part.Plane):planes.append(tuple(round(x,6) for x in (b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)))
        elif isinstance(a,Part.Cylinder):
            if abs(abs(a.Axis.z)-1)>1e-6:fail('Наклонная ось.')
            cyl.append({'r':round(a.Radius,6),'x':round(a.Center.x,6),'y':round(a.Center.y,6),'z0':round(b.ZMin,6),'z1':round(b.ZMax,6),'area':f.Area})
        elif isinstance(a,Part.Cone):
            if abs(abs(a.Axis.z)-1)>1e-6 or abs(a.Center.x)>1e-6 or abs(a.Center.y)>1e-6 or abs(math.degrees(a.SemiAngle)-45)>1e-6:fail('Неосевые/не 45° фаски.')
            cones.append({'r':round(a.Radius,6),'apex':round(a.Apex.z,6),'z0':round(b.ZMin,6),'z1':round(b.ZMax,6)})
        else:fail('Неизвестная поверхность.')
    if len(cyl)!=14 or len(cones)!=2 or len(planes)!=5 or len(body.Faces)!=21:fail('Не совпал набор 21 аналитической грани.')
    full=lambda c:c['z0']==0 and c['z1']==T
    centered=[c for c in cyl if c['x']==c['y']==0];off=[c for c in cyl if c not in centered]
    if len(centered)!=6:fail('Неверные соосные грани.')
    outer=[c for c in centered if c['r']==R and full(c)];core=[c for c in centered if not full(c)]
    if len(outer)!=1 or len(core)!=1:fail('Не определены наружный цилиндр и центральная посадка.')
    core=core[0];bore=2*core['r'];ch=core['z0']
    if not(18<=bore<=24 and .8<=ch<=1.2 and core['z1']==T-ch):fail('Центральная посадка или симметричные фаски вне поддержанного диапазона.')
    if abs(core['area']-2*math.pi*core['r']*(T-2*ch))>1e-4 or abs(outer[0]['area']-R*T*(2*math.pi-2*math.acos(fx/R)))>1e-4:fail('Центральный/наружный цилиндр неполный.')
    if not all(any(eq((c['r'],c['apex'],c['z0'],c['z1']),z) for c in cones) for z in [(bore/2+ch,bore/2+ch,0,ch),(bore/2+ch,T-bore/2-ch,T-ch,T)]):fail('Две фаски не восстановлены.')
    arches=sorted([c for c in centered if full(c) and c['r']!=R],key=lambda c:c['r']);caps=[c for c in off if full(c)]
    if len(arches)!=4 or len(caps)!=4:fail('Нужны четыре цилиндра дуг и четыре торца.')
    slots=[]
    for i,(u,v) in enumerate((arches[:2],arches[2:]),1):
        radius=(u['r']+v['r'])/2;width=v['r']-u['r'];group=[c for c in caps if abs(math.hypot(c['x'],c['y'])-radius)<2e-5 and abs(c['r']-width/2)<2e-5]
        if len(group)!=2:fail('Капы не соответствуют радиусу оси/ширине паза.')
        ang=sorted(round(math.degrees(math.atan2(c['y'],c['x']))%360,4) for c in group);start=round(ang[0],3);span=round(ang[1]-ang[0],3)
        if abs(ang[0]-start)>1e-5 or abs(ang[1]-start-span)>1e-5:fail('Неподдерживаемая точность угла.')
        if any(abs(c['area']-math.pi*width/2*T)>1e-4 for c in group) or any(abs(c['area']-c['r']*math.radians(span)*T)>1e-4 for c in (u,v)):fail('Не полукруглые торцы или непрерывная дуга.')
        if any(not any(eq((c['x'],c['y']),polar(radius,a)) for c in group) for a in (start,start+span)):fail('Фактические адреса капов не совпадают.')
        slots.append({'id':f'S{i}','radius':radius,'width':width,'start_deg':start,'span_deg':span})
    s1,s2=slots
    if not(27<=s1['radius']<=29 and 5<=s1['width']<=7 and 15<=s1['start_deg']<=25 and 70<=s1['span_deg']<=90 and 39<=s2['radius']<=41 and 7<=s2['width']<=9 and 190<=s2['start_deg']<=205 and 50<=s2['span_deg']<=65):fail('Пазы вне проверенного углового/радиального класса.')
    groups={}
    for c in off:
        if c in caps:continue
        groups.setdefault((c['x'],c['y']),[]).append(c)
    if len(groups)!=2 or any(len(v)!=2 for v in groups.values()):fail('Две отдельные двухступенчатые расточки обязательны.')
    ports=[]
    for i,((x,y),rows) in enumerate(sorted(groups.items()),3):
        a,b=sorted(rows,key=lambda c:c['r'])
        if not(0==a['z0']<a['z1']==b['z0']<b['z1']==T) or any(abs(c['area']-2*math.pi*c['r']*(c['z1']-c['z0']))>1e-4 for c in rows):fail('Неподтвержденная расточка/окончание.')
        ports.append({'id':f'P{i}','x':x,'y':y,'bore':2*a['r'],'counter':2*b['r'],'depth':T-b['z0']})
    p3,p4=ports
    if not(-33<=p3['x']<=-29 and 19<=p3['y']<=22 and 23<=p4['x']<=27 and -30<=p4['y']<=-26):fail('Положение расточек вне A2.')
    for p in ports:
        if not(6<=p['bore']<=10 and 11<=p['counter']<=15 and 3<=p['depth']<=6 and p['counter']-p['bore']>=4 and T-p['depth']>=5):fail('Диаметры/глубины расточек вне поддержанного класса.')
    # Circumscribed bore/slot annular clearance conservative geometric restrictions:
    # actual Boolean reconstruction below catches overlapping features or omitted faces.
    if s2['radius']-s2['width']/2-(s1['radius']+s1['width']/2)<3 or s1['radius']-s1['width']/2-(bore/2+ch)<8:fail('Недостаточная номинальная перемычка.')
    theta=s1['start_deg']+s1['span_deg']/2
    if not s2['start_deg']+5<theta+180<s2['start_deg']+s2['span_deg']-5:fail('Радиальный разрез не проходит внутри обеих дуг.')
    y=math.sqrt(R*R-fx*fx);expected_planes=[(-R,fx,-R,R,0,0),(-R,fx,-R,R,T,T),(fx,fx,-y,y,0,T)]
    for p in ports:
        r=p['counter']/2;x=p['x'];y=p['y'];z=T-p['depth'];expected_planes.append((x-r,x+r,y-r,y+r,z,z))
    if not all(any(eq(p,q) for q in planes) for p in expected_planes):fail('Плоские торцы/лыска/уступы не восстановлены.')
    def cylinder(r,h,x=0,y=0,z=0):return Part.makeCylinder(r,h,V(x,y,z))
    def slot_tool(r,w,a,span):
        z=-1;ri=r-w/2;ro=r+w/2;b=a+span;m=a+span/2
        pt=lambda radius,t:V(*polar(radius,t),z)
        edges=[Part.Arc(pt(ro,a),pt(ro,m),pt(ro,b)).toShape(),Part.makeLine(pt(ro,b),pt(ri,b)),Part.Arc(pt(ri,b),pt(ri,m),pt(ri,a)).toShape(),Part.makeLine(pt(ri,a),pt(ro,a))]
        t=Part.Face(Part.Wire(edges)).extrude(V(0,0,T+2))
        for a0 in (a,b):x,y=polar(r,a0);t=t.fuse(cylinder(w/2,T+2,x,y,-1))
        return t.removeSplitter()
    expected=cylinder(R,T).cut(Part.makeBox(R+2,2*R+2,T+2,V(fx,-R-1,-1))).cut(cylinder(bore/2,T+2,z=-1))
    expected=expected.cut(Part.makeCone(bore/2+ch,bore/2,ch,V(0,0,0))).cut(Part.makeCone(bore/2+ch,bore/2,ch,V(0,0,T),V(0,0,-1)))
    for p in slots:expected=expected.cut(slot_tool(p['radius'],p['width'],p['start_deg'],p['span_deg']))
    for p in ports:expected=expected.cut(cylinder(p['bore']/2,T+2,p['x'],p['y'],-1)).cut(cylinder(p['counter']/2,p['depth']+1,p['x'],p['y'],T-p['depth']))
    expected=expected.removeSplitter();delta=[body.cut(expected).Volume,expected.cut(body).Volume]
    if not expected.isValid() or max(map(abs,delta))>1e-5:fail('Геометрическая реконструкция не совпала.')
    cap=R*R*math.acos(fx/R)-fx*math.sqrt(R*R-fx*fx);area=math.pi*R*R-cap
    slot_areas=[p['radius']*math.radians(p['span_deg'])*p['width']+math.pi*(p['width']/2)**2 for p in slots];r=bore/2
    volume=(area-sum(slot_areas))*T-math.pi*r*r*T-2*math.pi*ch*((r*r+r*(r+ch)+(r+ch)**2)/3-r*r)
    for p in ports:volume-=math.pi/4*(p['bore']**2*(T-p['depth'])+p['counter']**2*p['depth'])
    if abs(body.Volume-volume)>1e-4:fail('Независимый объём не совпал.')
    sections=[]
    for d,offset in (((1.,0.),p3['y']),((1.,0.),p4['y']),((math.cos(math.radians(theta)),math.sin(math.radians(theta))),0.)):
        dx,dy=d;pts=[V(x*dx-offset*dy,x*dy+offset*dx,z) for x,z in [(-R-1,-1),(R+1,-1),(R+1,T+1),(-R-1,T+1),(-R-1,-1)]]
        cut=body.common(Part.Face(Part.makePolygon(pts)))
        if not cut.Faces or any(len(f.Wires)!=1 for f in cut.Faces):fail('Неподдерживаемый разрез.')
        sections.append({'direction':d,'offset_mm':offset,'area_mm2':cut.Area,'material_faces':len(cut.Faces)})
    if sha(step)!=before:fail('STEP changed.')
    return {'status':'verified_geometry','step_sha256':before,'size_mm':{'outer_dia':2*R,'thickness':T,'flat_x':fx,'center_dia':bore,'chamfer':ch},'slots':slots,'ports':ports,'theta_section_deg':theta,'sections':sections,'BRep_delta_mm3':delta,'analytic_volume_mm3':volume,'CAD_volume_mm3':body.Volume,'slot_areas_mm2':slot_areas,'cylinders':cyl,'cones':cones}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);p=a.parse_args()
    try:print(json.dumps(read(p.step,p.freecad_lib),ensure_ascii=False))
    except (ValueError,RuntimeError,OSError) as exc:a.exit(2,str(exc)+'\n')
