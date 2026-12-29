"""One A2 sheet, independent PDF graphic checks for the direction of the ramp."""
from hashlib import sha256
from pathlib import Path
import math
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from early_roughness import EarlyStyle,draw_basic,general
RA55=EarlyStyle(2.9,5.8,.22,34,3.8,.9)
from coating_address_sheet import h,v,leader,segs
from ramp_pocket_geometry import ID,validate
NAME="Плита с уклоном"
NOTES=[
    "1. Дно кармана — одна наклонная плоская поверхность.",
    "2. Глубины 8 и 20 измерять от верхней плоскости",
    "    в плоскости разреза А–А, у торцевых стенок.",
    "3. Скругления R5 относятся к контуру в плане.",
    "4. Шероховатость всех стенок кармана Ra 3,2.",
    "5. Материал не задан. Учебный лист, не для изготовления.",
]
A=[(70,320),(250,320),(250,260),(220,260),(220,300),(100,276),(100,260),(70,260)]
B=[(350,320),(460,320),(460,260),(435,260),(435,288),(375,288),(375,260),(350,260)]
DIMS=[
    ("90 ±0,2",(70,45),(250,45)),
    ("60 ±0,2",(100,62),(220,62)),
    ("55 ±0,2",(40,80),(40,190)),
    ("30 ±0,2",(278,105),(278,165)),
    ("15 ±0,2",(70,211),(100,211)),
    ("12,5 ±0,2",(295,165),(295,190)),
    ("30 ±0,2",(54,260),(54,320)),
    ("8 ±0,1",(115,260),(115,276)),
    ("20 ±0,1",(268,260),(268,300)),
]
def hatch(s,poly):
    s.c.saveState();s.c.clipPath(s.path(poly),stroke=0,fill=0)
    for k in range(0,1040,4):s.line((k,0),(k-420,420),.20)
    s.c.restoreState()
def ra(s,tip,elbow,end,value):
    # Inclined leader attached to the target, with zigzag and a shelf.
    s.line(tip,elbow,.22)
    dx,dy=tip[0]-elbow[0],tip[1]-elbow[1];m=math.hypot(dx,dy)
    if m:s.arrow(*tip,dx/m,dy/m)
    x,y=elbow
    s.line((x,y),(x-3,y-4),.22);s.line((x,y),(x+3.5,y-8),.22)
    s.line((x+3.5,y-8),(end,y-8),.22)
    s.text((x+3.5+end)/2,y-9.5,value,3.8)
def ra55(s,tip,elbow,end,value):
    # Inclined leader attached to the target, with zigzag and a shelf.
    s.line(tip,elbow,.22)
    dx,dy=tip[0]-elbow[0],tip[1]-elbow[1];m=math.hypot(dx,dy)
    if m:s.arrow(*tip,dx/m,dy/m)
    x,y=elbow
    style=EarlyStyle(RA55.h,RA55.H,RA55.width,end-x,RA55.text_size,RA55.offset)
    draw_basic(s,(x,y),style,value=value)
def cutmark(s,x,y,dx,dy,t,label_dy=0):
    # Thick terminal segment (perpendicular to the arrow direction).
    s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.65)
    s.line((x-9*dx,y-9*dy),(x,y),.25)
    s.arrow(x,y,dx,dy);s.text(x-14*dx,y-14*dy+1+label_dy,t,7.8)
def draw(path,g,r,mode=""):
    validate(r)
    if len(g["floor_points"])!=5:raise ValueError("RAMP_GEOMETRY")
    s=Sheet(path,594,420);c=s.c
    s.rect(20,5,589,415,.55)
    s.text(160,28,"Вид сверху",4.8)
    s.rect(70,80,250,190,.55)
    c.setLineWidth(.55*U)
    c.roundRect(*s.p(100,165),120*U,60*U,(8 if mode=="radius" else 10)*U,stroke=1,fill=0)
    h(s,70,250,45,80,DIMS[0][0]);h(s,100,220,62,115,DIMS[1][0])
    v(s,80,190,40,70,DIMS[2][0]);v(s,105,165,278,210,DIMS[3][0])
    s.line((70,190),(70,212.5),.20);s.line((100,155),(100,212.5),.20)
    s.line((70,211),(100,211),.22);s.arrow(70,211,-1,0);s.arrow(100,211,1,0)
    s.text(85,209,DIMS[4][0],3.8)
    s.line((210,165),(296.5,165),.20);s.line((250,190),(296.5,190),.20)
    s.line((295,165),(295,190),.21);s.arrow(295,165,0,-1);s.arrow(295,190,0,1)
    c.saveState();c.translate(*s.p(293,177.5));c.rotate(90);c.setFont("Drawing",3.8*U);c.drawCentredString(0,0,DIMS[5][0]);c.restoreState()
    leader(s,(102.929,107.929),(121,126),(150,126),"4×R5 ±0,1")
    c.setDash([7*U,1.3*U,1*U,1.3*U])
    s.line((65,135),(255,135),.20);s.line((160,77),(160,193),.20);c.setDash()
    for x in (60,260):cutmark(s,x,135,0,1 if mode=="cut_reverse" else -1,"А")
    for y in (77,193):cutmark(s,160,y,-1,0,"Б",5 if y==193 else 0)
    s.text(160,235,"А–А",7.8);s.text(405,228,"Б–Б",7.8)
    aa=A if mode!="reverse" else [(70,320),(250,320),(250,260),(220,260),(220,276),(100,300),(100,260),(70,260)]
    bb=B if mode!="transverse" else [(350,320),(460,320),(460,260),(435,260),(435,300),(375,276),(375,260),(350,260)]
    for p in (aa,bb):
        if mode!="no_hatch":hatch(s,p)
        s.poly(p,.55)
    v(s,260,320,54,70,DIMS[6][0])
    # End depths measured vertically from the same upper surface, not normal to the ramp.
    v(s,260,276,115,100,DIMS[7][0] if mode!="swap_text" else "20 ±0,1")
    v(s,260,300,268,220,DIMS[8][0] if mode!="swap_text" else "8 ±0,1")
    ra55(s,(180,292) if mode!="ra_swap" else (250,260),(195,246),229,"Ra 1,6")
    ra55(s,(375,275),(399,246),436,"Ra 3,2")
    # Other surfaces: general requirement, separate exception from the two addressed zones.
    # Preserve the authored text height; main symbol geometry/stroke 1.5x.
    main_style=EarlyStyle(RA55.h,RA55.H,RA55.width,25,RA55.text_size,RA55.offset)
    general(s,(522,26),main_style,value="Ra 6,3",bracket_tip=(574,26),brackets=(567,582,25),bracket_size=5.4,general_text_size=5.2)
    for i,t in enumerate(NOTES):s.text(405,327+6*i,t,3.65,False)
    form1(s,designation=ID,name=NAME,material="Не задан",scale="2:1",page_format="А2",revision=r["revision"])
    s.finish()

