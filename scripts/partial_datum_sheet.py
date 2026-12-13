"""А2 опоры: размерная привязка части подошвы, а не только буква базы."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from partial_datum_geometry import validate
from z_bracket_sheet import dim

X0,X1,Z0,Z1,VY=70,310,155,75,220
HOLE_X=186

def vertical(s,x,a,b,left,right,label,short=False):
    for y,src in ((a,left),(b,right)):
        s.line((src,y),(x-1 if x<src else x+1,y),.22)
    s.line((x,a-22 if short else a),(x,b+4 if short else b),.22)
    s.arrow(x,a,0,1 if short else -1);s.arrow(x,b,0,-1 if short else 1)
    s.c.saveState();s.c.translate(*s.p(x-1.6,a-12 if short else (a+b)/2))
    s.c.rotate(90);s.c.setFont("Drawing",3.55*U);s.c.drawCentredString(0,0,label);s.c.restoreState()

def basic(s,x,y,t,framed=True):
    if framed:s.rect(x-4,y-8,x+4,y-.7,.22)
    s.text(x,y-2.2,t,3.55)

def base_dims(s,a,b,origin,boxed=True):
    for x in (a,b,origin):s.line((x,158),(x,187),.22)
    for start,end,t in ((a,b,"30"),(min(origin,a if origin<a else b),max(origin,a if origin<a else b),"10")):
        s.line((start,185),(end,185),.22)
        s.arrow(start,185,-1,0);s.arrow(end,185,1,0)
        basic(s,(start+end)/2,185,t,boxed)

def datum_line(s,x1,x2,defect=""):
    s.c.setDash([6*U,1.4*U,1.2*U,1.4*U])
    s.line((X0 if defect=="whole" else x1,157),(X1 if defect=="whole" else x2,157),.65)
    s.c.setDash()
    x=x1+33 if defect!="leader" else 263
    s.poly([(x-2.25,157),(x+2.25,157),(x,161)],fill=1)
    s.line((x,161),(x,164),.22)
    s.rect(x-4,164,x+4,172,.22);s.text(x,169.5,"А",3.9)

def draw(path,g,r,defect=""):
    validate(r)
    if g["datum_x_mm"]!=[10,40] or g["bore_mm"]!=[58,30,18]:
        raise ValueError("PDF_INTAKE")
    s=Sheet(path,594,420)
    s.c.setTitle(r["designation"]+" • Ограниченная база")
    s.rect(20,5,589,415,.5)
    s.text(190,21,"Б–Б",4.9)
    L=[(70,155),(70,87),(94,87),(94,75),(168,75),(168,155)]
    R=[(204,75),(310,75),(310,155),(204,155)]
    for p in (L,R):
        s.hatch(p,1,5);s.poly(p,.6)
    s.c.setDash([6*U,1.4*U,1.2*U,1.4*U])
    s.line((186,68),(186,161),.22);s.c.setDash()
    vertical(s,40,75,155,94,70,"40 ±0,10")
    vertical(s,57,75,87,94,70,"6 ±0,10",short=True)
    dim(s,(70,87),(94,75),(70,56),(94,56),"12 ±0,10")
    dim(s,(168,75),(204,75),(168,54),(204,54),"⌀18 ±0,05")
    # Как продолжение диаметральной размерной линии, а не стрелка в стенку.
    if defect=="wall":
        s.line((204,94),(230,94),.22);s.arrow(204,94,-1,0)
        s.line((230,94),(230,54),.22);s.line((230,54),(249,54),.22)
    else:
        s.line((204,54),(249,54),.22)
    s.rect(249,50,287,58,.22)
    for x in (257,279):s.line((x,50),(x,58),.22)
    s.line((251,56),(255,56),.27);s.line((253,52),(253,56),.27)
    s.text(268,55.6,"⌀0,05",3.55);s.text(283,55.6,"А",3.55)
    a,b,end=(230,290,310) if defect=="right" else (90,150,70)
    datum_line(s,a,b,defect)
    base_dims(s,a,b,end,defect!="unboxed")

    s.rect(X0,VY,X1,VY+120,.6)
    s.line((94,VY),(94,VY+120),.6)
    s.c.setLineWidth(.6*U);s.c.circle(*s.p(HOLE_X,VY+60),18*U)
    s.c.setDash([6*U,1.4*U,1.2*U,1.4*U])
    for a,b in (((162,280),(210,280)),((186,256),(186,304))):s.line(a,b,.22)
    s.c.setDash()
    for x in (62,318):
        s.line((x-3,280),(x+4,280),.62)
        s.line((x,290),(x,280),.42);s.arrow(x,280,0,-1)
        s.text(x,297,"Б",4.2)
    dim(s,(70,220),(186,280),(70,207),(186,207),"58 ±0,10")
    vertical(s,336,220,280,310,204,"30 ±0,10")
    vertical(s,350,220,340,310,310,"60 ±0,10")
    dim(s,(70,340),(310,340),(70,357),(310,357),"120 ±0,20")

    s.text(391,42,"Технические требования",4.5,False)
    for i,t in enumerate(("1. База А — выделенная полоса подошвы на",
                  "    всю её ширину; границы показаны в Б–Б.",
                  "2. Ra отверстия не более 1,6 мкм; поверхности",
                  "    полосы А — не более 1,6 мкм.",
                  "3. Ra остальных поверхностей не более 6,3 мкм.",
                  "4. Острые кромки притупить, не более 0,15 мм.")):
        s.text(391,57+9*i,t,3.75,False)
    s.text(391,129,"Учебный образец. Не для производства.",3.8,False)
    form1(s,designation=r["designation"],name=r["name"],material=r["material"],scale="2:1",
          page_format="А2",revision=r["revision"],auxiliary=False)
    s.finish()

def audit(path,g,r):
    validate(r)
    with TemporaryDirectory() as work:
        ref=Path(work)/"reference.pdf"
        draw(ref,g,r)
        with fitz.open(path) as a,fitz.open(ref) as b:
            page,=a
            verify_form1(page,page_format="А2",designation=r["designation"],name=r["name"],
                         material=r["material"],scale="2:1",revision=r["revision"])
            lines=[]
            for p in page.get_drawings():
                if p["color"] is None or max(p["color"])>.1:continue
                for item in p["items"]:
                    if item[0]=="l":
                        q=tuple(tuple(round(v/U,3) for v in x) for x in item[1:])
                        lines.append((q,(p["width"] or 0)/U,p["dashes"]))
            x1,x2=(X0+2*x for x in g["datum_x_mm"])
            if not any(k==((x1,157),(x2,157)) and abs(w-.65)<.02
                       and d and d!="[] 0" for k,w,d in lines):
                raise ValueError("PDF_DATUM_RANGE")
            if not any(k==((204,54),(249,54)) and abs(w-.22)<.02 for k,w,_ in lines):
                raise ValueError("PDF_AXIS_FCF")
            for x0,y0,x3,y3,error in ((60,153,314,174,"PDF_DATUM_LINK"),
                      (66,175,314,193,"PDF_BASIC_DIMENSIONS"),(163,44,292,61,"PDF_AXIS_FCF"),
                      (33,13,316,152,"PDF_SECTION"),(54,199,357,367,"PDF_PLAN"),
                      (388,35,580,135,"PDF_REQUIREMENTS")):
                args={"clip":fitz.Rect(*(v*U for v in (x0,y0,x3,y3))),"matrix":fitz.Matrix(3,3),
                      "colorspace":fitz.csGRAY}
                if page.get_pixmap(**args).samples!=b[0].get_pixmap(**args).samples:
                    raise ValueError(error)
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"sheet":"А2",
            "manufacturing_release_allowed":False}
