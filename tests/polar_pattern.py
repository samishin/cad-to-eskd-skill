"""Два регулярных массива: поворот детали допустим, поворот отверстий — нет."""
import json
from math import cos, dist, hypot, radians, sin
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from assembly_sheet import Sheet,U
from polar_pattern import check_group

CAD=r"""
import json,sys,math
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
V=FreeCAD.Vector
folder=Path(sys.argv[2])
def cutDisk(outer=0,inner=0,drift=0,turn=False):
    base=Part.makeCylinder(70,18)
    holes=[(0,0,15),(22,0,2.5)]
    for n,r,a,s in ((6,50,12+outer,4),(4,32,-18+inner,3)):
        for k in range(n):
            angle=math.radians(a+k*360/n+(drift if k==1 and n==6 else 0))
            holes.append((r*math.cos(angle),r*math.sin(angle),s))
    for x,y,r in holes:
        base=base.cut(Part.makeCylinder(r,18,V(x,y,0)))
    if turn:
        base.rotate(V(0,0,0),V(0,0,1),37)
        base.translate(V(93,-65,11))
    return base.removeSplitter()

def measured(path):
    body=Part.read(str(path))
    assert body.isValid() and len(body.Solids)==1
    cyl={}
    for face in body.Faces:
        a=face.Surface
        if isinstance(a,Part.Plane):
            continue
        assert isinstance(a,Part.Cylinder) and abs(abs(a.Axis.z)-1)<1e-6
        assert abs(face.BoundBox.ZLength-18)<1e-6
        cyl.setdefault(round(a.Radius,6),set()).add((round(a.Center.x,7),round(a.Center.y,7)))
    assert {r:len(c) for r,c in cyl.items()}=={70:1,15:1,2.5:1,3:4,4:6}
    center,=cyl.pop(70)
    bore,=cyl.pop(15)
    pin,=cyl.pop(2.5)
    assert math.dist(center,bore)<1e-6 and abs(math.dist(center,pin)-22)<1e-6
    return {'center':center,'pin':pin,'inner':sorted(cyl[3]),'outer':sorted(cyl[4]),'volume':body.Volume}

results={}
for key,options in (
    ('nominal',{}),('turned',{'turn':True}),('outer',{'outer':2}),
    ('both',{'outer':2,'inner':2}),('one',{'drift':2}),
):
    p=folder/(key+'.step')
    cutDisk(**options).exportStep(str(p))
    results[key]=measured(p)
print(json.dumps(results))
"""

# Независимые номиналы авторского примера, не подстройка по STEP.
CONTRACT={"outer":{"count":6,"radius":50,"angle":12},"inner":{"count":4,"radius":32,"angle":-18}}


def positive(model, role, **overrides):
    args=dict(center=model["center"],pin=model["pin"],normal_sign=1,**CONTRACT[role])
    return check_group(model[role],**(args|overrides))


def reject(code, f, *args, **kwargs):
    try:
        f(*args,**kwargs)
    except ValueError as exc:
        assert str(exc).startswith(code),exc
    else:
        raise AssertionError(code)


def on_paper(model, group):
    # Вид в системе штифта; физический поворот всей детали на листе не меняет фазу.
    ox,oy=model["center"]
    px,py=model["pin"]
    norm=hypot(px-ox,py-oy)
    ux,uy=(px-ox)/norm,(py-oy)/norm
    return [(109+1.5*((x-ox)*ux+(y-oy)*uy),149-1.5*(-(x-ox)*uy+(y-oy)*ux)) for x,y in group]


def sheet(p,model,*,drop=False,swap=False):
    s=Sheet(p,420,297)
    s.rect(20,5,415,292,.6)
    for r,group in ((70,[model["center"]]),(15,[model["center"]]),(2.5,[model["pin"]]),
                    (3,model["inner"]),(4,model["outer"])):
        for x,y in on_paper(model,group):
            s.c.setLineWidth(.6*U)
            s.c.circle(*s.p(x,y),1.5*r*U,stroke=1,fill=0)
    def ray(i,point):
        cx,cy=on_paper(model,[point])[0]
        u,v=(cx-109),(cy-149)
        length=hypot(u,v)
        tip=(cx,cy)
        head=(tip[0]-u/length*8,tip[1]-v/length*8)
        s.line(head,tip)
        s.arrow(*tip,u/length,v/length)
        s.text(head[0]-v/length*4,head[1]+u/length*4,i,3.8)
    ray("0",model["pin"])
    near=[max(model[role],key=lambda p:on_paper(model,[p])[0][0]) for role in ("outer","inner")]
    if swap:
        near.reverse()
    if not drop:
        ray("1",near[0])
    ray("2",near[1])
    s.text(237,55,"Проверка ориентации отверстий",5,False)
    s.text(237,76,"0: луч от центра к установочному Ø5.",3.8,False)
    s.text(237,89,"1: 6 × Ø8, ⌀100, +12° от луча 0.",3.8,False)
    s.text(237,102,"2: 4 × Ø6, ⌀64, −18° от луча 0.",3.8,False)
    s.text(237,115,"Знак дан для взгляда с лицевой стороны.",3.8,False)
    s.text(237,138,"Проба; не для производства.",3.8,False)
    s.finish()


