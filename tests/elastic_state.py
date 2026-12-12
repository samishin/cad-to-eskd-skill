"""Регрессия привязки размера к измерительному контуру упругой скобы."""

from hashlib import file_digest
from pathlib import Path
import re
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from assembly_sheet import Sheet, U
from elastic_state import check_pair, dimension_condition

BASE_Y=240
TICKET={"condition_ref":"Учебные условия УИ-1: независимый поджим опорных зон."}
NOTE="Измерять в состоянии УИ-1; распорное задание раскрытия не допускается."
LABEL="30,00 ±0,10"
TWO=(8,1.5,.4,1.5,.4,1.5)
ONE=(8,1.5,.4,1.5)


def rect(x0,y0,x1,y1):
    return fitz.Rect(*(v*U for v in (x0,y0,x1,y1)))


def page_x(x):
    return 210+10*x


def draw(path, points, contours, mutation=""):
    s=Sheet(path,420,297)
    s.text(38,32,"Учебная проба: контроль раскрытия скобы",4,center=False)
    for state in ("free","measuring"):
        s.c.saveState()
        alt=(state=="measuring")!=(mutation=="swap-style")
        if alt:
            s.c.setDash([v*U for v in (ONE if mutation=="one-dot" else TWO)],0)
        for a,b in contours[state]:
            if state=="measuring" and (a,b) in contours["free"]:
                continue
            s.line(a,b,.23 if alt else .64)
        s.c.restoreState()
    left,right=points["measuring"]
    witness_left=points["free"][0] if mutation=="wrong-witness" else left
    s.line((witness_left,90),(witness_left,57))
    s.line((right,90),(right,57))
    s.line((left,62),(right,62))
    s.arrow(left,62,-1,0);s.arrow(right,62,1,0)
    s.text(210,59,LABEL,3.8)
    if mutation!="missing-condition":
        s.text(66,257,NOTE,3.2,center=False)
    s.finish()


def audit(path, points):
    with fitz.open(path) as doc:
        page=doc[0]
        pix=page.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        pixels=pix.samples_mv

        def ink(box):
            a,b,c,d=box
            return any(v<128 for row in range(round(4*b),round(4*d))
                       for v in pixels[row*pix.stride+round(4*a):row*pix.stride+round(4*c)])

        lines=[]
        for path in page.get_drawings():
            for kind,*p in path["items"]:
                if kind=="l":
                    a,b=p
                    lines.append(((a.x/U,a.y/U),(b.x/U,b.y/U),path))
        for state,(left,right) in points.items():
            for x in (left,right):
                contour=[p for a,b,p in lines if abs(a[0]-x)<.04 and abs(b[0]-x)<.04
                         and abs(a[1]-90)<.04 and abs(b[1]-140)<.04]
                if len(contour)!=1:
                    raise ValueError("ELASTIC_CONTOUR: отсутствует или удвоена площадка.")
                path=contour[0]
                dash=[float(v)/U for v in re.findall(r"[-+\d.]+",path["dashes"])]
                expected=TWO if state=="measuring" else ()
                if (len(dash)!=len(expected)+1 or abs(dash[-1])>.04
                    or any(abs(a-b)>.04 for a,b in zip(dash,expected))
                    or abs(path["width"]/U-(.23 if expected else .64))>.04):
                    raise ValueError("ELASTIC_STYLE: не тот тип или толщина линии площадки.")
                # По растру проверяем реальные длинный штрих и обе точки, а также первый просвет.
                offsets=(3,9.7,11.6,16.9,23,30) if expected else (3,10,20,30,40)
                for dy in offsets+(8.75,):
                    is_gap=bool(expected) and dy==8.75
                    if ink(rect(x-.32,90+dy-.17,x+.32,90+dy+.17)) == is_gap:
                        raise ValueError("ELASTIC_INK: видимый контур не соответствует своему типу.")
        left,right=points["measuring"]
        if not any(all(abs(u-v)<.04 for u,v in zip((*a,*b),(left,62,right,62)))
                   for a,b,_ in lines):
            raise ValueError("ELASTIC_DIMLINE: размерная не ограничена измерительными выносными.")
        for x in points["measuring"]:
            if not any(abs(a[0]-x)<.04 and abs(b[0]-x)<.04 and abs(a[1]-90)<.04
                       and abs(b[1]-57)<.04 for a,b,_ in lines):
                raise ValueError("ELASTIC_WITNESS: размер привязан не к измерительной площадке.")
            if not ink(rect(x-.3,75,x+.3,81)):
                raise ValueError("ELASTIC_WITNESS: выносная скрыта.")
        for box,label in (((180,48,240,61),LABEL),((62,249,380,261),NOTE)):
            raw=page.get_text("rawdict",clip=rect(*box))
            chars=[ch for b in raw["blocks"] if b["type"]==0 for line in b["lines"]
                   for span in line["spans"] for ch in span["chars"]]
            if ("".join(ch["c"] for ch in chars)!=label
                or not all(ink(ch["bbox"]) for ch in chars if not ch["c"].isspace())):
                raise ValueError("ELASTIC_LABEL: потерян или скрыт размер либо условия измерения.")


