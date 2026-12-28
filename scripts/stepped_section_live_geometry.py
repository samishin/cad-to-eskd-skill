"""Constrained two independent stepped ports with actual unfolded section."""
import argparse,hashlib,json,math,sys
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(s):raise ValueError('STEPSEC_LIVE: '+s)
def canonical(p):
    p=[tuple(v) for v in p];return min(tuple(q[i:]+q[:i]) for q in (p,p[::-1]) for i in range(len(p)))
def analytic_polygons(L,T,a,b):
    x=a['x'];y=b['x'];ar=a['bore']/2;ac=a['counter']/2;br=b['bore']/2;bc=b['counter']/2
    ad=T-a['counter_depth'];bd=T-b['counter_depth'];bf=T-b['depth']
    left=[(0,T),(x-ac,T),(x-ac,ad),(x-ar,ad),(x-ar,0),(0,0)]
    rest=[(x+ar,0),(x+ar,ad),(x+ac,ad),(x+ac,T),(y-bc,T),(y-bc,bd),(y-br,bd),(y-br,bf),(y+br,bf),(y+br,bd),(y+bc,bd),(y+bc,T),(L,T),(L,0)]
    return sorted(map(canonical,(left,rest)))
def read(step,lib):
    before=sha(step)
    from stepped_section_geometry import run
    g=run(step,lib)
    if g['step_sha256']!=before:fail('STEP changed.')
    L,W,T=g['size_mm'];a,b=g['ports']
    if not (110<=L<=122 and 68<=W<=78 and 30<=T<=36):fail('Габарит вне проверенного А2.')
    for i,p in enumerate((a,b),1):
        p['id']=f'P{i}'
        if any(abs(v-round(v,2))>1e-6 for k,v in p.items() if isinstance(v,(int,float))):fail('Номиналы до 2 знаков.')
        if not (8<=p['bore']<=16 and 20<=p['counter']<=30 and 5<=p['counter_depth']<=10 and p['counter']-p['bore']>=6):fail('Диаметры/ступени вне ограничений.')
        if min(p['x'],p['y'],L-p['x'],W-p['y'])-p['counter']/2<5:fail('Малая периферийная перемычка.')
        if p['depth']-p['counter_depth']<8:fail('Недостаточная высота внутренней ступени.')
    if not (20<=a['x']<=36 and 18<=a['y']<=26 and 80<=b['x']<=94 and 44<=b['y']<=54 and b['y']-a['y']>=18 and T-b['depth']>=5):fail('Оси или дно вне проверенного листа.')
    gap=b['x']-b['counter']/2-a['x']-a['counter']/2
    if gap<12:fail('Нет свободной полосы ступенчатого разреза.')
    cut_x=(a['x']+a['counter']/2+b['x']-b['counter']/2)/2
    sys.path.insert(0,str(lib));import FreeCAD,Part
    V=FreeCAD.Vector;body=Part.read(str(step));cyl=0
    single=body
    while single.ShapeType in ('Compound','CompSolid'):
        children=single.childShapes()
        if len(children)!=1:fail('Лишние корни/геометрические сущности.')
        single=children[0]
    if single.ShapeType!='Solid':fail('Не единственный солид.')
    for f in body.Faces:
        aa=f.Surface
        if isinstance(aa,Part.Cylinder):
            if abs(f.Area-2*math.pi*aa.Radius*f.BoundBox.ZLength)>1e-4:fail('Неполная цилиндрическая стенка.')
            cyl+=1
        elif not isinstance(aa,Part.Plane):fail('Иные поверхности.')
    if cyl!=4:fail('Четыре полные цилиндрические стенки обязательны.')
    volume=L*W*T
    for p in (a,b):volume-=math.pi/4*(p['bore']**2*p['depth']+(p['counter']**2-p['bore']**2)*p['counter_depth'])
    if abs(body.Volume-volume)>1e-5:fail('Аналитический объём не совпал.')
    # Actual cut at two offset planes, split at clear x, translated into common projection plane.
    source_sections=[]
    for p,lo,hi in ((a,0,cut_x),(b,cut_x,L)):
        y=p['y'];face=Part.Face(Part.makePolygon([V(x,y,z) for x,z in [(lo,-1),(hi,-1),(hi,T+1),(lo,T+1),(lo,-1)]]))
        sec=body.common(face);polys=[]
        for f in sec.Faces:
            if len(f.Wires)!=1:fail('Неожиданный внутренний контур.')
            pts=[(round(v.Point.x,6),round(v.Point.z,6)) for v in f.OuterWire.OrderedVertexes]
            polys.append(canonical(pts))
        source_sections.append({'y_mm':y,'x_range_mm':[lo,hi],'material_polygons_xz':sorted(polys)})
    # Connector plane at x=cut_x must be free of all holes; full rectangle with no internal contour.
    cf=Part.Face(Part.makePolygon([V(cut_x,y,z) for y,z in [(a['y'],-1),(b['y'],-1),(b['y'],T+1),(a['y'],T+1),(a['y'],-1)]]))
    cs=body.common(cf)
    if len(cs.Faces)!=1 or len(cs.Faces[0].Wires)!=1 or abs(cs.Area-(b['y']-a['y'])*T)>1e-5:fail('Соединительная плоскость пересекает отверстие.')
    # Stitch only exact coincident connector edges, then consolidate collinear vertices.
    # This avoids imposing an artificial boundary at the unfolding seam.
    from collections import Counter,defaultdict
    edge_counts=Counter(tuple(sorted((u,v))) for section in source_sections for p in section['material_polygons_xz'] for u,v in zip(p,p[1:]+p[:1]))
    overlap=[k for k,n in edge_counts.items() if n==2]
    seam=tuple(sorted(((round(cut_x,6),0.0),(round(cut_x,6),T))))
    if overlap!=[seam] or any(n not in (1,2) for n in edge_counts.values()):fail('Не доказан единственный совпадающий шов совмещения.')
    adjacency=defaultdict(list)
    for (u,v),num in edge_counts.items():
        if num==1:adjacency[u].append(v);adjacency[v].append(u)
    if any(len(v)!=2 for v in adjacency.values()):fail('Разомкнутая граница.')
    unused=set(adjacency);actual=[]
    while unused:
        start=min(unused);p=[start];last=None;cur=start
        while True:
            nxt=next(v for v in adjacency[cur] if v!=last)
            if nxt==start:break
            if nxt in p:fail('Разомкнутый цикл.')
            p.append(nxt);last,cur=cur,nxt
        unused.difference_update(p)
        out=[]
        for i,v in enumerate(p):
            u,w=p[i-1],p[(i+1)%len(p)]
            if abs((v[0]-u[0])*(w[1]-v[1])-(v[1]-u[1])*(w[0]-v[0]))>1e-8:out.append(v)
        actual.append(canonical(out))
    actual=sorted(actual);expected=analytic_polygons(L,T,a,b)
    if actual!=expected:fail('Совмещённый CAD-разрез не совпал с аналитической схемой.')
    if sha(step)!=before:fail('STEP изменён.')
    g.update(status='verified_geometry',cut_x_mm=cut_x,source_sections=source_sections,unfolded_material_polygons_xz=actual,analytic_volume_mm3=volume,CAD_volume_mm3=body.Volume,connector_area_mm2=cs.Area)
    return g
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);p=a.parse_args()
    try:print(json.dumps(read(p.step,p.freecad_lib),ensure_ascii=False))
    except (ValueError,RuntimeError,OSError) as exc:a.exit(2,str(exc)+'\n')