def audit_pdf(p, model):
    with fitz.open(p) as doc:
        page,=doc
        paths=page.get_drawings()
        def point(q):
            return q.x/U,q.y/U
        circles=[]
        anchors=[]
        for d in paths:
            items=d["items"]
            if d["type"]=="s" and len(items)==4 and all(e[0]=="c" for e in items):
                r=d["rect"]
                circles.append(((r.x0+r.x1)/(2*U),(r.y0+r.y1)/(2*U),r.width/(3*U)))
            if d["type"]=="f" and len(items)==3 and all(e[0]=="l" for e in items):
                anchors.append([point(e[1]) for e in items])
        expected=[(*point,r) for r,points in ((70,[model["center"]]),(15,[model["center"]]),
                  (2.5,[model["pin"]]),(3,model["inner"]),(4,model["outer"]))
                  for point in on_paper(model,points)]
        if len(circles)!=len(expected) or not all(any(dist(p,q)<.05 for q in circles) for p in expected):
            raise ValueError("PDF_PHASE_VIEW: не совпал вид фланца.")
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
        # Координаты концов выносок берём из учебных номиналов угла/радиуса,
        # а не из выбранного генератором порядка отверстий.
        def nominal_tip(role):
            req=CONTRACT[role]
            a=radians(req["angle"])
            return 109+1.5*req["radius"]*cos(a),149-1.5*req["radius"]*sin(a)
        for i,(p,label) in enumerate((
            ((142,149),"0: луч от центра к установочному Ø5."),
            (nominal_tip("outer"),"1: 6 × Ø8, ⌀100, +12° от луча 0."),
            (nominal_tip("inner"),"2: 4 × Ø6, ⌀64, −18° от луча 0."),
        )):
            area=fitz.Rect(236*U,(69+13*i)*U,408*U,(80+13*i)*U)
            printed=page.get_textbox(area).strip()
            if printed!=label:
                raise ValueError("PDF_PHASE_TEXT: нет угловой связи в нужной строке.")
            samples=pix.samples_mv
            for w in page.get_text("words",clip=area):
                x0,y0,x1,y1=map(lambda x:round(2*x),w[:4])
                if not any(min(samples[y*pix.stride+x0:y*pix.stride+x1],default=255)<140
                           for y in range(y0+1,y1-1)):
                    raise ValueError("PDF_PHASE_TEXT: угловое требование скрыто.")
            cx,cy=p
            x,y=round(cx*2*U),round(cy*2*U)
            visible=any(pix.pixel(x+dx,y+dy)[0]<100 for dx in (-1,0,1) for dy in (-1,0,1))
            if not visible or not any(dist(a[0],(cx,cy))<.05 for a in anchors):
                raise ValueError("PDF_PHASE_LEADER: нет выноски на нужный луч.")
            length=hypot(cx-109,cy-149)
            ux,uy=(cx-109)/length,(cy-149)/length
            tag=(cx-ux*8-uy*4,cy-uy*8+ux*4)
            labels=[w[4] for w in page.get_text("words") if abs((w[0]+w[2])/(2*U)-tag[0])<2
                     and abs((w[1]+w[3])/(2*U)-(tag[1]-1))<2]
            if labels!=[str(i)]:
                raise ValueError("PDF_PHASE_LEADER: перепутаны номера указателей.")


with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    g=json.loads(check_output(["/usr/bin/python3","-c",CAD,sys.argv[1],str(work)]))
    assert all(abs(m["volume"]-256547.168481)<5e-6 for m in g.values())
    original=g["nominal"]
    for case in ("nominal","turned"):
        assert [positive(g[case],k) for k in ("outer","inner")]==[12,72]
    for k in ("outer","inner"):
        assert positive(original|{k:list(reversed(original[k]))},k)==CONTRACT[k]["angle"]%(360/CONTRACT[k]["count"])
        reject("PHASE_LOCATION",positive,g["both"],k)
    assert positive(g["outer"],"inner")==72
    for case in ("outer","one"):
        reject("PHASE_LOCATION",positive,g[case],"outer")
    reject("PHASE_REFERENCE",positive,original,"outer",normal_sign=None)
    reject("PHASE_REQUIREMENT",positive,original,"outer",angle=None)
    reject("PHASE_LOCATION",positive,original,"outer",normal_sign=-1)
    assert abs(dist(max(original["outer"]),max(g["outer"]["outer"]))-1.745241)<1e-6
    baseline=work/"nominal.pdf"
    sheet(baseline,original)
    audit_pdf(baseline,original)
    rotated=work/"turned.pdf"
    sheet(rotated,g["turned"])
    audit_pdf(rotated,original)
    hidden=work/"hidden.pdf"
    with fitz.open(baseline) as doc:
        page=doc[0]
        angle,=[w for w in page.get_text("words") if w[4]=="+12°"]
        page.draw_rect(fitz.Rect(*angle[:4])+(-.3,-.3,.3,.3),color=None,fill=(1,1,1),overlay=True)
        doc.save(hidden)
    reject("PDF_PHASE_TEXT",audit_pdf,hidden,original)
    for fault in ("drop","swap"):
        p=work/(fault+".pdf")
        sheet(p,original,**{fault:True})
        reject("PDF_PHASE_LEADER",audit_pdf,p,original)
    p=work/"stale.pdf"
    sheet(p,g["both"])
    reject("PDF_PHASE_VIEW",audit_pdf,p,original)
print("PASS: пять повторно импортированных STEP, четыре отклонённых мутации PDF, оба массива проверены от штифта.")
