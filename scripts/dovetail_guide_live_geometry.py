"""Geometry-only prism with two top stepped holes and two bottom blind holes, true sections."""
import argparse,hashlib,json,math,sys
from pathlib import Path
KEYS=('length','base','crown','neck','height','shelf')
LIMITS=((104,116),(42,46),(34,38),(23,26),(19,22),(7,9))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(s):raise ValueError('DOVE_LIVE: '+s)
def canonical(points):
    p=[tuple(x) for x in points];return min(tuple(q[i:]+q[:i]) for q in (p,p[::-1]) for i in range(len(p)))
def read(step,lib):
    before=sha(step);sys.path.insert(0,str(lib));import FreeCAD,Part
    V=FreeCAD.Vector;body=Part.read(str(step))
    if not body.isValid() or len(body.Solids)!=1 or len(body.Solids[0].Faces)!=len(body.Faces):fail('Один валидный солид без лишней геометрии.')
    q=lambda x:round(x,7);bb=body.BoundBox;L=q(bb.YLength)
    if abs(bb.YMin)>1e-6 or abs(bb.ZMin)>1e-6 or abs(bb.XMin+bb.XMax)>1e-6:fail('Локальные оси и начало не совпали.')
    end=[f for f in body.Faces if isinstance(f.Surface,Part.Plane) and abs(abs(f.Surface.Axis.y)-1)<1e-6 and abs(f.CenterOfMass.y)<1e-6]
    if len(end)!=1 or len(end[0].Wires)!=1:fail('Не подтверждён передний торец.')
    pts=[(q(v.Point.x),q(v.Point.z)) for v in end[0].OuterWire.OrderedVertexes]
    if len(pts)!=8:fail('Нужны восемь вершин призмы.')
    levels=sorted({z for _,z in pts})
    if len(levels)!=3 or levels[0]!=0:fail('Три уровня.')
    _,s,h=levels
    base=2*max(abs(x) for x,z in pts if z==0);crown=2*max(abs(x) for x,z in pts if z==h);neck=2*min(abs(x) for x,z in pts if z==s)
    size=dict(zip(KEYS,[L,base,crown,neck,h,s]))
    if any(not a<=size[k]<=b or abs(size[k]-round(size[k],2))>1e-6 for k,(a,b) in zip(KEYS,LIMITS)):fail('Номиналы вне узкой компоновки А2.')
    if not 0<neck<crown<base or min(crown-neck,base-crown,h-s)<3:fail('Не подтверждён профиль.')
    from dovetail_guide_geometry import profile,build
    if canonical(pts)!=canonical(profile(size)):fail('Профиль не симметричен относительно X=0.')
    cyl=[];planes=[]
    for f in body.Faces:
        a=f.Surface
        if isinstance(a,Part.Cylinder):
            if q(a.Center.x)!=0 or q(abs(a.Axis.z))!=1:fail('Цилиндрическая ось вне X=0/наклонена.')
            radius=q(a.Radius);y=q(a.Center.y);lo=q(f.BoundBox.ZMin);hi=q(f.BoundBox.ZMax)
            if abs(f.Area-2*math.pi*radius*(hi-lo))>1e-4:fail('Неполная цилиндрическая стенка.')
            cyl.append((y,2*radius,lo,hi))
        elif isinstance(a,Part.Plane):planes.append(f)
        else:fail('Иные поверхности ручные.')
    if len(cyl)!=6 or len(cyl)!=len(set(cyl)):fail('Нужны шесть независимых цилиндрических стенок.')
    by={}
    for y,d,lo,hi in cyl:by.setdefault(y,[]).append((d,lo,hi))
    if len(by)!=4:fail('Четыре разные станции.')
    holes=[]
    for idx,(y,seq) in enumerate(sorted(by.items()),1):
        seq.sort(key=lambda t:t[1]);row={'id':idx,'station':y,'across':0}
        if len(seq)==2:
            (d,lo,mid),(D,mid2,hi)=seq
            if (lo,mid,hi)!=(0,mid2,h) or not 6<=d<=7.5 or not 10<=D<=12 or not 4<=h-mid<=6 or not D-d>=3:fail('Неподдерживаемое сквозное с верхней расточкой.')
            row.update(kind='top_step',diameter=d,step_diameter=D,depth=q(h-mid))
        elif len(seq)==1:
            d,lo,hi=seq[0]
            if lo!=0 or not 4.5<=d<=6 or not 4.5<=hi<=6.5 or hi>=s:fail('Неподдерживаемое глухое с плоским дном снизу.')
            row.update(kind='bottom_blind',diameter=d,depth=hi)
        else:fail('Неоднозначная станция.')
        if any(abs(v-round(v,2))>1e-6 for k,v in row.items() if isinstance(v,(int,float))):fail('Размер/координата отверстия вне двух десятичных знаков.')
        holes.append(row)
    if [v['kind'] for v in holes]!=['top_step','bottom_blind','bottom_blind','top_step']:fail('Другой порядок устьев: ручная ветка.')
    for i,r in enumerate(holes):
        rad=r.get('step_diameter',r['diameter'])/2
        if min(r['station']-rad,L-r['station']-rad)<5:fail('Малый отступ по длине.')
        if i and r['station']-holes[i-1]['station']-rad-holes[i-1].get('step_diameter',holes[i-1]['diameter'])/2<8:fail('Близкие отверстия.')
    ideal=build(Part,V,{'size':size,'holes':holes})
    delta=max(abs(ideal.cut(body).Volume),abs(body.cut(ideal).Volume))
    area=base*s+(neck+crown)/2*(h-s)
    vol=area*L
    for r in holes:
        v=math.pi*(r['diameter']/2)**2
        vol-=v*(h if r['kind']=='top_step' else r['depth'])
        if r['kind']=='top_step':vol-=(math.pi*(r['step_diameter']/2)**2-v)*r['depth']
    if delta>1e-6 or abs(vol-body.Volume)>1e-5:fail('Аналитический объём/полная BRep реконструкция.')
    def cut(corners,long):
        shape=body.common(Part.Face(Part.makePolygon([V(*p) for p in corners+corners[:1]])))
        out=[]
        for f in shape.Faces:
            if len(f.Wires)!=1:fail('Лишняя полость в сечении.')
            pts=[(q(v.Point.y if long else v.Point.x),q(v.Point.z)) for v in f.OuterWire.OrderedVertexes]
            out.append(canonical(pts))
        return sorted(out)
    # Choose clear transverse section between first pair, excluding actual hole diameters.
    l1=holes[0]['station']+holes[0]['step_diameter']/2;l2=holes[1]['station']-holes[1]['diameter']/2
    station=q((l1+l2)/2)
    if not l2-l1>=8:fail('Нет свободной плоскости Б–Б.')
    A=cut([(0,-1,-1),(0,L+1,-1),(0,L+1,h+1),(0,-1,h+1)],True)
    w=base/2+1;B=cut([(-w,station,-1),(w,station,-1),(w,station,h+1),(-w,station,h+1)],False)
    if len(A)!=3 or len(B)!=1 or B[0]!=canonical(profile(size)):fail('Не подтверждены продольный разрез и чистое сечение.')
    if sha(step)!=before:fail('STEP изменён.')
    return {'status':'verified_geometry','step_sha256':before,'size':size,'holes':holes,'A_material_polygons_yz':A,'B_material_polygons_xz':B,'B_station_mm':station,
            'flank_angle_to_base_deg':math.degrees(math.atan2(h-s,(crown-neck)/2)),'analytic_volume_mm3':vol,'CAD_volume_mm3':body.Volume,'BRep_delta_mm3':delta}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);p=a.parse_args()
    try:print(json.dumps(read(p.step,p.freecad_lib),ensure_ascii=False))
    except (ValueError,RuntimeError,OSError) as exc:a.exit(2,str(exc)+'\n')
