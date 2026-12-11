"""Два зеркальных исполнения: STEP после повторного импорта и разрезы в PDF."""
from hashlib import sha256
from pathlib import Path
from subprocess import check_output
import json
import math
import sys
import tempfile

import fitz

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from assembly_sheet import Sheet, U

GEOMETRY = """
import json, sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
V=FreeCAD.Vector
folder=Path(sys.argv[2])
def plate(side):
    b=Part.makeBox(60,44,10,V(-30,-12,0))
    for x,y,r in ((0,0,2),(0,20,2.5),(-18,0,3),(18,0,3)):
        b=b.cut(Part.makeCylinder(r,10,V(x,y,0)))
    return b.cut(Part.makeCylinder(5,2,V(side*18,0,0))).removeSplitter()

def anchors(body):
    assert body.isValid() and len(body.Solids)==1
    roles={}
    for e in body.Edges:
        if isinstance(e.Curve,Part.Circle):
            c=e.Curve
            assert abs(e.Length-2*3.141592653589793*c.Radius)<1e-6
            roles.setdefault(round(c.Radius,6),[]).append(c.Center)
    assert {r:len(c) for r,c in roles.items()}=={2:2,2.5:2,3:4,5:2}
    base,top=sorted(roles[2],key=lambda p:min((p-q).Length for q in roles[5]))
    up=top-base
    assert abs(up.Length-10)<1e-6
    height=lambda p:(p-base).dot(up)/up.Length
    step,entry=sorted(roles[5],key=height,reverse=True)
    assert abs(height(entry))<1e-6 and abs(height(step)-2)<1e-6
    # Цековка — именно единый нижний цилиндр; двух произвольных окружностей недостаточно.
    floors=[]
    for f in body.Faces:
        a=f.Surface
        if isinstance(a,Part.Cylinder) and abs(a.Radius-5)<1e-6:
            assert abs((a.Center-entry).cross(up).Length)<1e-6
            floors.append(f.Area)
    assert len(floors)==1 and abs(floors[0]-20*3.141592653589793)<1e-6
    p1=max(roles[2.5],key=height)
    assert abs(height(p1)-10)<1e-6 and abs((p1-top).dot(up))<1e-6
    along=p1-top
    right=up.cross(along)*(-1/(up.Length*along.Length))
    x=(step-base).dot(right)
    # Центр цековки действительно соосен одному из отверстий Ø6.
    assert sum((step-p).cross(up).Length<1e-6 for p in roles[3])==2
    assert abs(abs(x)-18)<1e-6
    p=[top,p1,base,step]
    sign=(p1-top).dot((base-top).cross(step-top))
    return {'det':round(sign,6),'x':round(x,6),'box':
           [body.BoundBox.XLength,body.BoundBox.YLength,body.BoundBox.ZLength],
           'volume':body.Volume, 'd2':[round((a-b).Length**2,6) for i,a in enumerate(p) for b in p[i+1:]]}

output={}
for name,side,rotate in (('base',1,False),('mirror',-1,False),
                         ('base_rotated',1,True),('mirror_rotated',-1,True)):
    p=folder/(name+'.step')
    b=plate(side)
    if rotate:
        b.rotate(V(0,0,0),V(1,2,3),73)
        b.translate(V(100,50,30))
    b.exportStep(str(p))
    output[name]=anchors(Part.read(str(p)))
print(json.dumps(output))
"""

IDS = ("УЧ.0020", "УЧ.0020-01")
XS = (112, 304)
TOP, BASE, SCALE = 62, 82, 2


def reject(code):
    raise ValueError(code)


def verify_execution(path, data, execution, declared_sha):
    if sha256(path.read_bytes()).hexdigest() != declared_sha:
        reject("STEP_HASH")
    if data["det"] != (-3600, 3600)[execution]:
        reject("STEP_EXECUTION")


def section(x):
    # Прямоугольные контуры материала в разрезе y=0, координаты в мм модели.
    if x == 18:
        return [[(-30, 0), (-21, 0), (-21, 10), (-30, 10)],
                [(-15, 0), (-2, 0), (-2, 10), (-15, 10)],
                [(2, 0), (13, 0), (13, 2), (15, 2), (15, 10), (2, 10)],
                [(21, 10), (21, 2), (23, 2), (23, 0), (30, 0), (30, 10)]]
    return [[(-u, z) for u, z in pp] for pp in section(18)]


