"""Однолистовой учебный чертёж плиты с двумя разнонаправленными отверстиями."""
from hashlib import sha256
from math import acos, cos, degrees, radians

import fitz
from assembly_sheet import Sheet,U
from cross_channel_sheet import chain,height_dim,label,number,width_dim
from form1_layout import form1,verify_form1
from early_roughness import EarlyStyle,draw_basic,general
RA45=EarlyStyle(2.9,5.8,.28,20,3.35,.9)

W,H,S=594,420,2
NAME="Плита с отверстиями"
COLS=(72,111,161,211,265,321,389)
HEAD=("Разрез","X входа","Y входа","Диаметр","Угол к нормали","Ход от входа")
ROWS=(283,295)
NOTES=(
    "1. Координаты центров заданы на верхней плоскости от левой и нижней граней вида сверху.",
    "2. Отверстия сквозные. Наклон осей в плоскостях XZ; знак хода дан по X от входа к выходу.",
    "3. Заусенцы на кромках отверстий и наружных кромках не допускаются.",
    "4. Учебный чертёж. Для изготовления не применять.",
)
SX=354
SY=(72,172)


def validate(r,cad):
    expected=dict(designation="СПУРВ.0045",revision="01",name=NAME,
                  source="Авторское учебное задание",material="Сталь 45 ГОСТ 1050-2013",
                  size_mm_tol=[[80,.1],[60,.1],[12,.05]],bore_mm_tol=[10,.03],
                  centers_mm_tol=[[20,15],[60,45]],center_tol=.1,angle_deg_tol=[30,.5],
                  axis_plane="XZ",directions=[1,-1],roughness_general_um=6.3,roughness_bores_um=1.6)
    if (r.get("manufacturing_release_allowed") is not False or
        any(r.get(k)!=v for k,v in expected.items()) or r.get("step_sha256")!=cad["step_sha256"]):
        raise ValueError("INCLINED_REQUIREMENTS: паспорт учебного комплекта не согласован.")
    if len(cad["bores"])!=2:
        raise ValueError("INCLINED_ADDRESS")
    for d,xy,sign in zip(cad["bores"],r["centers_mm_tol"],r["directions"]):
        if (d["top"]!=xy or d["sign"]!=sign or d["bore_mm"]!=r["bore_mm_tol"][0]
            or d["angle_deg"]!=r["angle_deg_tol"][0]):
            raise ValueError("INCLINED_ADDRESS")


def data(r,mode=""):
    signs=r["directions"][::-1] if mode=="swap_table" else r["directions"]
    return [(t,*(label([v,r["center_tol"]]) for v in xy),"⌀"+label(r["bore_mm_tol"]),
             label(r["angle_deg_tol"]).replace(" ± ","° ± ")+"°",
             "+X" if sign>0 else "−X")
            for t,xy,sign in zip(("А–А","Б–Б"),r["centers_mm_tol"],signs)]


def arc(s,cx,cy,a,b,start=0,extent=360,width=.6):
    s.c.setLineWidth(width*U)
    s.c.arc((cx-a)*U,(H-cy-b)*U,(cx+a)*U,(H-cy+b)*U,start,extent)


def inclination(g):
    radius=g["bore_mm"]/2
    half=radius/cos(radians(g["angle_deg"]))
    return half,g["top"][0],g["bottom_x"]


def polygons(g):
    a,x,b=inclination(g)
    return [[(0,0),(x-a,0),(b-a,12),(0,12)],
            [(x+a,0),(80,0),(80,12),(b+a,12)]]


def hatching(s,poly):
    # Пересечение штриховой прямой x+y=k с контуром одного участка материала.
    for k in range(int(min(x+y for x,y in poly))+1,int(max(x+y for x,y in poly)),4):
        pts=[]
        for (x,y),(a,b) in zip(poly,poly[1:]+poly[:1]):
            u,v=x+y,a+b
            if (u<=k<v) or (v<=k<u):
                t=(k-u)/(v-u);pts.append((x+(a-x)*t,y+(b-y)*t))
        if len(pts)==2: s.line(*pts,.19)


def rough(s,x,y,t,leader=False):
    if leader:
        # Keep the original surface target and elbow; anchor new sign at elbow.
        s.line((x,y),(x+18,y-19),.25);s.arrow(x,y,-.68,.73)
        tip=(x+18,y-19)
    else:
        # The left-hand leader ends at the right end of the shelf, preserved.
        tip=(x+2,y-5+RA45.H)
    draw_basic(s,tip,RA45,value=t)


def plot(s,g,y,t,roughness):
    p=lambda x,z:(SX+S*x,y+S*z)
    for branch in polygons(g):
        poly=[p(*point) for point in branch];hatching(s,poly);s.poly(poly,.6)
    a,x,b=inclination(g)
    dx=(b-x)/12
    chain(s,p(x-dx*2,-2),p(b+dx*2,14))
    chain(s,p(x,-8),p(x,-2))
    s.text(SX+80,y-21,t,7.88)
    # Выноска заканчивается на цилиндрической стенке в данном разрезе.
    side=-1 if g["sign"]>0 else 1
    tx,ty=p((x+b)/2+side*a,6)
    if roughness:
        if side<0:
            s.line((tx,ty),(tx-18,ty-19),.25);s.arrow(tx,ty,.68,.73)
            rough(s,tx-40,ty-14,roughness)
        else:
            rough(s,tx,ty,roughness,leader=True)


