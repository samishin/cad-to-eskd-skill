"""Два фазовых макета с зубчатым контуром и узкий тест привязки PDF."""

import cmath
from hashlib import sha256
import math
from pathlib import Path
import sys
import tempfile

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"scripts"),sys.argv[1]]
import FreeCAD,Part
from assembly_sheet import Sheet,U
from gear_handedness import handedness

V = FreeCAD.Vector
N=30
BETA=20
D=2*N/math.cos(math.radians(BETA))
K=math.degrees(2*math.tan(math.radians(BETA))/D)
P=360/N
HANDS={"А":"правое","Б":"левое"}
AXIAL={"А":(10,24),"Б":(42,56)}
MARKS={"А":(54,56),"Б":(118,56)}
TARGETS={"А":(65,71),"Б":(130,71)}
CELLS={"А":(199,226),"Б":(226,253)}


def reject(code,fn,*args):
    try:
        fn(*args)
    except ValueError as exc:
        assert str(exc).startswith(code),exc
    else:
        raise AssertionError(code)


def body(z,hand):
    # Фазовый макет: четыре вершины на период. Не эвольвентный венец.
    def ring(h):
        pts=[]
        for i in range(N):
            for theta,rad in ((-.43,29),(-.17,34),(.17,34),(.43,29)):
                a=math.radians(P*(i+theta)+hand*K*h+2)
                pts.append(V(rad*math.cos(a),rad*math.sin(a),z+h))
        return Part.makePolygon(pts+pts[:1])
    return Part.makeLoft([ring(h) for h in (0,7,14)],True,True)


def phases(s,z0):
    out=[]
    for z in (z0+1,z0+5,z0+9,z0+13):
        plane=Part.makePlane(80,80,V(-40,-40,z))
        cut=s.section(plane)
        tips=[math.atan2(a.Point.y,a.Point.x) for a in cut.Vertexes
              if math.hypot(a.Point.x,a.Point.y)>33]
        if len(tips)!=N*2:
            raise ValueError("GEAR_TEETH: сечение не подтверждает ожидаемые вершины.")
        harmonic=sum(cmath.exp(1j*N*a) for a in tips)/len(tips)
        if abs(harmonic)<.4:
            raise ValueError("GEAR_TEETH: периодическая фаза неоднозначна.")
        out.append((z,math.degrees(cmath.phase(harmonic))/N))
    return out


def read(path,sha):
    if sha256(path.read_bytes()).hexdigest()!=sha:
        raise ValueError("GEAR_HASH: не этот STEP.")
    shapes=Part.read(str(path))
    if not shapes.isValid() or len(shapes.Solids)!=2:
        raise ValueError("GEAR_BODY: не два валидных тела макета.")
    remaining=list(shapes.Solids)
    found={}
    for tag,(a,b) in AXIAL.items():
        matches=[s for s in remaining if abs(s.BoundBox.ZMin-a)<1e-6 and abs(s.BoundBox.ZMax-b)<1e-6]
        if len(matches)!=1:
            raise ValueError("GEAR_POSITION: потеряна физическая область венца.")
        s,=matches
        remaining.remove(s)
        sign=handedness(phases(s,a),N,D,25)
        if sign["hand"]!=HANDS[tag]:
            raise ValueError("GEAR_HAND: направление не совпало в этом венце.")
        found[tag]=sign
    return found


def pdf(path,mode=""):
    s=Sheet(path,297,210)
    s.text(33,26,"Проба привязки. Не чертёж детали.",4,False)
    for i,tag in enumerate(HANDS):
        x=51+i*65
        s.rect(x,71,x+28,110,.6)
        start=MARKS[tag]
        stop=TARGETS[tag]
        if mode=="swap_target":
            stop=TARGETS["Б" if tag=="А" else "А"]
        s.line((start[0],start[1]+2),stop)
        s.text(*start,tag,4)
        l,u=CELLS[tag]
        s.text((l+u)/2,52,tag,4)
        s.text((l+u)/2,65,"2",3.7)
        s.text((l+u)/2,76,"20°",3.7)
        hand_key=("Б" if tag=="А" else "А") if mode=="swap_hand" else tag
        s.text((l+u)/2,87,HANDS[hand_key],3.7)
        for y in (45,55,67,78,90):
            s.line((l,y),(u,y))
    for x in (154,199,226,253):
        s.line((x,45),(x,90))
    for y in (45,55,67,78,90):
        s.line((154,y),(199,y))
    for y,value in ((52,"Венец"),(65,"Модуль"),(76,"Угол β"),(87,"Направление")):
        s.text(157,y,value,3.55,False)
    s.finish()


