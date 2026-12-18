"""Учебный макет на А2 с адресной проверкой полос допуска."""
from pathlib import Path
from hashlib import sha256
from math import isclose
import fitz
from assembly_sheet import Sheet,U
from cross_channel_sheet import chain,width_dim,height_dim
from form1_layout import form1,verify_form1

W,H,S=594,420,2
FORCES=((.5,12,1),(1,24,1.5))
NAME="Пружина пластинчатая"
DIMS=dict(length_mm=110,width_mm=24,thickness_mm=1.6,rise_mm=8,
          radius_centerline_mm=14,transition_begin_x_mm=33,ramp_angle_deg=30,
          holes_mm=[[9,-6,4],[19,6,4]])
GEOTEXT=("Две дуги R14 по срединной линии; угол перехода 30°.",
         "Начало перехода X = 33. Отверстия 2 × ⌀4, сквозные.",
         "Центры X; Y: (9; −6) и (19; +6). Y = 0 по середине ширины.",
         "X от левого торца. На виде сверху положительное Y вверх.")


def validate(r,g):
    expected={"designation":"СПУРВ.0046","revision":"01","name":NAME,
              "source":"Авторское учебное задание: проверка схемы и диаграммы",
              "material":None,"roughness":None,"geometric_tolerances":None,"resource":None,
              "geometry":DIMS,"scheme_ref":"схема 1","diagram_ref":"диаграмма 1",
              "clamp_x_um":25000,"load_x_um":95000,"probe_x_um":95000,"direction":"negative_y",
              "cad_axes_of_test":["+X","+Z","−Y"],
              "points":[{"deflection_um":500,"force_mn":[11000,13000]},
                        {"deflection_um":1000,"force_mn":[22500,25500]}]}
    if (r.get("manufacturing_release_allowed") is not False or r.get("step_sha256")!=g["step_sha256"]
        or any(k not in r or r[k]!=v for k,v in expected.items())):
        raise ValueError("SPRING_REQUIREMENTS")
    for k,j in (("l","length_mm"),("width","width_mm"),("thickness","thickness_mm"),
                ("rise","rise_mm"),("arc1_start","transition_begin_x_mm")):
        if not isclose(g[k],DIMS[j],abs_tol=1e-8):raise ValueError("SPRING_GEOMETRY")
    if [[x,y,2*rad] for x,y,rad in g["hole_centers"]]!=DIMS["holes_mm"]:
        raise ValueError("SPRING_GEOMETRY")


def side(s,g,x0,y0,scale):
    p=lambda x,z:(x0+x*scale,y0-z*scale)
    for branch in g["contour_xz"]:
        for piece in branch:
            for a,b in zip(piece,piece[1:]):s.line(p(*a),p(*b),.55)
    for x,z in [(0,0),(110,8)]:s.line(p(x,z-.8),p(x,z+.8),.55)


def draw(pdf,g,r,mode=""):
    validate(r,g)
    s=Sheet(pdf,W,H)
    s.c.setTitle(r["designation"]+" "+NAME)
    s.rect(20,5,589,415,.6)
    s.text(172,33,"Свободное состояние",4.4)
    side(s,g,62,81,S)
    for x,y in ((62,79.4),(282,63.4)):s.line((x,y),(x,51),.21)
    s.line((62,53),(282,53),.23)
    s.arrow(62,53,-1,0);s.arrow(282,53,1,0)
    s.text(172,51.4,"110",3.8)
    s.rect(62,115,282,163,.55)
    height_dim(s,115,163,44,62,"24")
    s.line((282,63.4),(302,63.4),.23)
    s.line((282,66.6),(302,66.6),.23)
    s.line((300,55),(300,75),.23)
    s.arrow(300,63.4,0,1);s.arrow(300,66.6,0,-1)
    s.text(307,55,"1,6",3.7)
    for x,y,_ in g["hole_centers"]:
        cx,cy=62+S*x,139-S*y
        s.c.setLineWidth(.55*U);s.c.circle(*s.p(cx,cy),4*U)
        chain(s,(cx-6,cy),(cx+6,cy));chain(s,(cx,cy-6),(cx,cy+6))
    s.text(62,179,"Подъём срединной линии 8.",3.9,False)
    for y,txt in zip((189,199,209,219),GEOTEXT):s.text(62,y,txt,3.9,False)
    s.text(172,249,"Схема закрепления и приложения нагрузки",4.4)
    side(s,g,62,295,S)
    s.rect(65,280,112,293,.35);s.rect(65,297,112,310,.35)
    s.line((112,276),(112,314),.65)
    a=62+2*95
    tx=a+8 if mode=="load_shift" else a
    s.line((tx,253),(tx,277.4),.45);s.arrow(tx,277.4,0,1)
    s.text(a+8,258,"F",4)
    s.line((a,280.6),(a,293),.3);s.arrow(a,280.6,0,-1)
    s.text(a+8,291,"Датчик s",3.6,False)
    width_dim(s,112,a,324,311,"70")
    s.text(62,339,"Заделка: X = 25. Точка нагрузки и замера: X = 95.",3.75,False)
    s.text(62,349,"Прогиб s измеряют на детали относительно заделки, по −Z модели.",3.75,False)
    s.text(62,365,"Учебный пример. Для изготовления не применять.",4.1,False)
    s.text(62,376,"Силы заданы для проверки оформления. Стенд не испытывался.",3.65,False)
    s.text(62,386,"Материал, допуски геометрии, шероховатость и ресурс не заданы.",3.65,False)
    s.text(440,50,"Диаграмма «усилие — прогиб»",4.5)
    X,Y=391,176
    s.line((X,Y),(X+138,Y),.35);s.arrow(X+138,Y,1,0);s.text(X+145,Y+1,"s, мм",3.5)
    s.line((X,Y),(X,Y-90),.35);s.arrow(X,Y-90,0,-1);s.text(X,Y-96,"F, кН" if mode=="force_unit" else "F, Н",3.5)
    for i in range(0,31,5):
        y=Y-2*i
        s.line((X-2,y),(X,y),.25);s.text(X-8,y+1.1,str(i),3.35)
    for d in (.5,1):
        x=X+60*d
        s.line((x,Y),(x,Y+3),.25);s.text(x,Y+8,str(d).replace(".",","),3.35)
    for i,(d,f,t) in enumerate(FORCES):
        x=X+60*d;y=Y-2*f
        if not (mode=="missing_marker" and i==0):
            s.c.circle(*s.p(x,y),1.05*U,stroke=0,fill=1)
        v=FORCES[1-i][2] if mode=="swap_bands" else t
        s.line((x,y-2*v),(x,y+2*v),.55)
        for end in (y-2*v,y+2*v):s.line((x-2,end),(x+2,end),.55)
        s.text(x+20,y+1,("12 ± 1","24 ± 1,5")[i],3.7)
    s.text(X,199,"Точки не соединены: промежуточные силы не заданы.",3.7,False)
    form1(s,designation="СПУРВ.0046",name=NAME,material="Не задан",scale="2:1",
          page_format="А2",revision="01",auxiliary=False)
    s.finish()


