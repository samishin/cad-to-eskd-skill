"""Однолистовой СБ и отдельная спецификация альтернативных колец."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from partial_datum_sheet import vertical
from z_bracket_sheet import dim
from selective_support_geometry import ID,NAME,SECTIONS,validate

OX,Y=242,121
def xy(x,r):return OX+2*x,Y-2*r

def mark(s,tip,end,text):
    s.line(tip,end,.23)
    s.c.setLineWidth(.3*U);s.c.circle(*s.p(*tip),.58*U,stroke=0,fill=1)
    x,y=end
    s.line((x,y),(x+11,y),.23)
    s.text(x+5.5,y-1.6,text,4.2)

def dashed(s):
    s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])

def draw(path,g,r,defect=""):
    validate(r)
    if g["represented_position"]!=6 or g["gap_mm"]!=.2 or g["solids"]!=5:
        raise ValueError("SELECTIVE_DRAW_INTAKE")
    s=Sheet(path,594,420);s.c.setTitle(ID+" СБ")
    s.rect(20,5,589,415,.5)
    cx=114
    for radius in (70,36,24):
        s.c.setLineWidth(.6*U)
        s.c.circle(*s.p(cx,Y),radius*U)
    dashed(s);s.line((cx-76,Y),(cx+76,Y),.22);s.line((cx,Y-77),(cx,Y+77),.22);s.c.setDash()
    for y in (Y-82,Y+82):
        s.line((cx,y-3),(cx,y+3),.65)
        s.line((cx-11,y),(cx,y),.4);s.arrow(cx,y,1,0);s.text(cx-11,y-2,"Б",4.1)
    s.text(288,30,"Б–Б",4.5)
    for pos,d in SECTIONS.items():
        if pos==2:continue
        for a,b,i,o in d:
            for flip in (1,-1):
                poly=[xy(x,z*flip) for x,z in ((a,i),(a,o),(b,o),(b,i))]
                s.hatch(poly,1 if pos%2 else -1,3 if pos in (1,4) else 4)
                s.poly(poly,.6 if pos!=6 else .42)
    a=[(-12,12),(22,12),(22,18),(26,18),(26,12),(60,12)]
    s.poly([xy(x,q) for x,q in a+[(x,-q) for x,q in reversed(a)]],.6)
    dashed(s);s.line((211,Y),(373,Y),.22);s.c.setDash()
    dim(s,xy(0,35),xy(50,35),(242,41),(342,41),"50 ±0,15")
    dim(s,xy(-12,-12),xy(60,-12),(218,214),(362,214),"72 ±0,25")
    vertical(s,379,*[xy(50,q)[1] for q in (35,-35)],342,342,"⌀70 ±0,15")
    for tip,end,label in ((xy(4,27),(225,66),"1"),(xy(4,5),(210,94),"2"),
                          (xy(8,-15),(234,197),"3"), (xy(42,-15),(347,197),"4"),
                          (xy(28,-15),(290,197),"5" if defect=="callout" else "6")):
        mark(s,tip,end,label)
    # Область увеличенного изображения с выноской.
    s.c.setLineWidth(.21*U);s.c.circle(*s.p(*xy(30.1,14.4)),6*U)
    s.line(xy(31.3,17),(335,73),.22);s.line((335,73),(351,73),.22)
    s.text(343,71,"В",4.2)
    s.text(491,46,"В (20:1)",4.55)
    u=488;top,bot=81,155
    for a,b,d in ((437,u,-1),(u+4,544,1)):
        def wave(y):
            return [(a+(b-a)*j/12,y+(0,1.3,1.8,1.3,0,-1.3,-1.8,-1.3)[j%8])
                    for j in range(13)]
        edge1,edge2=wave(top),wave(bot)
        s.c.saveState();s.c.clipPath(s.path(edge1+edge2[::-1]),stroke=0,fill=0)
        for k in range(245,710,4):
            s.line((k,0),(k-d*305,305),.21)
        s.c.restoreState()
        for edge in (edge1,edge2,[(a,edge1[0][1]),(a,edge2[0][1])],
                     [(b,edge1[-1][1]),(b,edge2[-1][1])]):
            for x,y in zip(edge,edge[1:]):s.line(x,y,.23)
    for x in (u,u+4):s.line((x,top),(x,bot),.6)
    s.line((457,114),(u,114),.22);s.arrow(u,114,1,0)
    target=u+8 if defect=="gap" else u+4
    s.line((target,114),(525,114),.22);s.arrow(target,114,-1,0)
    s.text(517,112,"А",4.0)
    s.text(469,168,"Торец кольца",3.55)
    s.text(518,168,"Торец втулки",3.55)

    s.text(32,242,"Технические требования",4.7,False)
    note=[
        "1. Зазор А 0,180–0,220 мм обеспечить установкой "
        +("двух деталей" if defect=="two" else "одной детали")+" из поз. 5, 6, 7.",
        "2. При подборе бурт вала поджать к торцу левой втулки, кольцо — к бурту.",
        "3. Зазор А — между свободным торцом кольца и торцом правой втулки.",
        "4. На чертеже показан вариант с кольцом поз. 6.",
        "5. Монтажные посадки и способы закрепления втулок не назначены в учебном задании.",
    ]
    for j,t in enumerate(note):s.text(32,256+j*8,t,3.8,False)
    s.text(32,365,"Учебный сборочный лист. Не для производства.",3.9,False)
    form1(s,designation=ID+" СБ",name=NAME,material="",scale="2:1",page_format="А2",
          revision=r["revision"],auxiliary=False)
    s.finish()

COLS=(20,26,32,40,110,172,182,205)
def spec(path,r,defect=""):
    validate(r)
    s=Sheet(path,210,297);s.c.setTitle(ID+" • Спецификация")
    s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.25)
    for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.23 if y>20 else .43)
    for x,t in ((23,"Ф-т"),(29,"Зона"),(36,"Поз."),(75,"Обозначение"),
                (141,"Наименование"),(177,"Кол."),(193.5,"Примечание")):
        s.text(x,14,t,2.35 if x<=36 else 3.2)
    s.text(112,33.6,"Документация",3.35,False);s.line((112,34.4),(137,34.4),.23)
    s.text(23,41.6,"А2",2.75);s.text(42,41.6,ID+" СБ",3.25,False)
    s.text(112,41.6,"Сборочный чертёж",3.25,False)
    s.text(112,57.6,"Детали",3.35,False);s.line((112,58.4),(126,58.4),.23)
    for j,row in enumerate(r["rows"]):
        y=65.6+8*j
        p=row["position"]
        d=r["rows"][6 if p==6 else 5]["designation"] if defect=="swap" and p in (6,7) else row["designation"]
        s.text(36,y,str(p),3.25);s.text(42,y,d,3.25,False)
        s.text(112,y,row["name"],3.25,False)
        s.text(177,y,"2" if defect=="qty" and p==5 else str(row["qty"]),3.25)
        if row["note"] and not (defect=="unmark" and p==7):
            s.text(193.5,y,row["note"],3.0)
    s.rect(20,252,205,292,.52)
    s.line((85,252),(85,292),.47)
    for x in (37,60,75):s.line((x,252),(x,292),.24)
    s.line((27,252),(27,267),.24)
    for y in range(257,292,5):s.line((20,y),(85,y),.25)
    for x,t in ((23.5,"Изм."),(32,"Лист"),(48.5,"№ докум."),(67.5,"Подп."),(80,"Дата")):
        s.text(x,265.8,t,2.35)
    for i,t in enumerate(("Разраб.","Пров.","Т. контр.","Н. контр.","Утв.")):
        s.text(28.5,270.7+i*5,t,2.4,False)
    s.line((85,262),(205,262),.43);s.line((155,262),(155,292),.43)
    s.line((155,277),(205,277),.43);s.line((155,267),(205,267),.23)
    for x in (170,185):s.line((x,262),(x,277),.30)
    for x,t in ((162.5,"Лит."),(177.5,"Лист"),(195,"Листов")):s.text(x,265.7,t,2.4)
    for x in (177.5,195):s.text(x,273.5,"1",3.4)
    s.text(145,259,ID,4.6);s.text(120,277,NAME,3.4)
    s.text(180,286,"Учебный образец",3.0)
    s.finish()

def audit(drawing,bom,g,r):
    validate(r)
    with TemporaryDirectory() as work:
        d=Path(work)/"drawing.pdf";b=Path(work)/"specification.pdf"
        draw(d,g,r);spec(b,r)
        def compare(p,q,coords,code):
            rec=fitz.Rect(*(v*U for v in coords))
            args={"clip":rec,"matrix":fitz.Matrix(3,3),"colorspace":fitz.csGRAY}
            if (p.get_text("words",clip=rec)!=q.get_text("words",clip=rec)
                    or p.get_pixmap(**args).samples!=q.get_pixmap(**args).samples):
                raise ValueError(code)
        with fitz.open(drawing) as pdf,fitz.open(bom) as sp,fitz.open(d) as rd,fitz.open(b) as rs:
            page,=pdf; table,=sp
            verify_form1(page,page_format="А2",designation=ID+" СБ",name=NAME,scale="2:1",
                         material="",revision=r["revision"])
            if max(abs(a/U-b) for a,b in zip((table.rect.width,table.rect.height),(210,297)))>.05:
                raise ValueError("SELECTIVE_PDF_SPEC_FORMAT")
            compare(page,rd[0],(430,48,549,174),"SELECTIVE_PDF_GAP")
            compare(page,rd[0],(282,140,313,203),"SELECTIVE_PDF_CALLOUT")
            compare(page,rd[0],(28,237,555,294),"SELECTIVE_PDF_REQUIREMENTS")
            compare(page,rd[0],(34,24,392,222),"SELECTIVE_PDF_VIEWS")
            compare(table,rs[0],(20,5,205,60),"SELECTIVE_PDF_SPEC_LINK")
            for j in range(len(r["rows"])):
                for a,b in zip(COLS[2:],COLS[3:]):
                    compare(table,rs[0],(a+.2,60+j*8,b-.2,68+j*8),"SELECTIVE_PDF_SPEC_ROW")
            compare(table,rs[0],(20,251,205,292),"SELECTIVE_PDF_SPEC_STAMP")
    return {"pdf_sha256":sha256(drawing.read_bytes()).hexdigest(),
            "specification_sha256":sha256(bom.read_bytes()).hexdigest(),
            "sheet":"А2","specification":"А4","manufacturing_release_allowed":False}