def audit(path,found):
    with fitz.open(path) as doc:
        page,=doc
        raster=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
        def rect(x0,y0,x1,y1):
            return fitz.Rect(*(v*U for v in (x0,y0,x1,y1)))
        def loc(p,q):
            return max(abs(p.x/U-q[0]),abs(p.y/U-q[1]))<.04
        def ink(box):
            return any(raster.pixel(x,y)[0]<160
                       for x in range(round(3*box.x0)+3,round(3*box.x1)-3)
                       for y in range(round(3*box.y0)+3,round(3*box.y1)-3))
        lines=[a[1:] for d in page.get_drawings() for a in d["items"] if a[0]=="l"]
        for tag,(x,y) in MARKS.items():
            l,u=CELLS[tag]
            if (page.get_text(clip=rect(x-5,y-5,x+5,y+1)).strip()!=tag
                    or not any(loc(a,(x,y+2)) and loc(b,TARGETS[tag]) for a,b in lines)):
                raise ValueError("GEAR_PDF_LEADER: буква связана не с тем венцом.")
            for y0,y1,value in ((47,54,tag),(59,67,"2"),(70,78,"20°"),(81,89,found[tag]["hand"])):
                area=rect(l+2,y0,u-2,y1)
                if page.get_text(clip=area).strip()!=value or not ink(area):
                    raise ValueError("GEAR_PDF_COLUMN: значение отсутствует, закрыто или находится в чужой колонке.")


with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)
    good=tmp/"pair.step"
    reflected=tmp/"mirror.step"
    blank=tmp/"blank.step"
    a,b=body(10,1),body(42,-1)
    # Обратный порядок STEP не меняет смысл венцов.
    Part.Compound([b,a]).exportStep(str(good))
    ma,mb=(s.copy().mirror(V(),V(0,1,0)) for s in (a,b))
    assert max(abs(p.Volume-q.Volume) for p,q in ((a,ma),(b,mb)))<1e-6
    Part.Compound([ma,mb]).exportStep(str(reflected))
    Part.Compound([Part.makeCylinder(34,14,V(0,0,10)),Part.makeCylinder(34,14,V(0,0,42))]).exportStep(str(blank))
    h=lambda p:sha256(p.read_bytes()).hexdigest()
    found=read(good,h(good))
    for tag,d in found.items():
        root=BETA if tag=="А" else -BETA
        assert d["beta_interval_deg"][0] < root < d["beta_interval_deg"][1],d
    reject("GEAR_HASH",read,reflected,h(good))
    reject("GEAR_HAND",read,reflected,h(reflected))
    reject("GEAR_TEETH",read,blank,h(blank))
    far=phases(a,10)
    p,q=far[0][1],far[-1][1]
    assert -4.17 < (q-p+P/2)%P-P/2 < -4.15
    reject("GEAR_ALIAS",handedness,[far[0],far[1],far[-1]],N,D,25)
    reject("GEAR_SIGN",handedness,[(1,0),(5,0),(9,0)],N,D,25)
    reject("GEAR_PHASE",handedness,[(1,0),(5,2.6),(9,0)],N,D,25)

    p=tmp/"good.pdf"
    pdf(p)
    audit(p,found)
    for m,code in (("swap_target","GEAR_PDF_LEADER"),("swap_hand","GEAR_PDF_COLUMN")):
        q=tmp/(m+".pdf")
        pdf(q,m)
        with fitz.open(p) as g,fitz.open(q) as bad:
            assert sorted(g[0].get_text().split())==sorted(bad[0].get_text().split())
        reject(code,audit,q,found)
    with fitz.open(p) as document:
        page=document[0]
        before=page.get_text()
        page.draw_rect(fitz.Rect(*(t*U for t in (201,81,224,89))),color=None,fill=(1,1,1))
        assert before==page.get_text()
        q=tmp/"mask.pdf"
        document.save(q)
    reject("GEAR_PDF_COLUMN",audit,q,found)
print("Два венца: STEP и PDF подтверждены; 6 геометрических отказов и 3 подмены PDF.")