def audit(pdf,g,r):
    validate(r,g)
    with fitz.open(pdf) as doc:
        page,=doc
        verify_form1(page,page_format="А2",designation="СПУРВ.0046",name=NAME,
                     material="Не задан",scale="2:1",revision="01")
        lines=[]
        circles=[]
        for path in page.get_drawings():
            if (path["type"]=="s" and abs((path["width"] or 0)/U-.55)<.02
                and all(o[0]=="c" for o in path["items"])):
                circles.append(tuple(v/U for v in path["rect"]))
            for op,*p in path["items"]:
                if op=="l":lines.append(tuple((a.x/U,a.y/U) for a in p))
        def has(a,b):
            return any(all(max(abs(p-q) for p,q in zip(point,got))<.035
                           for point,got in zip((a,b),c))
                       for segment in lines for c in (segment,segment[::-1]))
        if not (has((391,176),(529,176)) and has((391,176),(391,86))):
            raise ValueError("SPRING_PLOT_AXES")
        def text(box):
            return " ".join(page.get_textbox(fitz.Rect(*(v*U for v in box))).split())
        for box,expected in [((379,74,403,84),"F, Н"),((529,170,563,181),"s, мм"),
                             ((379,172,389,180),"0"),((415,178,427,188),"0,5"),
                             ((446,178,456,188),"1")]:
            if text(box)!=expected:raise ValueError("SPRING_PLOT_UNITS")
        for y,txt in zip((189,199,209,219),GEOTEXT):
            if text((60,y-8,367,y+2))!=txt:raise ValueError("SPRING_PDF_GEOMETRY")
        expected_circles=sorted((62+S*x-4,139-S*y-4,62+S*x+4,139-S*y+4)
                                for x,y,_ in g["hole_centers"])
        if len(circles)!=2 or any(max(abs(a-b) for a,b in zip(w,v))>.035
                                    for w,v in zip(expected_circles,sorted(circles))):
            raise ValueError("SPRING_PDF_HOLES")
        for d,f,t in FORCES:
            x,y=391+60*d,176-2*f
            yl,yh=y-2*t,y+2*t
            expected="12 ± 1" if f==12 else "24 ± 1,5"
            if text((x+10,y-5,x+32,y+4))!=expected:raise ValueError("SPRING_PLOT_TEXT")
            if not (has((x,yl),(x,yh)) and has((x-2,yl),(x+2,yl))
                    and has((x-2,yh),(x+2,yh))):
                raise ValueError("SPRING_PLOT_BAND")
            pix=page.get_pixmap(dpi=300,colorspace=fitz.csGRAY,alpha=False,
                                clip=fitz.Rect(*((v*U) for v in (x-2,y-1,x+2,y+1))))
            for xx in (x-.65,x+.65):
                ix=int(xx*300/25.4)-pix.x;iy=int(y*300/25.4)-pix.y
                dark=sum(pix.pixel(ix+i,iy+j)[0]<80 for i in (-1,0,1) for j in (-1,0,1))
                if dark<6:raise ValueError("SPRING_PLOT_MARKER")
        if not (has((252,253),(252,277.4)) and has((112,276),(112,314))
                and has((112,324),(252,324))):
            raise ValueError("SPRING_FIXTURE")
        if not all(has(a,b) for a,b in [((62,53),(282,53)),((44,115),(44,163)),
                                   ((112,324),(252,324))]):
            raise ValueError("SPRING_PDF_DIMENSIONS")
        if "Для изготовления не применять." not in page.get_text():
            raise ValueError("SPRING_RELEASE_MARK")
    return dict(pdf_sha256=sha256(pdf.read_bytes()).hexdigest(),manufacturing_release_allowed=False,
                sheets=1,scale="2:1",force_points=2)