def audit(path,g,r):
    validate(r)
    if g["floor_points"]!=[[15,27.5,22],[75,27.5,10],[45,27.5,16],[45,20,16],[45,35,16]]:
        raise ValueError("RAMP_GEOMETRY")
    with fitz.open(path) as doc:
        if len(doc)!=1:raise ValueError("RAMP_PAGE")
        p=doc[0];verify_form1(p,page_format="А2",designation=ID,name=NAME,scale="2:1",material="Не задан",revision=r["revision"])
        ls=segs(p)
        def has(a,b,w):
            k=(*a,*b);rev=(*b,*a)
            return any(abs(v-w)<.012 and min(math.dist(z,k),math.dist(z,rev))<.04 for z,v,_ in ls)
        def txt(box):return " ".join(p.get_textbox(fitz.Rect(*(x*U for x in box))).split())
        # Direction and placement of cutting planes: A looks along +Y so X increases
        # to the right on A–A. B looks along -X so Y increases to the right.
        for a,b,w in [((65,135),(255,135),.20),((160,77),(160,193),.20),
                      ((60,144),(60,135),.25),((260,144),(260,135),.25),
                      ((169,77),(160,77),.25),((169,193),(160,193),.25)]:
            if not has(a,b,w):raise ValueError("RAMP_CUT_DIRECTION")
        for poly in (A,B):
            for a,b in zip(poly,poly[1:]+poly[:1]):
                if not has(a,b,.55):raise ValueError("RAMP_SECTION_CONTOUR")
        # Require the four actual roundRect cubic segments, with radius 10 paper mm.
        curves=[]
        for d in p.get_drawings():
            if abs((d["width"] or 0)/U-.55)>.01:continue
            for item in d["items"]:
                if item[0]=="c":
                    points=[(round(q.x/U,3),round(q.y/U,3)) for q in item[1:]]
                    curves.append(points)
        for a,b in [((110,105),(100,115)),((210,105),(220,115)),((220,155),(210,165)),((100,155),(110,165))]:
            if not any((pts[0],pts[-1]) in [(a,b),(b,a)] for pts in curves):
                raise ValueError("RAMP_PDF_RADIUS")
        for value,a,b in DIMS:
            if not has(a,b,.21) and not has(a,b,.22):raise ValueError("RAMP_DIMENSION_LINE")
            if a[1]==b[1]:box=(a[0]-15,a[1]-8,b[0]+15,a[1])
            else:box=(a[0]-12,a[1]-15,a[0],b[1]+15)
            if value not in txt(box):raise ValueError("RAMP_DIMENSION_VALUE:"+value)
        if "4×R5 ±0,1" not in txt((113,117,158,126)) or not has((102.929,107.929),(121,126),.22):
            raise ValueError("RAMP_RADIUS_LEADER")
        if not has((180,292),(195,246),.22) or not has((375,275),(399,246),.22):
            raise ValueError("RAMP_RA_ADDRESS")
        from pdf_roughness_0042_0045_0055 import check_rough
        check_rough(p,"0055")
        for a,b,w in [((100,115),(100,60.5),.20),((220,115),(220,60.5),.20),
                      ((100,155),(100,212.5),.20),((210,165),(296.5,165),.20)]:
            if not has(a,b,w):raise ValueError("RAMP_ANNOTATION_ATTACHMENT")
        for i,t in enumerate(NOTES):
            if t.strip()!=txt((404,322+i*6,588,328+i*6)):raise ValueError("RAMP_NOTES")
        def ink(box):
            pix=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*(x*U for x in box)),colorspace=fitz.csGRAY)
            return sum(k<110 for k in pix.samples)/len(pix.samples)
        if min(ink((77,282,92,307)),ink((356,281,369,306)))<.03:raise ValueError("RAMP_HATCH")
        if ink((145,270,155,274))>.02:raise ValueError("RAMP_VOID")
    return {"pdf_sha256":sha256(Path(path).read_bytes()).hexdigest(),"checked_dimensions":10,
            "manufacturing_release_allowed":False}