def pdf(path, sides, labels=IDS, masked=False):
    s = Sheet(path, 420, 297)
    s.rect(20, 5, 415, 292, .6)
    for n, (ox, side, ident) in enumerate(zip(XS, sides, labels)):
        name = "А" if n == 0 else "Б"
        s.text(ox, 24, ident, 5)
        if n:
            s.text(ox, 34, "Зеркальное исполнение", 3.6)
        s.text(ox, 44, f"{name}–{name}", 4.5)
        for pp in section(side):
            poly = [(ox + SCALE*x, BASE - SCALE*z) for x,z in pp]
            s.hatch(poly, 1, 4)
            s.poly(poly, .6)
        for x in (-18, 0, 18):
            s.c.setDash([5*U, 1*U, 1*U, 1*U])
            s.line((ox + SCALE*x, TOP - 3), (ox + SCALE*x, BASE + 3), .2)
            s.c.setDash()
        oy = 160
        s.rect(ox-60, oy-64, ox+60, oy+24, .6)
        for x, y, d in ((-18,0,6),(0,0,4),(18,0,6),(0,20,5)):
            s.c.setLineWidth(.6*U)
            s.c.circle(*s.p(ox + SCALE*x, oy - SCALE*y), d*U, stroke=1, fill=0)
        for x in (ox-69,ox+69):
            s.line((x-3,oy),(x+3,oy),.7)
            s.line((x,oy+8),(x,oy),.3)
            s.arrow(x,oy,0,-1)
            s.text(x,oy+14,name,4)
        s.text(ox, 192, "Вид сверху", 4)
    s.text(35, 223, "Проверка различения зеркальных исполнений.", 4, False)
    s.text(35, 235, "Цековка Ø10, глубина 2 мм, со стороны нижней плоскости.", 4, False)
    s.text(35, 247, "А3 · 2:1 · Учебная проба. Не для производства.", 4, False)
    if masked:
        x = XS[0]+SCALE*14
        y = BASE-SCALE*2
        s.c.setFillColorRGB(1,1,1)
        s.c.rect(*s.p(x-.4,y+.4),.8*U,.8*U,stroke=0,fill=1)
    s.finish()


def audit(path, x_values):
    with fitz.open(path) as doc:
        page, = doc
        assert abs(page.rect.width / U - 420) < .001
        assert abs(page.rect.height / U - 297) < .001
        paths = page.get_drawings()
        def point(p):
            return round(p.x/U,3),round(p.y/U,3)
        def key(a,b):
            return tuple(sorted((a,b)))
        edges={key(point(i[1]),point(i[2])) for d in paths
               if d['type']=='s' and abs(d['width']/U-.6)<.01
               for i in d['items'] if i[0]=='l'}
        pix=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
        def ink(x,y):
            ix,iy=round(x*U*3),round(y*U*3)
            return min(pix.pixel(ix+dx,iy+dy)[0]
                       for dx in (-1,0,1) for dy in (-1,0,1))<100
        assert "Цековка Ø10, глубина 2 мм" in page.get_text()
        plans=[]
        for ox,ident,x in zip(XS,IDS,x_values):
            labels=[w[4] for w in page.get_text('words')
                    if abs((w[0]+w[2])/2/U-ox)<20 and w[3]/U<30]
            if labels!=[ident]:
                reject("PDF_EXECUTION_LABEL")
            # Две полки на высоте ступени по CAD и их фактическая видимость;
            # на противоположном Ø6 такой ступени быть не должно.
            y=BASE-SCALE*2
            for sign in (-1,1):
                center=ox+sign*SCALE*18
                for a,b in ((center-10,center-6),(center+6,center+10)):
                    present=key((a,y),(b,y)) in edges
                    expected=sign*x>0
                    if present!=expected or (expected and not ink((a+b)/2,y)):
                        reject("PDF_SECTION_STEP")
            plan=[]
            for d in paths:
                if d['type']=='s' and abs(d['width']/U-.6)<.01 and all(e[0]=='c' for e in d['items']):
                    r=d['rect']
                    if abs((r.x0+r.x1)/2/U-ox)<50 and 90<r.y0/U<165:
                        plan.append(tuple(round(v,3) for v in
                            (r.x0/U-ox,r.y0/U,r.x1/U-ox,r.y1/U)))
            plans.append(sorted(plan))
        assert plans[0]==plans[1] and len(plans[0])==4


def fails(code, fn, *args):
    try:
        fn(*args)
    except ValueError as exc:
        assert str(exc)==code, exc
    else:
        raise AssertionError(f"Мутация не отклонена: {code}")


def run(w, lib):
    g=json.loads(check_output(["/usr/bin/python3","-c",GEOMETRY,lib,str(w)]))
    for name in g:
        assert g[name]["d2"]==[400,100,388,500,788,328]
        assert math.isclose(g[name]["volume"],25411.969110,abs_tol=1e-6)
    assert g["base"]["box"]==g["mirror"]["box"]==[60,44,10]
    def file(name):
        p=w/(name+".step")
        return p,g[name],sha256(p.read_bytes()).hexdigest()
    for i,name in enumerate(("base","mirror")):
        for case in (name,name+"_rotated"):
            p,d,h=file(case)
            verify_execution(p,d,i,h)
    for case in ("base","base_rotated"):
        p,d,h=file(case)
        fails("STEP_EXECUTION",verify_execution,p,d,1,h)
    sides=[g[n]["x"] for n in ("base","mirror")]
    p=w/"section-proof.pdf"
    pdf(p,sides)
    audit(p,sides)
    for name,options,code in (
        ("wrong-section",{"sides":sides[::-1]},"PDF_SECTION_STEP"),
        ("wrong-labels",{"labels":IDS[::-1]},"PDF_EXECUTION_LABEL"),
        ("hidden-step",{"masked":True},"PDF_SECTION_STEP"),
    ):
        q=w/(name+".pdf")
        pdf(q,**({"sides":sides}|options))
        fails(code,audit,q,sides)
    print("OK: 4 STEP, 2 подмены STEP с правильным хешем, 3 мутации конечного PDF.")


if __name__=="__main__":
    if len(sys.argv)==3:
        target=Path(sys.argv[2]).resolve()
        target.mkdir(parents=True,exist_ok=True)
        run(target,sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as work:
            run(Path(work),sys.argv[1])