def reject(call, code):
    try:
        call()
    except ValueError as exc:
        assert str(exc).startswith(code+":"), exc
    else:
        raise AssertionError("Не обнаружено: "+code)


def run(folder, fc_lib):
    sys.path.insert(0,fc_lib)
    import FreeCAD as App
    import Part

    def build(state,gap):
        body=Part.makeBox(36,4,3,App.Vector(-18,0,0))
        for sign in (-1,1):
            inner=sign*gap/2
            outline=[(sign*14,3),(sign*17,3),(inner+sign*2.7,10),
                     (inner+sign*2.7,15),(inner,15),(inner,10)]
            vertices=[App.Vector(x,y,0) for x,y in outline]
            body=body.fuse(Part.Face(Part.makePolygon(vertices+vertices[:1])).extrude(App.Vector(0,0,3)))
        out=folder/f"{state}.step"
        body.removeSplitter().exportStep(str(out))
        shape=Part.read(str(out))
        assert shape.isValid() and len(shape.Solids)==1
        edges=shape.common(Part.makeLine(App.Vector(-22,12.5,1.5),App.Vector(22,12.5,1.5))).Edges
        assert len(edges)==2
        xs=sorted(v.Point.x for edge in edges for v in edge.Vertexes)
        pads=xs[1:3]
        assert abs(pads[1]-pads[0]-gap)<.0001
        corners=[App.Vector(x,y,1.5) for x,y in
                 [(-22,-1),(22,-1),(22,18),(-22,18),(-22,-1)]]
        profile=shape.section(Part.Face(Part.makePolygon(corners))).Edges
        assert profile and all(len(e.Vertexes)==2 for e in profile)
        projected=set()
        for e in profile:
            a,b=[(round(page_x(v.Point.x),6),round(BASE_Y-10*v.Point.y,6)) for v in e.Vertexes]
            projected.add(tuple(sorted((a,b))))
        return out,tuple(page_x(x) for x in pads),sorted(projected)

    models,points,contours={},{},{}
    for state,gap in (("free",30.36),("measuring",30)):
        models[state],points[state],contours[state]=build(state,gap)
    digests={}
    for state,model in models.items():
        with model.open("rb") as f:
            digests[state]=file_digest(f,"sha256").hexdigest()

    assert not check_pair(models,TICKET,digests=digests)["release_allowed"]
    reject(lambda:check_pair(dict(free=models["measuring"],measuring=models["free"]),
                              TICKET,digests=digests),"ELASTIC_PAIR")
    reject(lambda:check_pair(dict(free=models["free"]),TICKET,digests=digests),"ELASTIC_PAIR")
    reject(lambda:check_pair(models,{},digests=digests),"ELASTIC_STATE")
    limits=(29900,30100)
    for free,measuring,result in ((30360,29980,True),(29990,30130,False)):
        assert (limits[0]<=free<=limits[1])!=result
        assert dimension_condition(measuring,state="measuring",bounds_um=limits,**TICKET)==result
    for v,result in ((29900,True),(30100,True),(29899,False),(30101,False)):
        assert dimension_condition(v,state="measuring",bounds_um=limits,**TICKET)==result
    reject(lambda:dimension_condition(29990,state="free",bounds_um=limits,**TICKET),"ELASTIC_STATE")

    good=folder/"reference.pdf"
    draw(good,points,contours)
    audit(good,points)
    for mutation,code in (("swap-style","ELASTIC_STYLE"),("one-dot","ELASTIC_STYLE"),
                          ("wrong-witness","ELASTIC_WITNESS"),("missing-condition","ELASTIC_LABEL"),
                          ("hidden-contour","ELASTIC_INK"),("hidden-condition","ELASTIC_LABEL")):
        path=folder/f"{mutation}.pdf"
        if mutation.startswith("hidden"):
            with fitz.open(good) as doc:
                page=doc[0]
                text=page.get_text()
                box=(59.4,91,60.65,98) if mutation=="hidden-contour" else (57,249,385,261)
                page.draw_rect(rect(*box),color=None,fill=(1,1,1),overlay=True)
                assert page.get_text()==text
                doc.save(path)
        else:
            draw(path,points,contours,mutation)
        if mutation!="missing-condition":
            with fitz.open(good) as a,fitz.open(path) as b:
                assert a[0].get_text()==b[0].get_text()
        reject(lambda:audit(path,points),code)
    print("PASS: 2 STEP, 6 сравнений размеров и 4 отказа контракта, 6 подмен PDF.")


if __name__=="__main__":
    if len(sys.argv)>2:
        out=Path(sys.argv[2])
        out.mkdir(parents=True,exist_ok=True)
        run(out,sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp),sys.argv[1])
