"""Однолистовой вал: проверка стороны лыски независимо от текста."""
from hashlib import sha256
from math import acos, cos, sin, tau, sqrt
from pathlib import Path
import fitz
from assembly_sheet import Sheet, U
from form1_layout import form1, verify_form1

MAT="Сталь 45 ГОСТ 1050-2013"
FLATS=[["Y",15,60,74],["Z",15,30,46]]
CONTRACT=dict(designation="СПУРВ.0043",name="Вал с лысками",revision="01",material=MAT,
              manufacturing_release_allowed=False,flats=FLATS)
WIDTH=594
HEIGHT=420
XC=(344,483)
YC=123

def validate(r,g):
    if any(r.get(k)!=v for k,v in CONTRACT.items()) or g.get("flats")!=FLATS:
        raise ValueError("INDEXED_FLATS_CONTRACT")

def points(cx, angle, radius=40):
    a=acos(.75)
    return [(cx+radius*cos(angle+a+(tau-2*a)*i/160),
             YC+radius*sin(angle+a+(tau-2*a)*i/160)) for i in range(161)]

def chord(cx, angle):
    p=points(cx,angle)
    return p[-1],p[0]

def ax(s,a,b):
    s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])
    s.line(a,b,.2)
    s.c.setDash()

def hd(s,x0,x1,y,start,label):
    for x,z in zip((x0,x1),start):
        s.line((x,z),(x,y+1 if y>z else y-1),.22)
    s.line((x0,y),(x1,y),.22)
    s.arrow(x0,y,-1,0);s.arrow(x1,y,1,0)
    s.text((x0+x1)/2,y-1.6,label,3.8)

def vd(s,x,y0,y1,start,label):
    for y in (y0,y1):
        s.line((start,y),(x+1 if x>start else x-1,y),.22)
    s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1)
    s.c.saveState();s.c.translate(*s.p(x-1.4,(y0+y1)/2))
    s.c.rotate(90);s.c.setFont("Drawing",3.8*U);s.c.drawCentredString(0,0,label);s.c.restoreState()

def views(s):
    left=68
    for cy,lo,hi in ((113,30,46),(254,60,74)):
        contour=[(0,-12),(20,-12),(20,-20),(lo,-20),(lo,-15),(hi,-15),(hi,-20),
                 (80,-20),(80,-12),(100,-12),(100,12),(80,12),(80,20),(20,20),(20,12),(0,12)]
        s.poly([(left+2*x,cy+2*z) for x,z in contour],.6)
        for x in (20,80):s.line((left+2*x,cy-24),(left+2*x,cy+24),.6)
        ax(s,(left-5,cy),(left+206,cy))
    for x in (128,160):
        s.line((x,254-2*sqrt(175)),(x,254+2*sqrt(175)),.6)
    for sign in (-1,1):
        z=254+sign*2*sqrt(175)
        s.line((128,z),(160,z),.6)
    hd(s,68,268,36,(89,89),"100 ±0,15")
    hd(s,68,108,52,(89,73),"20 ±0,10")
    hd(s,68,228,65,(89,73),"80 ±0,10")
    hd(s,68,128,171,(137,143),"30 ±0,10")
    hd(s,128,160,184,(143,143),"16 ±0,10")
    hd(s,68,188,192,(230,224),"60 ±0,10")
    hd(s,188,216,204,(224,224),"14 ±0,10")
    vd(s,47,89,137,68,"⌀24 ±0,03")
    vd(s,282,89,137,268,"⌀24 ±0,03")
    vd(s,301,73,153,228,"⌀40 ±0,05")
    for x,letter in ((144,"А"),(202,"Б")):
        for y in (70,156):
            s.line((x,y-4),(x,y+4),.6)
            s.line((x-9,y),(x,y),.33);s.arrow(x,y,1,0)
            s.text(x-13,71.4 if y==70 else 164,letter,7.88)

TT=("1. Обе лыски: Ra не более 1,6 мкм; цилиндры ⌀24: Ra не более 0,8 мкм.",
    "2. Остальные обработанные поверхности: Ra не более 6,3 мкм.",
    "3. Плоскости лысок взаимно перпендикулярны: 90° ±30′;",
    "    расположение сторон сверять по сечениям А–А и Б–Б.",
    "4. Острые кромки притупить, не более 0,2 мм.",
    "Учебный образец. Не для производства.")

def draw(path,g,r,defect=""):
    validate(r,g)
    s=Sheet(path,WIDTH,HEIGHT)
    s.c.setTitle(r["designation"]+" • "+r["name"])
    s.rect(20,5,589,415,.5)
    views(s)
    for i,(cx,angle,header) in enumerate(zip(XC,(-tau/4,tau/2),("А–А","Б–Б"))):
        display=0 if i==1 and defect=="mirror" else angle
        poly=points(cx,display)
        s.hatch(poly,1,4);s.poly(poly,.6)
        ax(s,(cx-45,YC),(cx+45,YC))
        ax(s,(cx,YC-45),(cx,YC+45))
        s.text(cx,66,header,7.88)
        if i==0:
            vd(s,cx+49,YC-30,YC,cx,"15 ±0,05")
        else:
            hd(s,cx-30,cx,175,(YC+2*sqrt(175),YC+43),"15 ±0,05")
    for i,line in enumerate(TT):
        s.text(408,272+9*i,line,3.9,False)
    form1(s,designation=r["designation"],name=r["name"],material=r["material"],scale="2:1",
          page_format="А2",revision=r["revision"],auxiliary=False)
    s.finish()

def audit(path,g,r):
    validate(r,g)
    with fitz.open(path) as d:
        page,=d
        verify_form1(page,page_format="А2",designation=r["designation"],name=r["name"],
                     material=r["material"],scale="2:1",revision=r["revision"])
        segments=[]
        for drawing in page.get_drawings():
            if abs((drawing["width"] or 0)/U-.6)>.02:
                continue
            for op,*p in drawing["items"]:
                if op=="l":
                    a,b=[(round(t.x/U,2),round(t.y/U,2)) for t in p]
                    segments.append(tuple(sorted((a,b))))
        for cx,angle in zip(XC,(-tau/4,tau/2)):
            a,b=chord(cx,angle)
            key=tuple(sorted(tuple(round(z,2) for z in p) for p in (a,b)))
            if key not in segments:
                raise ValueError("INDEXED_FLATS_PDF_CHORD")
            for u in (.19,.42,.71):
                x,y=[(1-u)*a[j]+u*b[j] for j in (0,1)]
                pix=page.get_pixmap(matrix=fitz.Matrix(4,4),
                    clip=fitz.Rect((x-.2)*U,(y-.2)*U,(x+.2)*U,(y+.2)*U),colorspace=fitz.csGRAY)
                if not any(z<110 for z in pix.samples):
                    raise ValueError("INDEXED_FLATS_PDF_INK")
        clean=" ".join(page.get_text().split())
        for label in ("А–А","Б–Б","16 ±0,10","14 ±0,10","90° ±30′","Ra не более 1,6","15 ±0,05"):
            if label not in clean:
                raise ValueError("INDEXED_FLATS_PDF_LABEL "+label)
    return {"pdf_sha256":sha256(Path(path).read_bytes()).hexdigest(),"indexed_flats":2}
