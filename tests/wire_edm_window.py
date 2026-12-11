"""Синтетическая пара STEP/PDF; у окна одинаковый верхний контур."""
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from assembly_sheet import Sheet, U
from wire_edm_gate import assess


def geometry(work,lib):
    # Две модели заново импортируются; измерения из STEP не заимствуют глубину теста.
    return json.loads(check_output(["/usr/bin/python3","-c","""
import sys,json,math
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
V=FreeCAD.Vector
work=Path(sys.argv[2])
def outline(z,depth):
    r=.08
    cut=Part.makeBox(20-2*r,14,depth,V(30+r,23,z))
    cut=cut.fuse(Part.makeBox(20,14-2*r,depth,V(30,23+r,z)))
    for x in (30+r,50-r):
        for y in (23+r,37-r):
            cut=cut.fuse(Part.makeCylinder(r,depth,V(x,y,z)))
    return cut.removeSplitter()
result={}
for case,z in (("through",0),("blind",3)):
    file=work/(case+".step")
    Part.makeBox(80,60,20).cut(outline(z,20-z)).removeSplitter().exportStep(str(file))
    body=Part.read(str(file))
    assert body.isValid() and len(body.Solids)==1
    corners=[]
    for f in body.Faces:
        a=f.Surface
        if isinstance(a,Part.Cylinder):
            assert abs(abs(a.Axis.z)-1)<1e-8
            corners.append([round(a.Center.x,6),round(a.Center.y,6),round(a.Radius,6),
                            round(f.BoundBox.ZMin,6),round(f.BoundBox.ZMax,6)])
        else:
            assert isinstance(a,Part.Plane)
    assert len(corners)==4
    spans={tuple(c[3:]) for c in corners}
    (low,high),=spans
    wall=low-body.BoundBox.ZMin
    # Середина определяется измерением угловых граней; проверяем материал из B-Rep.
    xc=sum(p[0] for p in corners)/4
    yc=sum(p[1] for p in corners)/4
    assert not body.isInside(V(xc,yc,(high+low)/2),1e-6,False)
    assert body.isInside(V(xc,yc,body.BoundBox.ZMin+.5),1e-6,False)==(wall>0)
    expected=Part.makeBox(80,60,20).cut(outline(low,high-low))
    assert max(body.cut(expected).Volume,expected.cut(body).Volume)<1e-7
    result[case]={"corners":sorted(corners),"wall":wall,"depth":high-low,"volume":body.Volume,
                  "termination":"blind" if wall else "through"}
print(json.dumps(result))
""",lib,str(work)]))


def sheet(path,data,*,invert_profile=False,wrong_radius=False):
    s=Sheet(path,420,297)
    s.rect(20,5,415,292,.6)
    s.text(100,31,"А–А",4.6)
    s.text(215,31,"Проба: замкнутое окно",4.6,False)
    s.text(215,42,"А3   1:1   Не для производства",3.9,False)
    s.text(215,56,"Окно 20×14; 4 угла R0,07–0,10",3.9,False)
    s.text(215,66,"Высота 20 ±0,10",3.9,False)
    label="сквозное" if data["termination"]=="through" else "глубина 17 ±0,10"
    s.text(215,76,label,3.9,False)
    s.rect(60,102,140,162,.6)
    s.c.setLineWidth(.6*U)
    s.c.roundRect(*s.p(90,139),20*U,14*U,(.10 if wrong_radius else .08)*U,stroke=1,fill=0)
    for x in (54,146):
        s.line((x-3,132),(x+3,132),.76)
        s.line((x,141),(x,132))
        s.arrow(x,132,0,-1)
        s.text(x,146,"А",4)
    floor=data["wall"]
    if invert_profile:
        floor=3 if not floor else 0
    if floor:
        outlines=[[(60,50),(90,50),(90,70-floor),(110,70-floor),(110,50),
                   (140,50),(140,70),(60,70)]]
    else:
        outlines=[[(60,50),(90,50),(90,70),(60,70)],[(110,50),(140,50),(140,70),(110,70)]]
    for poly in outlines:
        s.hatch(poly,1,3)
        s.poly(poly,.6)
    s.finish()


