"""Один учебный А3. Положение строки в таблице не заменяет идентификатор оси."""
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path
import fitz
from academic_audit import local_words,pdf_words,to_words
from assembly_sheet import Sheet,U
from blind_depth_plate_geometry import validate
from form1_layout import form1,verify_form1
from partial_datum_sheet import vertical
from slot_datum_plate_sheet import center,circle
from early_roughness import draw_basic,general,S40
from math import hypot
from z_bracket_sheet import dim

PAGE={"page_format":"А3","scale":"2:1"}
X,Y=65,225
SECTION_TOP,SECTION_BOTTOM=35,75
COLUMNS=(262,277,302,327,353,403)
ROWS=(112,123,134,145,156,167)
WIDE=(43,18,252,80)

def metadata(req):
    return dict(PAGE,designation=req["designation"],name=req["name"],
                material=req["material"],revision=req["revision"])


def draw(path,g,req,defect=""):
    validate(req)
    expected=sorted((*h["xy_mm"],h["diameter_mm"],h["start_z_mm"],h["depth_mm"]) for h in req["holes"])
    if sorted(map(tuple,g["hole_rows"]))!=expected or g["manufacturing_release_allowed"] is not False:
        raise ValueError("DEPTH_DRAW_INPUT")
    s=Sheet(path,420,297)
    s.c.setTitle(req["designation"]+" • "+req["name"])
    s.rect(20,5,415,292,.5)
    s.text(155,24,"А–А",7.36)
    z=SECTION_TOP
    x0,x1=X,X+180
    pairs=[(X+2*x,z+2*d) for x,y,_,_,d in expected if y==15]
    (x,u),(q,v)=pairs
    if defect=="section":
        u,v=v,u
    outline=[(x0,z),(x-8,z),(x-8,u),(x+8,u),(x+8,z),(q-8,z),(q-8,v),
             (q+8,v),(q+8,z),(x1,z),(x1,SECTION_BOTTOM),(x0,SECTION_BOTTOM)]
    s.hatch(outline,1,4)
    s.poly(outline,.58)
    for a,_ in pairs:
        center(s,(a,z-4),(a,SECTION_BOTTOM+4))
    vertical(s,56,z,SECTION_BOTTOM,x0,x0,"20 ±0,20")

    # План. Угловой вырез фиксирует ориентацию при проверке координат.
    s.poly([(X,Y-130),(X+180,Y-130),(X+180,Y),(X+10,Y),(X+10,Y-14),(X,Y-14)],.58)
    for h in req["holes"]:
        xx,yy=h["xy_mm"]
        a,b=X+2*xx,Y-2*yy
        circle(s,a,b,16,.55)
        center(s,(a-11,b),(a+11,b))
        center(s,(a,b-11),(a,b+11))
        s.text(a+12,b-9,h["id"],3.55)
    for xx in (X-8,X+188):
        y=Y-30
        s.line((xx-3,y),(xx+3,y),.6)
        s.line((xx,y+8),(xx,y),.38)
        s.arrow(xx,y,0,-1)
        s.text(xx,y+16,"А",7.36)
    dim(s,(X,Y-130),(X+180,Y-130),(X,88),(X+180,88),"90 ±0,20")
    vertical(s,40,Y-130,Y,X,X+10,"65 ±0,20")
    vertical(s,49,Y-14,Y,X,X+10,"7 ±0,20",short=True)
    for xx,yy in ((X,Y-14),(X+10,Y)):
        s.line((xx,yy),(xx,240),.22)
    s.line((X-6,237),(X+31,237),.22)
    s.arrow(X,237,1,0);s.arrow(X+10,237,-1,0)
    s.text(X+12,235.4,"5 ±0,20",3.55,False)

    s.text(COLUMNS[0],108,"Глухие отверстия",3.8,False)
    s.rect(COLUMNS[0],ROWS[0],COLUMNS[-1],ROWS[-1],.35)
    for xx in COLUMNS[1:-1]:
        s.line((xx,ROWS[0]),(xx,ROWS[-1]),.22)
    for yy in ROWS[1:-1]:
        s.line((COLUMNS[0],yy),(COLUMNS[-1],yy),.22)
    counts=["№","X","Y","⌀","Глубина"]
    rows=[[h["id"],*(str(x) for x in h["xy_mm"]),str(h["diameter_mm"]),
           str(18-h["depth_mm"] if defect=="table" else h["depth_mm"])] for h in req["holes"]]
    for top,cells in zip(ROWS,[counts,*rows]):
        for left,right,text in zip(COLUMNS,COLUMNS[1:],cells):
            s.text((left+right)/2,top+7.5,text,3.55)
    notes=[
        "1. X от левой грани; Y от нижней грани на плане.",
        "2. Диаметры, координаты и глубины: ±0,10 мм.",
        "3. Глубина от верхней плоскости; дно плоское.",
        "4. Стенки и дно отверстий: Ra 3,2 мкм.",
        "5. Острые кромки притупить до 0,15 мм.",
    ]
    for i,t in enumerate(notes):
        s.text(263,186+i*7,t,3.4,False)
    # Both hole surface groups already specified by req.ra_um and TT #4.
    # Separate actual wall and flat floor witnesses; no new Ra or process type.
    for target,knee,tip in [((97,41),(101,30),(79,24)),((189,59),(189,30),(205,24))]:
        if defect=="ra_target" and target==(97,41):target=(99,41)
        s.line(target,knee,.22);s.line(knee,tip,.22)
        dx,dy=target[0]-knee[0],target[1]-knee[1];m=hypot(dx,dy)
        s.arrow(*target,dx/m,dy/m)
        draw_basic(s,tip,S40,value="Ra 3,2")
    general(s,(359,26),S40,value="Ra 6,3",bracket_tip=(402,26),brackets=(395,410,25),bracket_size=5)
    s.text(92,272,"Учебный образец. Не для производства.",3.7)
    form1(s,**metadata(req),auxiliary=False)
    s.finish()


def audit(path,g,req):
    validate(req)
    pages=pdf_words(path)
    if len(pages)!=1:
        raise ValueError("DEPTH_PDF_PAGE")
    words=to_words(pages[0])
    for top,h in zip(ROWS[1:],req["holes"]):
        expected=(h["id"],*h["xy_mm"],h["diameter_mm"],h["depth_mm"])
        for left,right,val in zip(COLUMNS,COLUMNS[1:],expected):
            if local_words(words,(left+1,top+1,right-1,top+10))!=str(val):
                raise ValueError("DEPTH_PDF_ROW_"+h["id"])
    with TemporaryDirectory() as work:
        ref=Path(work)/"reference.pdf"
        draw(ref,g,req)
        with fitz.open(path) as a,fitz.open(ref) as b:
            page,=a
            verify_form1(page,**metadata(req))
            for box,code in ((WIDE,"DEPTH_PDF_SECTION"),
                             ((36,81,257,242),"DEPTH_PDF_PLAN"),
                             ((261,100,405,222),"DEPTH_PDF_TABLE_VISIBILITY"),
                             ((351,12,414,30),"DEPTH_PDF_GENERAL_FINISH")):
                args={"clip":fitz.Rect(*(v*U for v in box)),
                      "matrix":fitz.Matrix(3,3),"colorspace":fitz.csGRAY}
                if page.get_pixmap(**args).samples!=b[0].get_pixmap(**args).samples:
                    raise ValueError(code)
            from pdf_roughness_0042_0045_0055 import check_rough
            check_rough(page,"0042")
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"sheet":"А3",
            "checked_rows":[h["id"] for h in req["holes"]],"manufacturing_release_allowed":False}
