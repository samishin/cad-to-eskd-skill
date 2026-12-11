"""Приёмка отдельного учебного DXF: одна гибка, K-фактор, плоский контур."""
from hashlib import sha256
import json
from math import radians
import ezdxf


def lengths(g, k):
    if not 0<=k<=1 or not 0<g["turn_deg"]<180:
        raise ValueError("Неподдерживаемая геометрия или K.")
    ba=radians(g["turn_deg"])*(g["radius_mm"]+k*g["thickness_mm"])
    left,right=g["straight_mm"]
    return {"length_mm":left+ba+right,"right_hole_mm":left+ba+right-g["hole_edge_offsets_mm"][1],
            "bend_mid_mm":left+ba/2}


def audit(dxf, geometry, contract, embedded_table_export):
    if geometry["step_sha256"]!=contract["step_sha256"]:
        raise ValueError("FLAT_STEP: геометрия другого согнутого STEP.")
    # Доверенный хеш относится к выгруженной из модели таблице, не к её имени.
    data=embedded_table_export.read_bytes()
    if sha256(data).hexdigest()!=contract["embedded_table_sha256"]:
        raise ValueError("FLAT_TABLE: не подтверждена использованная таблица.")
    tab=json.loads(data)
    if tab["kind"]!="K" or tab["units"]!="mm":
        raise ValueError("FLAT_TABLE: неизвестный тип таблицы или единицы.")
    if any(tab[key]!=geometry[key] for key in ("thickness_mm","radius_mm","turn_deg")):
        raise ValueError("FLAT_TABLE: нет точной строки для геометрии сгиба.")
    expected=lengths(geometry,tab["value"])
    doc=ezdxf.readfile(dxf)
    if doc.units!=4:
        raise ValueError("FLAT_UNITS: DXF должен иметь единицы мм.")
    space=doc.modelspace()
    paths=list(space.query('LWPOLYLINE[layer=="CUT"]'))
    holes=list(space.query('CIRCLE[layer=="CUT"]'))
    folds=list(space.query('LINE[layer=="BEND"]'))
    if len(paths)!=1 or len(holes)!=2 or len(folds)!=1 or len(space)!=4:
        raise ValueError("FLAT_GEOMETRY: ожидались один контур, два отверстия и одна метка сгиба.")
    path=paths[0]
    points=list(path.get_points("xyb"))
    if not path.closed or len(points)!=4 or any(b for _,_,b in points) or path.dxf.elevation!=0:
        raise ValueError("FLAT_CONTOUR: контур не прямоугольный плоский.")
    if path.dxf.extrusion!=(0,0,1) or any(c.dxf.extrusion!=(0,0,1) for c in holes):
        raise ValueError("FLAT_GEOMETRY: ориентация не XY.")
    tol=contract["compare_mm"]
    if not 0<tol<=.02:
        raise ValueError("FLAT_CONTRACT: неподдерживаемый порог цифровой сверки.")
    def points_match(p,q):
        return all(abs(a-b)<=tol for a,b in zip(p,q))
    L=expected["length_mm"]; W=geometry["width_mm"]
    targets=((0,0),(L,0),(L,W),(0,W))
    actual=[(x,y) for x,y,_ in points]
    if not any(all(points_match(a,b) for a,b in zip(actual,seq[i:]+seq[:i]))
               for seq in (targets,targets[::-1]) for i in range(4)):
        raise ValueError("FLAT_CONTOUR: длина или контур не совпали с контрактом гибки.")
    centers=sorted((tuple(c.dxf.center),c.dxf.radius) for c in holes)
    for i,((p,r),x) in enumerate(zip(centers,(geometry["hole_edge_offsets_mm"][0],expected["right_hole_mm"]))):
        if not points_match(p,(x,geometry["hole_y_mm"][i],0)) or abs(r-geometry["hole_radii_mm"][i])>tol:
            raise ValueError("FLAT_HOLES: центр или диаметр не совпал с согнутой деталью и таблицей.")
    line=folds[0]
    a,b=sorted(tuple(p) for p in (line.dxf.start,line.dxf.end))
    if not points_match(a,(expected["bend_mid_mm"],0,0)) or not points_match(b,(expected["bend_mid_mm"],W,0)):
        raise ValueError("FLAT_BEND: метка середины сгиба не совпала с таблицей.")
    return {**expected,"release_allowed":False}
