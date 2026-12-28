"""One round disk, one through and one stepped blind port: real two-plane radial cut."""
import argparse,hashlib,json,math,sys
from pathlib import Path
from collections import Counter,defaultdict
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(s):raise ValueError('BENT_LIVE: '+s)
def canonical(p):
    p=[tuple(v) for v in p];return min(tuple(q[i:]+q[:i]) for q in (p,p[::-1]) for i in range(len(p)))
def read(step,lib):
    before=sha(step)
    from bent_section_geometry import measure
    g=measure(step,lib,False)
    if g['step_sha256']!=before:fail('STEP changed.')
    R,T=g['radius'],g['top'];(x1,y1),(x2,y2)=g['axes'];r1=-x1;r2=math.hypot(x2,y2);alpha=math.degrees(math.atan2(y2,x2));(p,), (q,c)=g['ports']
    a=dict(id='P1',termination='through',radius=r1,angle_deg=180.,bore=2*p[0],depth=T)
    b=dict(id='P2',termination='blind',radius=round(r2,6),angle_deg=round(alpha,6),bore=2*q[0],depth=T-q[1],counter=2*c[0],counter_depth=T-c[1])
    if not(64<=R<=70 and 22<=T<=32 and 25<=r1<=36 and 40<=r2<=52 and 27<=alpha<=45 and 8<=a['bore']<=14 and 8<=b['bore']<=16 and 18<=b['counter']<=24 and 4<=b['counter_depth']<=8 and b['depth']-b['counter_depth']>=7 and T-b['depth']>=5):fail('За пределами узкого проверенного диапазона A2.')
    if p[1:]!=(0.,T) or not(0<q[1]<q[2]==c[1]<c[2]==T and q[0]<c[0]) or R-r2-c[0]<5 or r1-p[0]<10 or r2-c[0]<10:fail('Не доказаны окончания и свободный центр.')
    if any(abs(v-round(v,2))>1e-6 for v in (R,T,r1,a['bore'],b['bore'],b['depth'],b['counter'],b['counter_depth'])):fail('Линейные номиналы до двух знаков, полярные производные до шести.')
    sys.path.insert(0,str(lib));import FreeCAD,Part
    V=FreeCAD.Vector;body=Part.read(str(step));single=body
    while single.ShapeType in ('Compound','CompSolid'):
        ch=single.childShapes()
        if len(ch)!=1:fail('Лишние корни/геометрия.')
        single=ch[0]
    if single.ShapeType!='Solid':fail('Не единственный солид.')
    cyl=0
    for f in body.Faces:
        aa=f.Surface
        if isinstance(aa,Part.Cylinder):
            if abs(f.Area-2*math.pi*aa.Radius*f.BoundBox.ZLength)>1e-4:fail('Неполная цилиндрическая стенка.')
            cyl+=1
        elif not isinstance(aa,Part.Plane):fail('Иная поверхность.')
    if cyl!=4:fail('Четыре полные цилиндрические стенки обязательны.')
    volume=math.pi*(R*R*T-p[0]**2*T-q[0]**2*b['depth']-(c[0]**2-q[0]**2)*b['counter_depth'])
    if abs(body.Volume-volume)>1e-5:fail('Независимый объём не совпал.')
    direction=(x2/r2,y2/r2);sections=[]
    # Verify material behind each radial plane has no *other* hole projected into the
    # corresponding half of the section. Projection interval of a parallel cylinder
    # along unit station d is center·d ± radius, including the complete counterbore.
    # Own port intersects its axis plane: projected cylindrical/flat edges coincide
    # with the measured section boundary; disk silhouette is the same radial extremum.
    behind_clearances=[x2-c[0],r1*direction[0]-p[0]]
    if min(behind_clearances)<=0:fail('Постороннее отверстие проецируется за секущей плоскостью на чужую половину.')
    # Distinct half-planes through P1/P2; unfold each measured point along signed radial station.
    for d,lo,hi in (((1.,0.),-R-1,0),(direction,0,R+1)):
        dx,dy=d;face=Part.Face(Part.makePolygon([V(x*dx,x*dy,z) for x,z in [(lo,-1),(hi,-1),(hi,T+1),(lo,T+1),(lo,-1)]]))
        sec=body.common(face);polys=[]
        for f in sec.Faces:
            if len(f.Wires)!=1:fail('Неожиданный внутренний контур.')
            pts=[(round(v.Point.x*dx+v.Point.y*dy,6),round(v.Point.z,6)) for v in f.OuterWire.OrderedVertexes]
            polys.append(canonical(pts))
        sections.append({'direction':d,'station_range_mm':[lo,hi],'material_polygons_xz':sorted(polys),'area_mm2':sec.Area})
    counts=Counter(tuple(sorted((u,v))) for section in sections for p in section['material_polygons_xz'] for u,v in zip(p,p[1:]+p[:1]))
    seam=((0.,0.),(0.,T))
    if [k for k,n in counts.items() if n==2]!=[seam] or any(n not in (1,2) for n in counts.values()):fail('Не подтверждён единственный общий шов.')
    adj=defaultdict(list)
    for (u,v),num in counts.items():
        if num==1:adj[u].append(v);adj[v].append(u)
    if any(len(v)!=2 for v in adj.values()):fail('Разомкнутая граница.')
    unused=set(adj);actual=[]
    while unused:
        start=min(unused);p0=[start];last=None;cur=start
        while True:
            nxt=next(v for v in adj[cur] if v!=last)
            if nxt==start:break
            if nxt in p0:fail('Разомкнутый цикл.')
            p0.append(nxt);last,cur=cur,nxt
        unused.difference_update(p0)
        pts=[]
        for i,v in enumerate(p0):
            u,w=p0[i-1],p0[(i+1)%len(p0)]
            if abs((v[0]-u[0])*(w[1]-v[1])-(v[1]-u[1])*(w[0]-v[0]))>1e-8:pts.append(v)
        actual.append(canonical(pts))
    rr=round(r2,6);ar=a['bore']/2;br=b['bore']/2;bc=b['counter']/2;z=T-b['counter_depth'];f=T-b['depth']
    expected=[ [(-R,0),(-R,T),(-r1-ar,T),(-r1-ar,0)], [(-r1+ar,0),(-r1+ar,T),(rr-bc,T),(rr-bc,z),(rr-br,z),(rr-br,f),(rr+br,f),(rr+br,z),(rr+bc,z),(rr+bc,T),(R,T),(R,0)]]
    expected=sorted(canonical([(round(x,6),round(y,6)) for x,y in a0]) for a0 in expected)
    actual=sorted(actual)
    if actual!=expected:fail('Фактические совмещённые CAD-полигоны не совпали с независимой аналитикой.')
    if sha(step)!=before:fail('STEP изменён.')
    g.update(status='verified_geometry',size_mm=[2*R,T],port_addresses=[a,b],source_sections=sections,unfolded_material_polygons_xz=actual,CAD_volume_mm3=body.Volume,analytic_volume_mm3=volume,angle_deg=b['angle_deg'],behind_projection_exclusion_clearance_mm=behind_clearances)
    return g
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);p=a.parse_args()
    try:print(json.dumps(read(p.step,p.freecad_lib),ensure_ascii=False))
    except (ValueError,RuntimeError,OSError) as exc:a.exit(2,str(exc)+'\n')
