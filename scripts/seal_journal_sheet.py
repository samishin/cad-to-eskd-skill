"""А3: цилиндрическая шейка, зона контакта и независимый контроль макроследа."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from early_auxiliary_contract import verify as verify_selected_auxiliary, verify_dimension_move
from partial_datum_sheet import vertical
from runout_shaft_sheet import finish
from z_bracket_sheet import dim,leader
from seal_journal_geometry import OUTER,validate

OX,CY=58,115

def pt(x,r=0):
    return OX+2*x,CY-2*r

def dash(s):
    s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])

def draw(path,g,r,defect=""):
    validate(r)
    if g["cylinders"]!=[[1,30,40],[30,34,36],[34,57,40],[57,69,52],[70,94,28],[77,95,10]]:
        raise ValueError("PDF_INTAKE")
    s=Sheet(path,420,297)
    s.c.setTitle(r["designation"]+" • Вал уплотнительный")
    s.rect(20,5,415,292,.54)
    s.poly([pt(x,z) for x,z in OUTER]+[pt(x,-z) for x,z in reversed(OUTER)],.58)
    for x,z in ((1,20),(30,18),(34,18),(57,20),(69,26),(70,14),(94,14)):
        s.line(pt(x,z),pt(x,-z),.52)
    dash(s)
    s.line(pt(-5),pt(101),.21);s.c.setDash([2.4*U,1.25*U])
    for z in (5,-5):s.line(pt(77,z),pt(95,z),.24)
    s.line(pt(77,5),pt(77,-5),.24);s.c.setDash()
    def hd(xa,za,xb,zb,y,t):
        dim(s,pt(xa,za),pt(xb,zb),(pt(xa)[0],y),(pt(xb)[0],y),t)
    for x,y,z,t in ((95,18 if defect=="old_layout" else 23,13,"95 ±0,10"),(70,28 if defect=="old_layout" else 30,25,"70 ±0,08"),
                    (57,38,26,"57 ±0,08"),(34,48,20,"34 ±0,05"),(30,58,20,"30 ±0,05")):
        hd(0,19,x,z,y,t)
    for x,d,a,label in ((42,40,1,"⌀40  0/−0,04"),
                        (153,40,44,"⌀40 ±0,04"),(210,52,61,"⌀52 ±0,10"),
                        (265,28,92,"⌀28 ±0,05")):
        if x in (153,210):
            # Маскируем осевую в зоне размерного числа.
            s.c.setFillColorRGB(1,1,1)
            s.c.rect(*s.p(x-6,CY+15),5.9*U,30*U,stroke=0,fill=1)
            s.c.setFillColorRGB(0,0,0)
        vertical(s,x,pt(a,d/2)[1],pt(a,-d/2)[1],pt(a)[0],pt(a)[0],label)
    leader(s,pt(32,-18),(135,174),"⌀36 ±0,08")
    hd(77,-5,95,-13,161,"18 ±0,10")
    leader(s,pt(.5,-19.5),(68,173),"1 × 45°")
    leader(s,pt(69.5,-25.5),(213,178),"1 × 45°")
    leader(s,pt(94.5,13.5),(259,62),"1 × 45°")
    finish(s,pt(16,20),"Ra 0,32")
    finish(s,pt(48,20),"Ra 1,6")
    # Жирная штрихпунктирная линия только над рабочей зоной, выноска без ложного уступа.
    a,b=(pt(x)[0] for x in ((42.1,43.9) if defect=="wrong_zone" else (11.1,12.9)))
    s.c.setDash([1.2*U,.35*U,.25*U,.35*U])
    s.line((a,72.9),(b,72.9),.63);s.c.setDash()
    leader(s,((a+b)/2,72.9),(59,66),"Зона Z")
    for z in (18,-18):
        x,y=pt(84,z)
        s.line((x,y-2.8),(x,y+2.8),.66)
        s.line((x-10,y),(x,y),.30);s.arrow(x,y,1,0)
        s.text(x-5,y-2+(.5 if z<0 else 0),"А",7.36)
    # Вынесенное поперечное сечение на сверлении, не условный осевой вырез.
    cx,cy=340,112
    s.text(cx,66,"А–А",7.36)
    from math import cos,sin,tau
    arcs=[[(cx+r0*cos(tau*i/96),cy+r0*sin(tau*i/96)) for i in range(96)] for r0 in (28,10)]
    s.hatch(arcs[0],1,4)
    s.c.setFillColorRGB(1,1,1);s.poly(arcs[1],fill=1);s.c.setFillColorRGB(0,0,0)
    for radius in (28,10):
        s.c.setLineWidth(.58*U);s.c.circle(*s.p(cx,cy),radius*U)
    dash(s)
    for p,q in (((cx-33,cy),(cx+33,cy)),((cx,cy-33),(cx,cy+33))):s.line(p,q,.22)
    s.c.setDash()
    vertical(s,379,102,122,340,340,"⌀10 +0,10/0",True)
    rows=(
      "1. Зона Z: от 11,10 до 12,90 мм от левого торца. Границы условные.",
      "2. В зоне Z модуль угла винтового следа не более "+("0,08°" if defect=="angle" else "0,05°")+".",
      "3. По зоне Z контролировать Ra и винтовой след раздельно.",
      "4. Стенка и плоское дно отверстия — Ra 3,2; прочие неотмеченные поверхности — Ra 6,3.",
      "5. Неуказанные предельные отклонения углов ±1°. Не допускаются заусенцы.",
    )
    for k,t in enumerate(rows):
        if defect=="drop_control" and k==2:continue
        s.text(231,192+8*k,t,3.55,False)
    s.text(28,278,"Учебный образец. Не для производства.",3.7,False)
    form1(s,designation=r["designation"],name=r["name"],material=r["material"],scale="2:1",
          page_format="А3",revision=r["revision"],auxiliary=(defect!="auxiliary_missing"))
    s.finish()

def audit(path,g,r):
    with TemporaryDirectory() as t:
        ref=Path(t)/"compare.pdf"
        draw(ref,g,r)
        with fitz.open(path) as a,fitz.open(ref) as b:
            page,=a
            verify_form1(page,page_format="А3",designation=r["designation"],name=r["name"],
                         material=r["material"],scale="2:1",revision=r["revision"])
            verify_selected_auxiliary(page,r["designation"]);verify_dimension_move(page,r["designation"])
            for box,code in (((57,61,151,78),"PDF_ZONE"),((230,185,414,226),"PDF_TT"),
                             ((22,7,410,191),"PDF_VIEWS_AND_DIMENSIONS")):
                c=fitz.Rect(*(v*U for v in box));m=fitz.Matrix(3,3)
                args={"clip":c,"matrix":m,"colorspace":fitz.csGRAY}
                if (page.get_text("words",clip=c)!=b[0].get_text("words",clip=c)
                        or page.get_pixmap(**args).samples!=b[0].get_pixmap(**args).samples):
                    raise ValueError(code)
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"format":"А3",
            "zone_um":r["seal_zone_um"],"actual_lead_known":False}
