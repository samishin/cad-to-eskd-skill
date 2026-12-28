"""А2 учебного вала: рабочие размеры и круг контроля торцевого биения."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from partial_datum_sheet import vertical
from z_bracket_sheet import dim
from runout_shaft_geometry import validate, OUTER, BORE

CX, CY, OX = 116, 121, 264

def xy(x,r):return OX+2*x,CY-2*r

def chain(s):
    s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])

def circle(s,r,w=.6):
    s.c.setLineWidth(w*U)
    s.c.circle(*s.p(CX,CY),r*U)

def hdim(s,x0,r0,x1,r1,y,t):
    dim(s,xy(x0,r0),xy(x1,r1),(xy(x0,0)[0],y),(xy(x1,0)[0],y),t)

def vdim(s,x,sz,anchor,label,short=False):
    a=xy(anchor,sz/2); b=xy(anchor,-sz/2)
    vertical(s,x,a[1],b[1],a[0],b[0],label,short)

def depth(s,anchors,source,y,t):
    a,b=(xy(x,0)[0] for x in anchors)
    for x,r in zip((a,b),source):
        s.line((x,xy(0,r)[1]),(x,y-2 if y<CY else y+2),.22)
    s.line((a-4,y),(a,y),.22);s.line((b,y),(b+4,y),.22)
    s.line((b+4,y),(b+27,y),.22)
    s.arrow(a,y,1,0);s.arrow(b,y,-1,0)
    s.text(b+15,y-1.6,t,3.55)

def frame(s,defect):
    x,y=457,61
    s.rect(x,y,x+41,y+8,.22)
    for v in (x+9,x+31):s.line((v,y),(v,y+8),.22)
    s.line((x+2.2,y+6.6),(x+6.7,y+1.5),.3)
    s.poly([(x+6.7,y+1.5),(x+5.9,y+3.9),(x+4.4,y+2.8)],fill=1)
    if defect=="total":s.line((x+4,y+6.6),(x+8,y+2.4),.3)
    s.text(x+20,y+5.3,"0,02",3.7)
    s.text(x+36,y+5.3,"А",3.7)
    u,v=xy(84,24 if defect=="wrong_target" else 30)
    s.line((u,v),(u+8,v),.24)
    s.line((u+8,v),(x,y+4),.24)
    s.arrow(u,v,-1,0)

def finish(s,tip,val):
    x,y=tip
    s.line((x-2,y-3),(x,y),.25);s.line((x,y),(x+3.6,y-6),.25)
    s.line((x+3.6,y-6),(x+23,y-6),.25)
    s.text(x+4.5,y-7.4,val,3.55,False)


def draw(path,g,r,defect=""):
    validate(r)
    if g["face_radii_mm"]!=[22.,34.] or g["datum_x_mm"]!=[20,58]:
        raise ValueError("RUNOUT_PDF_INTAKE")
    s=Sheet(path,594,420);s.c.setTitle(r["designation"]+" • Вал фланцевый")
    s.rect(20,5,589,415,.5)
    for rr in (72,68,44,12):circle(s,rr)
    chain(s)
    s.line((CX-80,CY),(CX+80,CY),.22);s.line((CX,CY-80),(CX,CY+80),.22)
    if defect!="no_circle":circle(s,48 if defect=="wrong_circle" else 60,.22)
    s.c.setDash()
    for tr in (CY-83,CY+83):
        s.line((CX,tr-3),(CX,tr+3),.65)
        s.line((CX-10,tr),(CX,tr),.38);s.arrow(CX,tr,1,0)
        s.text(CX-15,tr-2+(6 if tr>CY else 0),"Б",7.33)

    s.text(351,21,"Б–Б",7.33)
    contour=[xy(x,radius) for x,radius in [*OUTER,*BORE[:-1],
        *[(x,-radius) for x,radius in reversed(BORE[:-1])],
        *[(x,-radius) for x,radius in reversed(OUTER)]]]
    s.hatch(contour,1,4);s.poly(contour,.6)
    chain(s);s.line((OX-11,CY),(OX+183,CY),.22);s.c.setDash()
    hdim(s,0,12,20,15,37,"20 ±0,10")
    hdim(s,0,12,58,22,29,"58 ±0,10")
    hdim(s,0,-12,70,-36,208,"70 ±0,10")
    hdim(s,0,-12,84,-34,221,"84 ±0,10")
    depth(s,(82,84),(36,34),32,"2 ±0,05")
    depth(s,(82,84),(-22,-34),197,"2 ±0,05")
    vdim(s,243,24,0,"⌀24 ±0,05")
    for x,diam,a,label in ((328,30,32,"⌀30 h6"),(388,44,60,"⌀44 ±0,10")):
        w=s.c.stringWidth(label,"Drawing",3.55*U)/U
        s.c.setFillColorRGB(1,1,1)
        s.c.rect(*s.p(x-6,CY+w/2+.7),5.8*U,(w+1.4)*U,stroke=0,fill=1)
        s.c.setFillColorRGB(0,0,0)
        vdim(s,x,diam,a,label)
    vdim(s,486,12,82,"⌀12 +0,10",short=True)
    vdim(s,503,44,84,"⌀44 +0,10")
    vdim(s,527,68,84,"⌀68 ±0,08")
    vdim(s,553,72,82,"⌀72 ±0,10")
    bx=280 if defect=="wrong_datum" else 328
    by=xy(0,-12 if defect=="wrong_datum" else -15)[1]
    s.line((bx,by),(bx,by+10),.22)
    s.poly([(bx-2.2,by+10),(bx+2.2,by+10),(bx,by+6)],fill=1)
    s.line((bx,by+10),(bx,by+14),.22)
    s.rect(bx-4,by+14,bx+4,by+22,.22);s.text(bx,by+19.7,"А",3.75)
    frame(s,defect)
    finish(s,xy(37,15),"Ra 0,8")
    # Ra на плоском кольце привязана текстом, чтобы не перекрывать рамку биения.
    notes=(
        ("1. Допуск в рамке относится к торцевому биению рабочего кольца на окружности "
         +("⌀48" if defect=="wrong_text" else "⌀60")),
        "    относительно базы А.",
        "2. Окружность штрихпунктирная, показана только для контроля. Уступ по ней не выполнять.",
        "3. Рабочее торцевое кольцо — Ra 1,6; стенка и дно глухого отверстия ⌀12 — Ra 3,2.",
        "4. Остальные поверхности — Ra 6,3, кроме поверхности с отдельным обозначением.",
        "5. Глубина отверстия ⌀12 от дна расточки ⌀44: 32 ±0,10 мм. Дно отверстия плоское.",
        "6. Острые кромки притупить, не более 0,15 мм.",
    )
    for i, t in enumerate(notes):s.text(405,270+i*8,t,3.65,False)
    s.text(35,309,"Предельные размеры базовой шейки, мм",4,False)
    s.rect(35,316,230,340,.25)
    for x in (100,165): s.line((x,316),(x,340),.22)
    s.line((35,328),(230,328),.22)
    for x,t,n in zip((67.5,132.5,197.5),
                     ("Обозначение","Наименьший размер","Наибольший размер"),
                     ("⌀30 h6","29,987","30,000")):
        s.text(x,323.5,t,3.55);s.text(x,335.5,n,3.65)
    s.text(35,372,"Учебный образец. Не для производства.",3.85,False)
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
            curves = [d for d in page.get_drawings() if len(d["items"])==4
                      and all(item[0]=="c" for item in d["items"])]
            ring = [d for d in curves if all(abs(a/U-b)<.04 for a,b in
                          zip(d["rect"],(CX-60,CY-60,CX+60,CY+60)))]
            if len(ring)!=1 or ring[0]["dashes"]=="[] 0":
                raise ValueError("PDF_RUNOUT_CIRCLE")
            def compare(box,code):
                rec=fitz.Rect(*(v*U for v in box));args={"clip":rec,"matrix":fitz.Matrix(3,3),
                    "colorspace":fitz.csGRAY}
                if (page.get_text("words",clip=rec)!=b[0].get_text("words",clip=rec)
                        or page.get_pixmap(**args).samples!=b[0].get_pixmap(**args).samples):
                    raise ValueError(code)
            compare((36,24,197,216),"PDF_RUNOUT_VIEW")
            compare((427,58,499,82),"PDF_RUNOUT_FRAME")
            compare((263,145,338,175),"PDF_RUNOUT_DATUM")
            compare((235,15,563,229),"PDF_RUNOUT_SECTION")
            compare((404,260,588,325),"PDF_RUNOUT_REQUIREMENTS")
            compare((31,303,234,345),"PDF_RUNOUT_REQUIREMENTS")
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"sheet":"А2",
            "manufacturing_release_allowed":False,"path_diameter_mm":60}
