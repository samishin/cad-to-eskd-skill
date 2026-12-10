"""Снимок точной геометрии PP-MP0114 для сверки с внешним рабочим PDF."""
import argparse, hashlib, json, math, sys
from pathlib import Path

def sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def analyze(path, lib):
    sys.path.insert(0,str(lib))
    import FreeCAD as A
    import Part, TechDraw
    s=Part.read(str(path))
    while s.ShapeType in ("Compound","CompSolid") and len(s.childShapes())==1:
        s=s.childShapes()[0]
    if not s.isValid() or s.ShapeType!="Solid" or len(s.Solids)!=1:
        raise ValueError("Нужно одно валидное тело в ориентации архивной модели.")
    def rnd(x): return round(float(x),6)
    def vec(x): return [rnd(q) for q in x]
    def lengths(box): return [rnd(getattr(box,k+"Length")) for k in "XYZ"]
    def ranges(o): return [(rnd(getattr(o,k+"Min")),rnd(getattr(o,k+"Max"))) for k in "XYZ"]
    raw,tight=s.BoundBox,s.optimalBoundingBox(False,False)
    local=list(zip(('xmin','ymin','zmin'),(tight.XMin,tight.YMin,tight.ZMin)))
    if any(abs(x)>5e-5 for _,x in local): raise ValueError("Ориентация модели не совпадает с профилем.")
    p=[]
    cs=[]
    for i,f in enumerate(s.Faces,1):
        sf=f.Surface
        if isinstance(sf,Part.Plane) and f.Area>150:
            p.append({"face":i,"axis":vec(sf.Axis),"center":vec(f.CenterOfMass)})
        if isinstance(sf,Part.Cylinder):
            cs.append({"surface":sf,"part_face":f,"face":i,"radius":rnd(sf.Radius),"axis":vec(sf.Axis),
                       "center":vec(sf.Center),"bounds":ranges(f.optimalBoundingBox(False,False)),"sense":f.Orientation})
    span=[]
    for i in range(3):
        coords=sorted(row["center"][i] for row in p if abs(row["axis"][i])==1)
        if len(coords)!=2: raise ValueError("Не доказана противоположная пара наружных плоскостей.")
        span.append(rnd(coords[1]-coords[0]))
    def select(k,group):
        if len(group)!=1: raise ValueError(f"{k}: найдено {len(group)} кандидатов вместо одной поверхности.")
        row=group[0]; return {k:v for k,v in row.items() if k not in ("surface","part_face")}
    fillets=[c for c in cs if c["sense"]=="Forward" and abs(c["axis"][2])==1 and c["bounds"][2]==(0,span[2])]
    internal=[c for c in cs if c["sense"]=="Reversed"]
    axis=lambda i:[c for c in internal if abs(c["axis"][i])==1]
    vertical=select("осевой канал",[c for c in axis(2) if c["bounds"][2]==(0,span[2])])
    front=sorted(axis(1),key=lambda c:c["center"][2])
    if len(front)!=2 or any(c["bounds"][1]!=(0,span[1]) for c in front): raise ValueError("Не найдены два сквозных канала.")
    main=select("нижний канал",front[:1]); upper=select("верхний канал",front[1:])
    right=select("боковой канал",axis(0))
    tilt_raw=[c for c in internal if c["axis"][0]==0 and 0<abs(c["axis"][1])<1 and 0<abs(c["axis"][2])<1]
    tilt=select("наклонный канал",tilt_raw)
    slot=[c for c in axis(2) if c["center"][1]==0 and c["bounds"][2][0]>=0.01]
    if not slot or len({c["radius"] for c in slot})!=1: raise ValueError("Не найден открытый продольный паз.")
    cone=[f for f in s.Faces if isinstance(f.Surface,Part.Cone) and f.Orientation=="Reversed"]
    if len(cone)!=1: raise ValueError("Нет однозначной границы цилиндра и конического дна.")
    # Для вида: проба HLR выполняется поверх полного исходного тела.
    views={}
    for name,d in {"top":(0,0,1),"front":(0,-1,0),"right":(1,0,0),"iso":(1,-1,1)}.items():
        proj=TechDraw.projectEx(s,A.Vector(*d))
        segments=[]
        for shape in proj[:3]:
            for e in shape.Edges:
                ps=e.discretize(Deflection=.015)
                pts=[(q.y,-q.x) if name=="front" else (-q.y,q.x) if name=="right" else (q.x,q.y) for q in ps]
                if len(pts)>1: segments.append([[rnd(a),rnd(b)] for a,b in pts])
        views[name]=segments
    cx=tilt["center"][0]
    plane=Part.makePlane(25,25,A.Vector(cx,-3,-3),A.Vector(1,0,0),A.Vector(0,1,0))
    section=s.common(plane)
    if not section.isValid() or not section.Faces or section.Area<=0: raise ValueError("Разрез не подтверждён.")
    loops=[]
    for f in section.Faces:
        for w in f.Wires:
            pts=w.discretize(Deflection=.015)
            if (pts[0]-pts[-1]).Length>1e-4: raise ValueError("Незамкнутая граница разреза.")
            loops.append([[rnd(q.y),rnd(q.z)] for q in pts])
    # Минимум цилиндрической границы у перехода в конус, не острие конуса.
    # На одноимённых поверхностях OCC иногда отдаёт пустое пересечение; берём
    # нижнее ребро наклонного цилиндра, которое принадлежит также конусу.
    rims=[e for e in tilt_raw[0]["part_face"].Edges
          if any(e.isSame(c) for c in cone[0].Edges) and isinstance(e.Curve,Part.Circle)]
    if not rims: raise ValueError("Не найдена граница цилиндрической части с конусом.")
    rim_low=min(e.optimalBoundingBox(False,False).ZMin for e in rims)
    # Точка между осью Ø6,10 и боковым входом: на оси бокового отверстия
    # пусто непрерывно через стык (и авторитетом по резьбе остаётся PDF).
    contact=all(not s.isInside(A.Vector(x,right["center"][1],right["center"][2]),1e-7,False)
                for x in (11,12,13,14,15,16,17,17.9))
    return {"source_sha256":sha(path),"bodies":1,"valid":True,"cad":".".join(A.Version()[:3]),
            "raw_aabb_mm":lengths(raw),"tight_aabb_mm":lengths(tight),"plane_spans_mm":span,
            "outer_planes":p,"corner_radii_mm":sorted(c["radius"] for c in fillets),
            "vertical":vertical,"lower":main,"upper":upper,"side":right,"inclined":tilt,
            "inclination_deg":rnd(math.degrees(math.acos(abs(tilt_raw[0]["surface"].Axis.z)))),
            "cylindrical_rim_low_z_mm":rnd(rim_low),"cone_tip_low_z_mm":rnd(cone[0].optimalBoundingBox(False,False).ZMin),
            "slot_r_mm":slot[0]["radius"],"slot_center_x_mm":slot[0]["center"][0],
            "slot_depth_mm":rnd(span[2]-min(c["bounds"][2][0] for c in slot)),
            "side_reaches_lower_axis_probe":contact,"views_mm":views,"section_yz_mm":loops,
            "section_axis_x_mm":cx,"section_area_mm2":rnd(section.Area)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("step",type=Path);p.add_argument("--freecad-lib",type=Path,required=True)
    a=p.parse_args()
    try: print(json.dumps(analyze(a.step,a.freecad_lib),ensure_ascii=False,separators=(",",":")))
    except (RuntimeError,ValueError,OSError) as exc:
        print(f"Геометрия не подтверждена: {exc}",file=sys.stderr);sys.exit(2)
