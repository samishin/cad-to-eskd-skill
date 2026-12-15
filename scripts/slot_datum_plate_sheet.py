"""А2 установочной плиты: номинал, разрез и общая рамка двух отверстий."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from partial_datum_sheet import vertical
from z_bracket_sheet import dim,leader
from mmc_shoe_sheet import datum
from slot_datum_group import frame_roles

PAGE={"page_format":"А2","scale":"2:1"}
GEOMETRY={"size_mm":[100,60,16],"hole_centres_xy_mm":[[20,24],[80,24]],
          "counterbore_entry":"sole_z0","slot_end_centres_xy_mm":[[42,24],[58,24]]}
CONTRACT={
    "designation":"СПУРВ.0040","name":"Плита установочная","revision":"01",
    "material":"Сталь 45 ГОСТ 1050-2013","manufacturing_release_allowed":False,
    "outline_mm":[100,60,16],"outline_tolerances_mm":[.2,.2,.1],
    "ledge_from_rear_mm":[15,.1],"ledge_depth_mm":[4,.1],
    "slot_width_mm":[10,0,.2],"slot_centres_mm":[42,16,24],
    "slot_centre_tolerances_mm":[.1,.1,.1],"through_hole_size_mm":[8,0,.2],
    "counterbore_mm":[14,.1,4,.1],"counterbore_axes_pos_diameter_mm":.1,
    "group_theoretically_exact_xy_mm":[[20,0],[80,0]],"group_pos_diameter_mm":.1,
    "group_frame":["позиция","⌀0,10 Ⓜ","А","Б","В Ⓜ"],
    "datums":{"А":"sole_z0","Б":"x0","В":"slot_median"},
    "roughness_ra_um":{"sole":1.6,"slot_lateral_and_guided_holes":3.2,"other":6.3}
}


def circle(s,x,y,d,w=.6):
    s.c.setLineWidth(w*U)
    s.c.circle(*s.p(x,y),d*U/2)


def center(s,a,b):
    s.c.setDash([6*U,1.3*U,1.3*U,1.3*U])
    s.line(a,b,.2)
    s.c.setDash()


def basic(s,x,y,t,boxed=True):
    if boxed:s.rect(x-6,y-4.4,x+6,y+1.6,.24)
    s.text(x,y,t,3.55)


def ra(s,x,y,t):
    # Знак с полкой для снятия слоя материала.
    s.line((x-2.7,y-4.5),(x,y),.25);s.line((x,y),(x+5.5,y-9),.25)
    s.line((x+5.5,y-9),(x+22,y-9),.25);s.text(x+7,y-10.2,t,3.55,False)


def group_frame(s,defect):
    y=167
    s.rect(332,y,397,y+8,.24)
    for x in (342,366,375,384):s.line((x,y),(x,y+8),.24)
    circle(s,337,y+4,4,.25)
    s.line((334.2,y+4),(339.8,y+4),.25)
    s.line((337,y+1.2),(337,y+6.8),.25)
    for x,t in ((352,"⌀0,10"),(370.5,"А"),(379.5,"Б"),(388,"В")):
        s.text(x,y+5.25,t,3.55)
    for x in (362,393) if defect!="swap_m" else (362,382.1):
        circle(s,x,y+4,3.8,.24);s.text(x,y+4.9,"M",2.5)


def draw(path,g,r,defect=""):
    if (any(r.get(k)!=v for k,v in CONTRACT.items()) or r.get("manufacturing_release_allowed") is not False
        or any(g.get(k)!=v for k,v in GEOMETRY.items())):raise ValueError("PLATE_INPUT_CONTRACT")
    frame_roles(association_verified=True,cells=r["group_frame"])
    s=Sheet(path,594,420);s.c.setTitle(r["designation"]+" • "+r["name"])
    s.rect(20,5,589,415,.5)

    # Вынесенный разрез Г–Г по осям отверстий и средней плоскости паза.
    s.text(195,30,"Г–Г",4.55)
    top,bottom=52,84
    outlines=[
        [(95,52),(127,52),(127,76),(121,76),(121,84),(95,84)],
        [(143,52),(169,52),(169,84),(149,84),(149,76),(143,76)],
        [(221,52),(247,52),(247,76),(241,76),(241,84),(221,84)],
        [(263,52),(295,52),(295,84),(269,84),(269,76),(263,76)],
    ]
    for p in outlines:s.hatch(p,1,4);s.poly(p,.6)
    for x in (135,255):center(s,(x,46),(x,90))
    datum(s,109,bottom,"А","down")
    s.line((157,84),(157,103),.22);s.line((157,103),(176,103),.22);ra(s,176,103,"Ra 1,6")
    s.line((189,186),(164,178),.22);s.arrow(189,186,.95,.30)
    s.line((164,178),(154,178),.22);ra(s,154,178,"Ra 3,2")
    vertical(s,85,top,bottom,95,95,"16 ±0,10")
    vertical(s,305,76,bottom,269,295,"4 ±0,10",short=True)
    leader(s,(269,82 if defect!="counterbore_tip" else 70),(326,99),"2 отв. ⌀14 ±0,10 со стороны А")

    # План 2:1. Уступ у задней кромки, сквозной проход паза по Г–Г.
    s.rect(95,124,295,244,.6)
    s.line((95,154),(295,154),.6)
    y=196
    for x,label in ((135,"I"),(255,"II")):
        circle(s,x,y,16);center(s,(x-12,y),(x+12,y));center(s,(x,y-12),(x,y+12))
        s.text(x+13,y+13,label,3.55)
    s.line((179,y-10),(211,y-10),.6);s.line((179,y+10),(211,y+10),.6)
    s.c.setLineWidth(.6*U)
    for x,angle in ((179,90),(211,-90)):
        s.c.setLineWidth(.6*U)
        p,q=s.p(x,y);s.c.arc(p-10*U,q-10*U,p+10*U,q+10*U,startAng=angle,extent=180)
        center(s,(x,y-13),(x,y+13))
    center(s,(121,y),(270,y))
    for x,l,rgt in ((87,82,91),(303,299,308)):
        s.line((l,y),(rgt,y),.6);s.line((x,y+8),(x,y),.42);s.arrow(x,y,0,-1)
        s.text(x,y+14,"Г",3.9)
    datum(s,95,223,"Б","left")
    dim(s,(95,124),(295,124),(95,111),(295,111),"100 ±0,20")
    vertical(s,61,124,244,95,95,"60 ±0,20")
    vertical(s,317,124,154,295,295,"15 ±0,10")
    vertical(s,154,y,244,179,156,"24 ±0,10")
    dim(s,(95,244),(179,210),(95,261),(179,261),"42 ±0,10")
    dim(s,(179,210),(211,210),(179,226),(211,226),"16 ±0,10")
    for yy in (y-10,y+10):s.line((211,yy),(231,yy),.22)
    s.line((229,y-10),(229,y+10),.22)
    s.arrow(229,y-10,0,-1);s.arrow(229,y+10,0,1)
    s.line((229,y-10),(229,174),.22);s.line((229,174),(247,174),.22)
    s.text(230.5,172.5,"10",3.55,False)
    s.text(237,169.5,"+0,20",2.5,False);s.text(237,172.5,"0",2.5,False)
    # Базовый знак ширины на продолжении размерной линии.
    s.line((229,y+10),(229,y+14),.22)
    datum(s,229,y+14,"В","down")
    s.line((260.66,190.34),(325,190),.24);s.arrow(260.66,190.34,-1,0)
    s.text(326,188.4,"2 отв. ⌀8",3.55,False)
    s.text(344,184.8,"+0,20",2.5,False);s.text(344,188.2,"0",2.5,False)
    s.text(354,188.4,"сквозные",3.55,False)
    s.line((325,190),(325,171),.24);s.line((325,171),(332,171),.24)
    s.line((325,190),(388,190),.22);ra(s,388,190,"Ra 3,2")
    group_frame(s,defect)

    # Правый вынесенный профиль показывает уступ и глубину от верхней плоскости.
    s.text(498,33,"Д",4.55)
    ra(s,537,27,"Ra 6,3")
    s.text(561,26.5,"(",6);s.text(577,26.5,")",6)
    s.line((565,23),(568,27),.25);s.line((568,27),(573,18),.25)
    s.line((321,228),(300,228),.42);s.arrow(300,228,-1,0);s.text(322,224,"Д",3.9)
    s.poly([(438,52),(528,52),(528,60),(558,60),(558,84),(438,84)],.6)
    vertical(s,570,52,60,528,558,"4 ±0,10",short=True)

    s.text(396,218,"Теоретически точные координаты осей",3.7,False)
    s.rect(395,223,575,252,.32)
    for x in (424,490):s.line((x,223),(x,252),.22)
    for yy in (233,242):s.line((395,yy),(575,yy),.22)
    for x,t in ((410,"Ось"),(457,"X от Б"),(532,"Y от В")):s.text(x,230,t,3.55)
    for y,t,xval in ((239,"I","20"),(248,"II","80")):
        s.text(410,y,t,3.55);basic(s,457,y,xval,defect!="unbox");basic(s,532,y,"0")

    s.text(68,292,"Технические требования",4.1,False)
    lines=(
        "1. Паз сквозной; концы сопрячь полуокружностями радиуса, равного половине ширины.",
        "2. Позиционная рамка относится одновременно к отверстиям I и II.",
        "3. Для каждой расточки ⌀14: позиционный допуск ⌀0,10 относительно оси её отверстия ⌀8.",
        "4. Ra подошвы А ≤ 1,6 мкм; стенок паза и отверстий ⌀8 ≤ 3,2 мкм; прочих поверхностей ≤ 6,3 мкм.",
        "5. Острые кромки притупить до 0,15 мм; грани базового паза не заваливать.",
    )
    for n,line in enumerate(lines):
        if not (defect=="omit_group" and n==1):s.text(68,304+8*n,line,3.55,False)
    s.text(68,367,"Учебный образец. Не для производства.",3.7,False)
    form1(s,**PAGE,designation=r["designation"],name=r["name"],material=r["material"],
          revision=r["revision"],auxiliary=False)
    s.finish()


def audit(path,g,r):
    with TemporaryDirectory() as work:
        ref=Path(work)/"reference.pdf"
        draw(ref,g,r)
        with fitz.open(path) as a,fitz.open(ref) as b:
            page,=a
            verify_form1(page,**PAGE,designation=r["designation"],name=r["name"],
                         material=r["material"],revision=r["revision"])
            checks=(
                ((330,166,398,177),"PLATE_PDF_FRAME"),
                ((245,177,413,201),"PLATE_PDF_HOLE_TARGET"),
                ((90,45,426,108),"PLATE_PDF_SECTION_AND_ENTRY"),
                ((394,215,576,254),"PLATE_PDF_THEORETICALLY_EXACT"),
                ((60,105,327,269),"PLATE_PDF_DATUM_AND_DIMENSIONS"),
                ((435,16,582,102),"PLATE_PDF_LEDGE"),
                ((65,283,390,342),"PLATE_PDF_REQUIREMENTS"),
            )
            for box,code in checks:
                args={"clip":fitz.Rect(*(v*U for v in box)),
                      "matrix":fitz.Matrix(3,3),"colorspace":fitz.csGRAY}
                if page.get_pixmap(**args).samples!=b[0].get_pixmap(**args).samples:
                    raise ValueError(code)
    return {"pdf_sha256":sha256(path.read_bytes()).hexdigest(),"sheet":"А2",
            "manufacturing_release_allowed":False}
