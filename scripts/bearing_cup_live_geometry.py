"""Constrained bearing-cup measured geometry plus independent analytic volume and real section."""
import argparse,hashlib,json,math,sys
from pathlib import Path
KEYS=('rear','front','small','seat','groove','st','fl','g0','g1','end','h','p')
LIMITS=((29,31),(44,46),(17.5,19),(21.5,23),(23.5,25),(22,25),(36,39),(42,45),(46,50),(56,60),(3.25,4),(36,38))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(s):raise ValueError('CUP_LIVE: '+s)
def polygons(g):
    a,b,c,d,e=(g[k] for k in ('st','fl','g0','g1','end'))
    ro,rf,ri,rs,rg,p,h=(g[k] for k in ('rear','front','small','seat','groove','p','h'))
    main=[(0,ro),(b,ro),(b,p-h),(e,p-h),(e,rs),(d,rs),(d,rg),(c,rg),(c,rs),(a,rs),(a,ri),(0,ri)]
    lip=[(b,p+h),(b,rf),(e,rf),(e,p+h)]
    return [[(z,sign*r) for z,r in q] for sign in (-1,1) for q in (main,lip)]
def section_edges(polys):return sorted([sorted([list(a),list(b)]) for p in polys for a,b in zip(p,p[1:]+p[:1])])
def read(step,lib):
    before=sha(step)
    from bearing_cup_geometry import geometry
    g=geometry(lib,step)
    if g['step_sha256']!=before:fail('STEP изменён.')
    if any(not a<=g[k]<=b or abs(g[k]-round(g[k],2))>1e-6 for k,(a,b) in zip(KEYS,LIMITS)):fail('Номиналы вне узкой компоновки А2.')
    ro,rf,ri,rs,rg,a,b,c,d,e,h,p=(g[k] for k in KEYS)
    if not (b-a>=9 and c-b>=4 and 3<=d-c<=5 and e-d>=8 and rs-ri>=2 and 1.5<=rg-rs<=2.5 and p-h-ro>=2 and rf-p-h>=3):fail('Ступени/перемычки или паз вне графической области.')
    sys.path.insert(0,str(lib));import Part,FreeCAD as A;V=A.Vector
    body=Part.read(str(step));cyl=0;plane=0
    for f in body.Faces:
        a0=f.Surface
        if isinstance(a0,Part.Cylinder):
            if abs(f.Area-2*math.pi*a0.Radius*f.BoundBox.ZLength)>1e-4:fail('Цилиндр не полный.')
            cyl+=1
        elif isinstance(a0,Part.Plane) and abs(abs(a0.Axis.z)-1)<1e-6:plane+=1
        else:fail('Нераспознанная поверхность.')
    if cyl!=10 or plane!=6:fail('Неполный инвентарь поверхностей.')
    vol=math.pi*(ro*ro*b+rf*rf*(e-b)-ri*ri*a-rs*rs*(e-a)-(rg*rg-rs*rs)*(d-c)-4*h*h*(e-b))
    if abs(body.Volume-vol)>1e-5:fail('Объём не совпал с аналитической геометрией.')
    ps=polygons(g);expected=section_edges(ps)
    face=Part.Face(Part.makePolygon([V(x,0,z) for x,z in [(-rf-1,-1),(rf+1,-1),(rf+1,e+1),(-rf-1,e+1),(-rf-1,-1)]]))
    sect=body.common(face);actual=sorted([sorted([round(v.Point.z,6),round(v.Point.x,6)] for v in edge.Vertexes) for edge in sect.Edges])
    if actual!=expected:fail('Фактический разрез Y=0 не совпал с четырьмя контурами.')
    if sha(step)!=before:fail('STEP изменён.')
    g.update(status='verified_geometry',analytic_volume_mm3=vol,CAD_volume_mm3=body.Volume,section_edges_zr=actual,section_profile_zr=ps,axis='Z; rear z=0; equal four holes on X/Y; section Y=0',live_layout='limited_A2_2_to_1_and_detail_5_to_1')
    return g
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('step',type=Path);a.add_argument('--freecad-lib',type=Path,required=True);p=a.parse_args()
    try:print(json.dumps(read(p.step,p.freecad_lib),ensure_ascii=False))
    except (ValueError,RuntimeError,OSError) as exc:a.exit(2,str(exc)+'\n')
