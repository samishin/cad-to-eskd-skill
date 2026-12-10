"""Два одинаковых номинальных отверстия: проверяем назначение и три разные глубины."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from rib_sections_cad import init

EPS=.00005
KEY="Учебная КД СПУРВ.0009 A"
L,W,H=86,52,34

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def cutters(P,V,x,y,rad,cyl,tip):
    z=H-cyl
    shank=P.makeCylinder(rad,cyl,V(x,y,z),V(0,0,1))
    cone=P.makeCone(0,rad,tip,V(x,y,z-tip),V(0,0,1))
    return shank.fuse(cone).removeSplitter()

def create(path,lib):
    V,P=init(lib)
    tip=4.25/math.tan(math.radians(59))
    shape=P.makeBox(L,W,H).cut([cutters(P,V,x,26,4.25,22,tip) for x in (23,63)]).removeSplitter()
    shape.exportStep(str(path))
    data={"source":KEY,"step_sha256":sha(path),"depth_origin":"entry_z34",
          "holes":[{"id":"I","x_mm":23,"y_mm":26,"kind":"internal_thread",
                    "designation":"M10×1,5–6H","major_mm":10,"full_profile_mm":16},
                   {"id":"II","x_mm":63,"y_mm":26,"kind":"smooth_blind"}]}
    with path.with_suffix(".json").open("x",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,indent=2)

def near(a,b):
    return abs(a-b)<EPS

def extract(source,reqpath,lib):
    V,P=init(lib)
    h=sha(source);req=json.loads(reqpath.read_text(encoding="utf-8"))
    if req.get("source")!=KEY or req.get("step_sha256")!=h or req.get("depth_origin")!="entry_z34":
        raise ValueError("Не подтверждён источник требований, STEP или плоскость отсчёта глубин.")
    need=req.get("holes")
    if not isinstance(need,list) or [(m.get("id"),m.get("x_mm"),m.get("y_mm")) for m in need]!=[
            ("I",23,26),("II",63,26)]:
        raise ValueError("Не заданы однозначные центры обоих отверстий.")
    if {m.get("kind") for m in need}!={"internal_thread","smooth_blind"}:
        raise ValueError("Назначение обоих отверстий должно быть известно; гладкий STEP не доказывает резьбу.")
    raw=P.read(str(source));box=raw.BoundBox
    if (sha(source)!=h or not raw.isValid() or len(raw.Solids)!=1 or
        any(not near(v,o) for v,o in zip((box.XMin,box.YMin,box.ZMin,box.XMax,box.YMax,box.ZMax),(0,0,0,L,W,H)))):
        raise ValueError("Ожидается одно корректное тело учебного размера.")
    solid=raw.Solids[0];tools=[];out=[]
    for row in need:
        id,x,y=row["id"],row["x_mm"],row["y_mm"]
        matching=[]
        for f in solid.Faces:
            s=f.Surface
            if (isinstance(s,(P.Cylinder,P.Cone)) and near(abs(s.Axis.z),1)
                and near(s.Center.x,x) and near(s.Center.y,y)):
                matching.append(f)
        cyl=[f for f in matching if isinstance(f.Surface,P.Cylinder) and near(f.BoundBox.ZMax,H)]
        con=[f for f in matching if isinstance(f.Surface,P.Cone)]
        if len(cyl)!=1 or len(con)!=1:
            raise ValueError(f"{id}: не подтверждены единственная цилиндрическая стенка и коническое дно.")
        c,k=cyl[0],con[0]
        if not near(c.BoundBox.ZMin,k.BoundBox.ZMax):
            raise ValueError(f"{id}: дно не сопряжено с цилиндрической стенкой.")
        r=c.Surface.Radius; cd=H-c.BoundBox.ZMin; d=H-k.BoundBox.ZMin;tip=d-cd
        angle=2*math.degrees(math.atan2(r,tip))
        if not (near(r,4.25) and 20<=cd<=23.1 and near(angle,118)):
            raise ValueError(f"{id}: геометрия отверстия вне испытанного профиля.")
        check={**row,"pilot_mm":round(r*2,5),"cylindrical_depth_mm":round(cd,5),
               "apex_depth_mm":round(d,5),"tip_angle_deg":round(angle,4)}
        if row["kind"]=="internal_thread":
            a=row.get("full_profile_mm")
            if (row.get("designation")!="M10×1,5–6H" or row.get("major_mm")!=10
                or type(a) not in (int,float) or not 12<=a<=18 or not a<cd):
                raise ValueError(f"{id}: полная резьба и её длина не подтверждены.")
        elif {"designation","major_mm","full_profile_mm"}&row.keys():
            raise ValueError(f"{id}: параметры резьбы попали на гладкое отверстие.")
        out.append(check);tools.append(cutters(P,V,x,y,r,cd,tip))
    rebuilt=P.makeBox(L,W,H).cut(tools).removeSplitter()
    diff=solid.cut(rebuilt).Volume+rebuilt.cut(solid).Volume
    if diff>EPS:
        raise ValueError("Извлечённые стенки не восстановили фактическое тело STEP.")
    points=[V(-3,26,-3),V(89,26,-3),V(89,26,38),V(-3,26,38)]
    plane=P.Face(P.makePolygon(points+[points[0]]))
    sec=solid.common(plane)
    if len(sec.Faces)!=1 or len(sec.Faces[0].Wires)!=1 or any(not isinstance(e.Curve,P.Line) for e in sec.Edges):
        raise ValueError("Не подтверждён контур осевого разреза.")
    section=[[round(v.Point.x,6),round(v.Point.z,6)] for v in sec.Faces[0].OuterWire.OrderedVertexes]
    return {"profile":"reference_blind_thread_twins","release_allowed":False,"step_sha256":h,
            "requirements_sha256":sha(reqpath),"outer_mm":[L,W,H],"holes":out,
            "section_y_mm":26,"section_xz_mm":section,"symmetric_difference_mm3":round(diff,7)}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("--freecad-lib",type=Path,required=True)
    cli.add_argument("--make-fixture",action="store_true");cli.add_argument("--requirements",type=Path);cli.add_argument("--out",type=Path)
    p=cli.parse_args()
    try:
        if p.make_fixture:
            if p.step.exists() or p.step.with_suffix(".json").exists():raise ValueError("Исходник не перезаписывается.")
            create(p.step,p.freecad_lib)
        else:
            if not p.requirements or not p.out:cli.error("Нужны --requirements и --out.")
            d=extract(p.step,p.requirements,p.freecad_lib)
            with p.out.open("x",encoding="utf-8") as f:json.dump(d,f,ensure_ascii=False,indent=2)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError) as e:
        cli.exit(3,"Не подтверждено: "+str(e)+"\n")
