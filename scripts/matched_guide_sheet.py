"""Один А2 для невзаимозаменяемых половин и общей расточки."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from partial_datum_sheet import vertical
from z_bracket_sheet import dim
from matched_guide_geometry import validate

X0,X1,CX,CY=67,291,179,128
VY=236
TARGETS=((128,96),(128,160))

def label(s,tip,elbow,caption):
    s.line(elbow,tip,.24)
    x,y=elbow
    length=s.c.stringWidth(caption,"Drawing",3.55*U)/U
    s.line(elbow,(x+length+4,y),.24)
    s.c.circle(*s.p(*tip),.58*U,fill=1,stroke=0)
    s.text(x+1.5,y-1.6,caption,3.55,False)

def draw(path,g,r,defect=""):
    validate(r)
    if g["body_roles"]!=["lower","upper"] or g["common_bore_mm"]!=40:raise ValueError("PDF_INTAKE")
    s=Sheet(path,594,420);s.c.setTitle(r["designation"]+" • Совместно растачиваемый комплект")
    s.rect(20,5,589,415,.5)
    y1,y2=CY-60,CY+60
    contour=[(67,y1),(95,y1),(95,y1+10),(263,y1+10),(263,y1),(291,y1),
             (291,y2),(263,y2),(263,y2-10),(95,y2-10),(95,y2),(67,y2)]
    s.poly(contour,.6)
    s.line((67,CY),(139,CY),.52);s.line((219,CY),(291,CY),.52)
    s.c.setLineWidth(.6*U);s.c.circle(*s.p(CX,CY),40*U)
    s.c.setDash([6*U,1.3*U,1.1*U,1.3*U]);s.line((135,CY),(223,CY),.24)
    s.line((CX,80),(CX,175),.24);s.c.setDash()
    # Одна диаметральная линия проходит через центр и охватывает обе половины.
    a,b=(147,152),(211,104)
    if defect=="half_size":
        a,b=(147,104),(211,104)
    s.line(a,b,.24)
    if defect!="half_size":
        s.arrow(*a,-.8,.6);s.arrow(*b,.8,-.6)
    else:
        s.arrow(*a,-1,0);s.arrow(*b,1,0)
    s.line(b,(231,89),.24);s.line((231,89),(277,89),.24)
    s.text(238,85.5,"⌀40",4.1,False)
    s.text(250,84.2,"+0,020",2.9,False);s.text(250,88,"0",2.9,False)
    upper,lower=TARGETS
    label(s,upper,(99,63),"М1 (верх)")
    label(s,upper if defect=="same_mark" else lower,(145,194),"М2 (низ)")
    vertical(s,48,y1,CY,67,67,"2 × 30 ±0,10")
    vertical(s,304,y1,y1+10,291,263,"2 × 5 ±0,10",short=True)
    dim(s,(67,y2),(291,y2),(67,214),(291,214),"112 ±0,20")
    dim(s,(67,y1),(CX,88),(67,48),(CX,48),"56 ±0,080")
    for x,dx in ((67,28),(263,28)):
        dim(s,(x,y1),(x+dx,y1),(x,31),(x+dx,31),"14 ±0,10")
    s.text(179,13,"Вид с торца",4.35)

    s.rect(67,VY,291,VY+152,.6)
    s.line((95,VY),(95,VY+152),.6);s.line((263,VY),(263,VY+152),.6)
    for x,z in ((7,18),(105,18),(7,58),(105,58)):
        x=67+2*x;y=VY+2*z
        s.c.setLineWidth(.6*U);s.c.circle(*s.p(x,y),8*U)
        s.c.setDash([5*U,1.2*U,1.2*U,1.2*U])
        s.line((x-11,y),(x+11,y),.22);s.line((x,y-11),(x,y+11),.22);s.c.setDash()
    for y in (VY-7,VY+159):
        s.line((CX,y-3),(CX,y+3),.62)
        s.line((CX-9,y),(CX,y),.42);s.arrow(CX,y,1,0);s.text(CX-14,y+1.4,"А",4.2)
    label(s,(113,VY),(99,231),"Z0")
    vertical(s,307,VY,VY+152,291,291,"76 ±0,15")

    s.text(456,22,"А–А",4.2)
    for flip in (-1,1):
        ya,yb=CY+flip*40,CY+flip*50
        p=[(380,ya),(532,ya),(532,yb),(380,yb)]
        s.c.saveState();s.c.clipPath(s.path(p),stroke=0,fill=0)
        for k in range(275,765,4 if flip==1 else 5):
            s.line((k,0),(k-flip*220,220),.22)
        s.c.restoreState();s.poly(p,.6)
    s.c.setDash([6*U,1.3*U,1.1*U,1.3*U]);s.line((374,CY),(539,CY),.22);s.c.setDash()
    s.text(456,194,"Расточка сквозная по всей длине",3.75)
    s.text(333,208,"Технические требования",4.6,False)
    lines=(
        "1. Расточку окончательно обработать в совместно закреплённой паре.",
        "2. Ось расточки: отклонение от плоскости стыка не более 0,02 мм.",
        "3. Ra расточки ≤ 1,6 мкм; стыка ≤ 3,2 мкм; прочих поверхностей ≤ 6,3 мкм.",
        "4. Половины разных комплектов не взаимозаменяемы.",
        "5. На торце в местах М1 и М2 нанести один номер комплекта на обе половины.",
        "6. Четыре отверстия ⌀8 +0,15, сквозные через обе половины;",
        "    X от левой грани: 7 и 105; Z от торца Z0: 18 и 58; отклонения ±0,15.",
        "7. Острые кромки притупить до 0,15 мм.",
    )
    for i,t in enumerate(lines):
        if i==3 and defect=="no_pair":continue
        s.text(333,222+i*8,t,3.60,False)
    s.text(333,304,"Учебный образец. Не для производства.",3.8,False)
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
            lines=set()
            for item in page.get_drawings():
                if abs((item["width"] or 0)/U-.24)>.02:continue
                for op,*pts in item["items"]:
                    if op=="l":
                        lines.add(tuple(tuple(round(v/U,3) for v in q) for q in pts))
            for elbow,tip,code in (((99,63),TARGETS[0],"PDF_MARK_UPPER"),
                                   ((145,194),TARGETS[1],"PDF_MARK_LOWER")):
                if (elbow,tip) not in lines:raise ValueError(code)
            for x0,y0,x1,y1,code in ((139,82,281,157,"PDF_SHARED_BORE"),(96,54,138,101,"PDF_MARK_UPPER"),
                     (120,155,171,197,"PDF_MARK_LOWER"),(329,243,582,259,"PDF_PAIR_RULE"),
                     (36,11,312,219,"PDF_END"),(46,224,315,401,"PDF_PLAN"),
                     (366,15,550,201,"PDF_SECTION"),(329,206,587,309,"PDF_REQUIREMENTS")):
                args={"clip":fitz.Rect(*(v*U for v in (x0,y0,x1,y1))),"matrix":fitz.Matrix(3,3),
                      "colorspace":fitz.csGRAY}
                if page.get_pixmap(**args).samples!=b[0].get_pixmap(**args).samples:raise ValueError(code)
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"sheet":"А2",
            "manufacturing_release_allowed":False}