def audit(path,data):
    with fitz.open(path) as doc:
        page,=doc
        paths=page.get_drawings()
        def canon(p):
            return tuple(round(v/U,3) for v in p)

        strokes=set()
        plan=[]
        for d in paths:
            if d["type"]!="s" or (d["width"] or 0)<.49*U:
                continue
            if round(d["rect"].y0/U,3)>=102:
                plan.append(tuple((e[0],*(canon(p) if hasattr(p,"x") else
                                           tuple(round(v/U,3) for v in p) if hasattr(p,"tl") else p
                                           for p in e[1:])) for e in d["items"]))
            for e in d["items"]:
                if e[0]=="l":
                    strokes.add(tuple(sorted(map(canon,e[1:]))))
                elif e[0]=="re":
                    r=e[1]
                    for p,q in ((r.tl,r.tr),(r.tr,r.br),(r.br,r.bl),(r.bl,r.tl)):
                        strokes.add(tuple(sorted(map(canon,(p,q)))))
        # Сверяем именно четыре векторные четверти, не прямоугольник охвата.
        arcs=[edge for path in plan for edge in path if edge[0]=="c"]
        radii=sorted(round(abs(edge[-1][0]-edge[1][0]),3) for edge in arcs)
        deltay=sorted(round(abs(edge[-1][1]-edge[1][1]),3) for edge in arcs)
        expected=sorted(c[2] for c in data["corners"])
        if radii!=expected or deltay!=expected:
            raise ValueError("PDF_EDM_RADII: не подтверждены четыре дуги углов окна.")
        def segment(p,q):
            return tuple(sorted((p,q))) in strokes

        floor=50+data["depth"]
        if not (segment((90,50),(90,floor)) and segment((110,50),(110,floor))):
            raise ValueError("PDF_EDM_SECTION: стенки не совпадают с глубиной в STEP.")
        if segment((90,floor),(110,floor))!=(data["termination"]=="blind"):
            raise ValueError("PDF_EDM_SECTION: неверное окончание.")
        label="сквозное" if data["termination"]=="through" else "глубина 17 ±0,10"
        if label not in page.get_text():
            raise ValueError("PDF_EDM_TERMINATION: нет согласованной надписи.")
        return plan,Counter(w[4] for w in page.get_text("words"))


with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    g=geometry(work,sys.argv[1])
    assert abs(g["blind"]["volume"]-g["through"]["volume"]-839.98351858)<5e-6
    assert [g[k]["depth"] for k in ("through","blind")]==[20,17]
    assert [c[:3] for c in g["blind"]["corners"]]==[c[:3] for c in g["through"]["corners"]]
    assert {c[2] for c in g["blind"]["corners"]}=={.08}
    plans=[]
    for name,data in g.items():
        path=work/(name+".pdf")
        sheet(path,data)
        plan,words=audit(path,data)
        plans.append(plan)
        bad=work/(name+"-bad.pdf")
        sheet(bad,data,invert_profile=True)
        with fitz.open(bad) as doc:
            assert words==Counter(w[4] for w in doc[0].get_text("words"))
        try:audit(bad,data)
        except ValueError as exc:assert str(exc).startswith("PDF_EDM_SECTION"),exc
        else:raise AssertionError(name)
    assert plans[0]==plans[1]
    radius=work/"radius-bad.pdf"
    sheet(radius,g["blind"],wrong_radius=True)
    try:audit(radius,g["blind"])
    except ValueError as exc:assert str(exc).startswith("PDF_EDM_RADII"),exc
    else:raise AssertionError("Принята дуга иного радиуса.")
    expected={
        ".25":("installed_wire_excluded",F(-25,1000)),
        ".20":("no_positive_gap",0),
        ".15":("geometry_only_requires_confirmation",F(25,1000)),
        ".10":("geometry_only_requires_confirmation",F(50,1000)),
    }
    for wire,(verdict,gap) in expected.items():
        r=assess(g["through"]["termination"],(".07",".10"),wire)
        assert r=={"verdict":verdict,"max_radial_gap_budget_mm":gap,
                   "process_confirmed":False,"cycle_time_min":None}
    assert assess(g["blind"]["termination"],(".07",".10"),".15")["verdict"]=="blind_excludes_through_cut"
    assert assess("through",(".07",".10"),None)["verdict"]=="unverified_input"
print("PASS: пара моделей, два разреза с прежним текстом и отсев проволоки.")