def draw(path,cad,r,mode=""):
    validate(r,cad)
    s=Sheet(path,W,H)
    s.c.setTitle(r["designation"]+" "+NAME)
    s.rect(20,5,589,415,.6)
    # Координатная ориентация: X вправо, Y вверх на виде сверху.
    x0,x1,y0,y1=72,232,112,232
    s.rect(x0,48,x1,72,.6)
    width_dim(s,x0,x1,32,48,label(r["size_mm_tol"][0]))
    height_dim(s,48,72,54,x0,label(r["size_mm_tol"][2]))
    s.rect(x0,y0,x1,y1,.6)
    height_dim(s,y0,y1,39,x0,label(r["size_mm_tol"][1]))
    for g,t in zip(cad["bores"],("А","Б")):
        half,xc,bc=inclination(g)
        y=y1-S*g["top"][1];x=x0+S*xc;bx=x0+S*bc
        a,b=S*half,S*g["bore_mm"]/2
        arc(s,x,y,a,b)
        alpha=degrees(acos(abs(bx-x)/(2*a)))
        arc(s,bx,y,a,b,180-alpha if bx>x else -alpha,2*alpha,.38)
        chain(s,(x-a-4,y),(x+a+4,y));chain(s,(x,y-b-4),(x,y+b+4))
        for m,e in ((x0-15,-1),(x1+15,1)):
            # Разомкнутая линия сечения и стрелка направления взгляда.
            s.line((m-4,y),(m+4,y),.8)
            s.line((m,y+9),(m,y+1),.26);s.arrow(m,y+1,0,-1)
            s.text(m+e*7,y+6,t,7.88)
    s.line((81,246),(103,246),.25);s.arrow(103,246,1,0);s.text(107,247,"X",3.5)
    s.line((81,246),(81,236),.25);s.arrow(81,236,0,-1);s.text(77,237,"Y",3.5)
    bores=cad["bores"][::-1] if mode=="swap_sections" else cad["bores"]
    for g,y,t in zip(bores,SY,("А–А","Б–Б")):
        plot(s,g,y,t,None if mode=="missing_rough" and t=="Б–Б" else "Ra "+number(r["roughness_bores_um"]))
    general(s,(530,26),RA45,value="Ra "+number(r["roughness_general_um"]),bracket_tip=(574,26),brackets=(567,582,25),bracket_size=4.5)
    s.text(72,260,"Размеры и направления отверстий",4.3,False)
    for x in COLS:s.line((x,266),(x,299),.25)
    for y in (266,275,287,299):s.line((72,y),(389,y),.25)
    for a,b,t in zip(COLS,COLS[1:],HEAD):s.text((a+b)/2,272,t,3.5)
    for y,row in zip(ROWS,data(r,mode)):
        for a,b,t in zip(COLS,COLS[1:],row):s.text((a+b)/2,y,t,3.8)
    for i,txt in enumerate(NOTES):s.text(405,314+i*8,txt,3.55,False)
    form1(s,designation=r["designation"],name=NAME,material=r["material"],scale="2:1",
          page_format="А2",revision=r["revision"],auxiliary=False)
    s.finish()


def audit(path,cad,r):
    validate(r,cad)
    def cell(page,x0,y0,x1,y1):
        return " ".join(page.get_textbox(fitz.Rect(*(v*U for v in (x0,y0,x1,y1)))).split())
    with fitz.open(path) as doc:
        page,=doc
        verify_form1(page,page_format="А2",designation=r["designation"],name=NAME,
                     material=r["material"],scale="2:1",revision=r["revision"])
        for y,row in zip(ROWS,data(r)):
            for a,b,t in zip(COLS,COLS[1:],row):
                if cell(page,a,y-6,b,y+2)!=t:
                    raise ValueError("INCLINED_PDF_TABLE: значение не привязано к разрезу.")
        for txt,box in zip(NOTES,[(404,y-6,588,y+2) for y in range(314,339,8)]):
            if cell(page,*box)!=txt:raise ValueError("INCLINED_PDF_NOTES")
        for y,g,t in zip(SY,cad["bores"],("А–А","Б–Б")):
            if cell(page,417,y-31,451,y-18)!=t:
                raise ValueError("INCLINED_PDF_SECTION_LABEL")

        lines=[]
        for p in page.get_drawings():
            if abs((p["width"] or 0)/U-.6)>.02:continue
            for op,*pts in p["items"]:
                if op=="l":lines.append(tuple((q.x/U,q.y/U) for q in pts))
                elif op=="re":
                    x0,y0,x1,y1=(a/U for a in pts[0])
                    q=((x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0))
                    lines.extend(zip(q,q[1:]))
        def near(a,b):
            return max(abs(a[0]-b[0]),abs(a[1]-b[1]))<.025
        def has(a,b):
            return any((near(a,c) and near(b,d)) or (near(a,d) and near(b,c)) for c,d in lines)
        for y,g in zip(SY,cad["bores"]):
            a,x,b=inclination(g)
            for sign in (-1,1):
                if not has((SX+S*(x+sign*a),y),(SX+S*(b+sign*a),y+24)):
                    raise ValueError("INCLINED_PDF_SECTION: стенка не совпадает с исходным разрезом.")
        if not has((72,48),(232,48)) or not has((232,48),(232,72)):
            raise ValueError("INCLINED_PDF_SCALE")
        for dim in r["size_mm_tol"]:
            if label(dim) not in page.get_text():
                raise ValueError("INCLINED_PDF_SIZE")
        from pdf_roughness_0042_0045_0055 import check_rough
        check_rough(page,"0045")
    return dict(pdf_sha256=sha256(path.read_bytes()).hexdigest(),manufacturing_release_allowed=False,
                sheets=1,scale="2:1",audited_rows=2)
