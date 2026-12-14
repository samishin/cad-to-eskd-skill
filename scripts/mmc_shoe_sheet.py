"""А3: знак Ⓜ расположен в ячейке допуска отверстия, не базы."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from partial_datum_sheet import vertical
from z_bracket_sheet import dim
from mmc_shoe_geometry import validate

def datum(s,x,y,t,direction):
    if direction=="left":
        s.poly([(x,y-2.2),(x,y+2.2),(x-4,y)],fill=1)
        s.line((x-4,y),(x-11,y),.22);s.rect(x-19,y-4,x-11,y+4,.22);s.text(x-15,y+1.4,t,3.55)
    else:
        s.poly([(x-2.2,y),(x+2.2,y),(x,y+4)],fill=1)
        s.line((x,y+4),(x,y+9),.22);s.rect(x-4,y+9,x+4,y+17,.22);s.text(x,y+14.4,t,3.55)

def frame(s,defect):
    s.rect(153,54,208,62,.22)
    for x in (161,183,191,199):s.line((x,54),(x,62),.22)
    s.c.setLineWidth(.25*U);s.c.circle(*s.p(157,58),2.1*U)
    s.line((154.1,58),(159.9,58),.25);s.line((157,55.1),(157,60.9),.25)
    s.text(170,59.35,"⌀0,05",3.55)
    for x,t in zip((187,195,203),"АБВ" if defect!="reorder" else "АВБ"):
        s.text(x,59.35,t,3.55)
    if defect!="none":
        x=196.8 if defect=="on_datum" else 179.1;y=58
        s.c.setLineWidth(.25*U);s.c.circle(*s.p(x,y),2.05*U)
        s.text(x,y+1.05,"L" if defect=="lmc" else "M",2.75)

def draw(path,g,r,defect=""):
    validate(r)
    if g["controlled_xy_mm"]!=[32,28]:raise ValueError("PDF_INTAKE")
    s=Sheet(path,420,297);s.c.setTitle(r["designation"]+" • Действующая граница")
    s.rect(20,5,415,292,.5);s.text(112,19,"Г–Г",4.55)
    for p in ([(62,100),(62,82),(76,82),(76,76),(89,76),(89,100)],
              [(99,76),(162,76),(162,100),(99,100)]):
        s.hatch(p,1,4);s.poly(p,.6)
    s.c.setDash([5*U,1.2*U,1.2*U,1.2*U]);s.line((94,70),(94,105),.22);s.c.setDash()
    dim(s,(62,82),(76,76),(62,42),(76,42),"14 ±0,10")
    vertical(s,48,76,82,76,62,"6 ±0,10",short=True)
    vertical(s,177,76,100,162,162,"24 ±0,10")
    for x in (89,99):s.line((x,76),(x,56),.22)
    s.line((84,58),(146,58),.22);s.arrow(89,58,1,0);s.arrow(99,58,-1,0)
    s.text(110,55.8,"⌀10",3.7,False)
    s.text(120,54.1,"+0,060",2.65,False);s.text(120,57.1,"0",2.65,False)
    if defect=="wall":
        s.line((153,58),(148,80),.22);s.line((148,80),(99,80),.22);s.arrow(99,80,-1,0)
    else:s.line((146,58),(153,58),.22)
    frame(s,defect)
    datum(s,62,92,"Б","left");datum(s,145,100,"А","down")

    s.rect(62,151,162,221,.60);s.line((76,151),(76,221),.6)
    for x,y,d in ((94,193,10),(138,169,6)):
        s.c.setLineWidth(.60*U);s.c.circle(*s.p(x,y),d*.5*U)
        s.c.setDash([5*U,1.2*U,1.2*U,1.2*U])
        s.line((x-8,y),(x+8,y),.22);s.line((x,y-8),(x,y+8),.22);s.c.setDash()
    s.text(148,166,"II",3.55)
    for x in (55,168):
        s.line((x-3,193),(x+3,193),.6)
        s.line((x,201),(x,193),.42);s.arrow(x,193,0,-1);s.text(x,208,"Г",3.9)
    for x,y in ((62,151),(94,193)):s.line((x,y),(x,140),.22)
    s.line((62,142),(94,142),.22);s.arrow(62,142,-1,0);s.arrow(94,142,1,0)
    s.text(78,139.5,"32",3.55)
    if defect!="unbox":s.rect(73,134.5,83,141.1,.22)
    for x,y in ((62,221),(89,193)):s.line((x,y),(39,y),.22)
    s.line((42,193),(42,221),.22);s.arrow(42,193,0,-1);s.arrow(42,221,0,1)
    s.text(35.2,208.3,"28",3.55);s.rect(30.2,203,40.2,210,.22)
    datum(s,130,221,"В","down")
    dim(s,(62,221),(162,221),(62,252),(162,252),"100 ±0,20")
    vertical(s,179,151,221,162,162,"70 ±0,20")

    s.text(235,31,"Технические требования",4.35,False)
    for i,t in enumerate(("1. Отверстие ⌀10 — сквозное.",
                    "2. Отверстие II: ⌀6 ±0,08, сквозное;",
                    "    от плоскостей Б и В: 76 ±0,10 и 52 ±0,10.",
                    "3. Ra отверстия ⌀10 и подошвы А ≤ 1,6 мкм;",
                    "    остальных поверхностей ≤ 6,3 мкм.",
                    "4. Острые кромки притупить до 0,15 мм.")):
        s.text(235,44+i*8,t,3.5,False)
    s.text(235,129,"Учебный образец. Не для производства.",3.7,False)
    form1(s,designation=r["designation"],name=r["name"],material=r["material"],scale="1:1",
          page_format="А3",revision=r["revision"],auxiliary=False)
    s.finish()

def audit(path,g,r):
    validate(r)
    with TemporaryDirectory() as work:
        ref=Path(work)/"reference.pdf"
        draw(ref,g,r)
        with fitz.open(path) as a,fitz.open(ref) as b:
            page,=a
            verify_form1(page,page_format="А3",designation=r["designation"],name=r["name"],
                         material=r["material"],scale="1:1",revision=r["revision"])
            def compare(box,code):
                rec=fitz.Rect(*(v*U for v in box));args={"clip":rec,"matrix":fitz.Matrix(4,4),
                    "colorspace":fitz.csGRAY}
                if (page.get_text("words",clip=rec)!=b[0].get_text("words",clip=rec)
                        or page.get_pixmap(**args).samples!=b[0].get_pixmap(**args).samples):
                    raise ValueError(code)
            compare((175,54.1,182.5,61.8),"PDF_MMC_FEATURE_CELL")
            compare((183.1,54.1,207.8,61.8),"PDF_MMC_DATUM_ORDER")
            compare((144,53,154,84),"PDF_MMC_TARGET")
            compare((69,133,85,143),"PDF_MMC_BASIC_32")
            compare((25,185,173,241),"PDF_MMC_PLAN_DATUM")
            compare((26,15,212,119),"PDF_MMC_SECTION")
            compare((231,25,412,135),"PDF_MMC_REQUIREMENTS")
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"sheet":"А3",
            "manufacturing_release_allowed":False}
