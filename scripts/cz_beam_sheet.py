"""А2 балки: три физические выноски одного общего поля плоскостности."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from partial_datum_sheet import vertical
from z_bracket_sheet import dim
from cz_beam_geometry import BORES,PADS,PIN,validate

X0,Y0=64,355
PAD_Y=72
ENDPOINTS=(119,224,329)

def sx(x):
    return X0+2*(x+80)

def sy(y):
    return Y0-2*y

def circle(s,x,y,d):
    s.c.setLineWidth(.6*U);s.c.circle(*s.p(x,y),d*U)
    s.c.setDash([5*U,1.1*U,1.2*U,1.1*U])
    s.line((x-d-2,y),(x+d+2,y),.22);s.line((x,y-d-2),(x,y+d+2),.22)
    s.c.setDash()

def frame(s,defect):
    s.rect(205,32,243,40,.22);s.line((213,32),(213,40),.22)
    s.poly([(207,37),(208.4,34.8),(211.6,34.8),(210.2,37)],.27)
    value="0,10" if defect=="no_cz" else "0,10 CZ"
    s.text(228,37.5,value,3.55)
    s.line((224,40),(224,52),.24)
    s.line((119,52),(329,52),.24)
    for i,x in enumerate(ENDPOINTS):
        if i==1 and defect=="one_off":continue
        y=PAD_Y
        if defect=="land" and i==1:y=88
        if defect=="wrong_x" and i==1:x=249;y=88
        s.line((x,52),(x,y),.24);s.arrow(x,y,0,1)

def draw(path,g,r,defect=""):
    validate(r)
    if g["pads_x_mm"]!=r["pads_x_mm"]:raise ValueError("PDF_INTAKE")
    s=Sheet(path,594,420);s.c.setTitle(r["designation"]+" • Общее поле плоскостности")
    s.rect(20,5,589,415,.5);s.text(224,18,"Б–Б",4.8)
    poly=[(64,136),(64,88)]
    for a,b in PADS:poly.extend(((sx(a),88),(sx(a),72),(sx(b),72),(sx(b),88)))
    poly.extend(((384,88),(384,136)))
    s.hatch(poly,1,7);s.poly(poly,.6)
    vertical(s,43,72,136,sx(PADS[0][0]),64,"32 ±0,12")
    vertical(s,397,88,136,384,384,"24 ±0,10")
    frame(s,defect)

    s.rect(64,175,384,355,.60)
    for i,(l,h) in enumerate(PADS):
        s.rect(sx(l),sy(48),sx(h),sy(32),.6)
        s.text((sx(l)+sx(h))/2,sy(48)+10,f"П{i+1}",3.6)
    for i,((x,y),d) in enumerate(zip((*BORES,PIN),(15,15,6))):
        x,y=sx(x),sy(y)
        circle(s,x,y,d)
        if i<2:
            s.c.setLineWidth(.60*U);s.c.circle(*s.p(x,y),9*U)
        s.text(x+(21 if i!=1 else -22),y-13,("I","II","III")[i],3.7)
    for x in (56,392):
        s.line((x-3,sy(40)),(x+3,sy(40)),.62)
        s.line((x,sy(40)+12),(x,sy(40)),.42);s.arrow(x,sy(40),0,-1)
        s.text(x,sy(40)+18,"Б",4.2)
    s.line((42,370),(54,370),.26);s.arrow(54,370,1,0);s.text(57,371,"X",3.5)
    s.line((42,370),(42,358),.26);s.arrow(42,358,0,-1);s.text(42,355,"Y",3.5)
    s.text(62,362,"0",3.55)
    dim(s,(64,355),(384,355),(64,393),(384,393),"160 ±0,20")
    vertical(s,407,175,355,384,384,"90 ±0,20")


    s.text(429,19,"Технические требования",4.45,False)
    for j,t in enumerate(("1. Площадки П1–П3: Ra ≤ 0,8 мкм.",
            "2. Отверстие III: Ra ≤ 1,6 мкм.",
            "3. Остальные поверхности: Ra ≤ 6,3 мкм.",
            "4. Острые кромки притупить до 0,15 мм.",
            "5. Начало X, Y — левый нижний угол вида сверху;",
            "    размеры и координаты приведены в мм.",
            "6. Общая плоскостность П1–П3: см. рамку в Б–Б.")):
        s.text(429,32+8*j,t,3.62,False)
    for x0,y0,cols,rows,title in (
        (429,113,[23,41,38,34],(("П1","20","15","32 / 16"),("П2","70","20","32 / 16"),("П3","125","15","32 / 16")),
         ("Площадка","X начала","Длина","Y / ширина")),
        (429,171,[23,30,30,53],(("I","18","65","Сечение В"),("II","142","65","Сечение В"),("III","25","16","⌀6 ±0,02 сквозное")),
         ("Отв.","X","Y","Размер"))):
        s.rect(x0,y0,x0+sum(cols),y0+40,.31)
        for k in range(1,4):s.line((x0,y0+10*k),(x0+sum(cols),y0+10*k),.22)
        acc=x0
        for i,col in enumerate(cols):
            if i:s.line((acc,y0),(acc,y0+40),.22)
            for k,t in enumerate((title[i],*(row[i] for row in rows))):
                s.text(acc+col/2,y0+6.6+k*10,t,3.4)
            acc+=col
    s.text(429,160,"Размеры и координаты площадок: ±0,10.",3.45,False)
    s.text(429,218,"Координаты центров отверстий: ±0,10.",3.45,False)

    # Сечение одного типового отверстия: фактический масштаб 4:1.
    cx=499;top=249;step=269;bottom=345
    s.text(cx,227,"В (4:1). Сечение отверстий I и II",3.8)
    for side in (-1,1):
        poly=[(cx+side*a,y) for a,y in ((42,top),(30,top),(30,step),(18,step),(18,bottom),(42,bottom))]
        z=cx+side*42
        breaks=[(z,top),(z-2*side,top+24),(z+2*side,top+34),(z-2*side,bottom-19),(z,bottom)]
        s.c.saveState();s.c.clipPath(s.path(poly+breaks[-2:0:-1]),stroke=0,fill=0)
        for k in range(430,660,5):s.line((k,220),(k-180,400),.22)
        s.c.restoreState()
        for a,b in zip(poly,poly[1:]):s.line(a,b,.6)
        for a,b in zip(breaks,breaks[1:]):s.line(a,b,.28)
    dim(s,(cx-30,top),(cx+30,top),(cx-30,239),(cx+30,239),"⌀15 ±0,10")
    dim(s,(cx-18,bottom),(cx+18,bottom),(cx-18,354),(cx+18,354),"⌀9 ±0,10")
    vertical(s,553,top,step,cx+30,cx+30,"5 ±0,10")
    s.c.setDash([5*U,1.1*U,1.2*U,1.1*U]);s.line((cx,246),(cx,350),.22);s.c.setDash()
    s.text(42,407,"Учебный образец. Не для производства.",3.8,False)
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
            if "0,10 CZ" not in page.get_text("text",clip=fitz.Rect(*(v*U for v in (214,32,242,40)))):
                raise ValueError("PDF_CZ")
            lines=[]
            for p in page.get_drawings():
                if abs((p["width"] or 0)/U-.24)>.015:continue
                for item in p["items"]:
                    if item[0]=="l":lines.append(tuple(tuple(round(v/U,3) for v in q) for q in item[1:]))
            for a,x in zip(g["pads_x_mm"],ENDPOINTS):
                if not sx(a[0])<x<sx(a[1]) or ((x,52),(x,72)) not in lines:
                    raise ValueError("PDF_CZ_TARGET")
            for x0,y0,x1,y1,code in ((112,28,335,77,"PDF_CZ_VISIBILITY"),(33,81,406,142,"PDF_SECTION"),
                   (37,167,414,398,"PDF_PLAN"),(425,12,575,222,"PDF_REQUIREMENTS"),(447,223,575,358,"PDF_COUNTERBORE")):
                args={"clip":fitz.Rect(*(v*U for v in (x0,y0,x1,y1))),"matrix":fitz.Matrix(3,3),
                      "colorspace":fitz.csGRAY}
                if page.get_pixmap(**args).samples!=b[0].get_pixmap(**args).samples:raise ValueError(code)
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"sheet":"А2","manufacturing_release_allowed":False}
