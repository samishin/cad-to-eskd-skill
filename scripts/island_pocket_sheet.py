"""Single A2 sheet, top view and two true axial sections of the recessed island."""
from hashlib import sha256
from pathlib import Path
import math
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from coating_address_sheet import h,v,leader,segs
from island_pocket_geometry import ID,validate
from ramp_pocket_sheet import hatch
from early_roughness import EarlyStyle,draw_basic,general
RA56=EarlyStyle(2.85,5.7,.22,30,3.8,.9)
NAME="Плита с бобышкой"
A=[(0,0),(100,0),(100,32),(88,32),(88,12),(55,12),(55,24),(47,24),(47,8),(37,8),(37,24),(29,24),(29,12),(12,12),(12,32),(0,32)]
B=[(0,0),(70,0),(70,32),(58,32),(58,12),(48,12),(48,24),(40,24),(40,8),(30,8),(30,24),(22,24),(22,12),(12,12),(12,32),(0,32)]
TOP=lambda x,y:(70+2*x,200-2*y)
SA=lambda x,z:(70+2*x,340-2*z)
SB=lambda y,z:(355+2*y,177-2*z)
NOTES=[
    "1. Глубина кармана — от верхней плоскости.",
    "2. Глубина отверстия — от торца бобышки.",
    "3. Отверстие глухое, с плоским дном.",
    "4. Оси бобышки и отверстия номинально общие.",
    "5. Ra 1,6 — торец бобышки; Ra 0,8 — стенка",
    "    отверстия; Ra 3,2 — дно кармана.",
    "6. Материал не задан. Учебный лист, не для изготовления.",
]
# Each tuple: label, dimension endpoints, origin endpoints. Explicit asymmetric
# anchors avoid using a witness line at the adjacent surface.
DIM=[
    ("100 ±0,2",(70,29),(270,29),(70,60),(270,60)),
    ("76 ±0,2",(94,45),(246,45),(94,96),(246,96)),
    ("70 ±0,2",(36,60),(36,200),(70,60),(70,200)),
    ("46 ±0,2",(293,84),(293,176),(234,84),(234,176)),
    ("12 ±0,2",(70,218),(94,218),(70,200),(94,164)),
    ("12 ±0,2",(54,176),(54,200),(106,176),(70,200)),
    ("42 ±0,2",(70,235),(154,235),(70,200),(154,200)),
    ("35 ±0,2",(314,130),(314,200),(270,130),(270,200)),
    ("32 ±0,2",(49,276),(49,340),(70,276),(70,340)),
    ("20 ±0,1",(291,276),(291,316),(270,276),(246,316)),
    ("8 ±0,1",(225,276),(225,292),(246,276),(180,292)),
    ("16 ±0,1",(433,129),(433,161),(435,129),(435,161)),
]
LD=[((97.515,87.515),(119,95),(145,95),"4×R6 ±0,1"),
    ((154+26/math.sqrt(2),130-26/math.sqrt(2)),(197,102),(237,102),"⌀26 ±0,05"),
    ((154+10/math.sqrt(2),130+10/math.sqrt(2)),(192,148),(234,148),"⌀10 ±0,05")]
def dim(s,t,a,b,o,p):
    vertical=a[0]==b[0]
    for end,origin in ((a,o),(b,p)):
        d=end[0]-origin[0] if vertical else end[1]-origin[1]
        sign=1 if d>0 else -1
        to=(end[0]+1.5*sign,end[1]) if vertical else (end[0],end[1]+1.5*sign)
        s.line(origin,to,.20)
    s.line(a,b,.22)
    if vertical:
        s.arrow(*a,0,-1);s.arrow(*b,0,1)
        c=s.c;c.saveState();c.translate(*s.p(a[0]-2,(a[1]+b[1])/2));c.rotate(90)
        c.setFont("Drawing",3.8*U);c.drawCentredString(0,0,t);c.restoreState()
    else:
        s.arrow(*a,-1,0);s.arrow(*b,1,0);s.text((a[0]+b[0])/2,a[1]-2,t,3.8)
def cutmark(s,x,y,dx,dy,t,size=7.8):
    s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.65)
    s.line((x-9*dx,y-9*dy),(x,y),.25)
    s.arrow(x,y,dx,dy);s.text(x-14*dx,y-14*dy+1,t,size)
def ra56(s,tip,elbow,end,value):
    # Preserve exact target, leader, arrow; corrected basic sign, not a process order.
    s.line(tip,elbow,.22)
    dx,dy=tip[0]-elbow[0],tip[1]-elbow[1];m=math.hypot(dx,dy)
    if m:s.arrow(*tip,dx/m,dy/m)
    x,y=elbow
    style=EarlyStyle(RA56.h,RA56.H,RA56.width,end-x,RA56.text_size,RA56.offset)
    draw_basic(s,elbow,style,value=value)
def draw(path,g,r,mode=""):
    validate(r)
    if g["cylinders"]!={"13":[42,35,12,24],"5":[42,35,8,24]}:raise ValueError("ISLAND_GEOMETRY")
    s=Sheet(path,594,420);c=s.c
    s.rect(20,5,589,415,.55)
    s.rect(70,60,270,200,.55)
    c.setLineWidth(.55*U);c.roundRect(*s.p(94,176),152*U,92*U,12*U,stroke=1,fill=0)
    for x,rad in ((186 if mode=="mirror" else 154,26),(158 if mode=="eccentric" else 186 if mode=="mirror" else 154,10)):
        c.circle(*s.p(x,130),rad*U,stroke=1,fill=0)
    c.setDash([7*U,1.3*U,1*U,1.3*U])
    s.line((64,130),(276,130),.18);s.line((154,54),(154,206),.18);c.setDash()
    for x in (61,281):cutmark(s,x,130,0,1 if mode=="cut_reverse" else -1,"А",4 if mode=="small_cut_label" else 7.8)
    for y in (54,206):cutmark(s,154,y,-1,0,"Б",4 if mode=="small_cut_label" else 7.8)
    for i,(t,a,b,o,p) in enumerate(DIM):
        if i==11 and mode=="depth_origin":o=(435,113)
        dim(s,t,a,b,o,p)
    for q,b,e,t in LD:leader(s,q,b,e,t)
    s.text(172,254,"А–А",4.8 if mode=="small_section_caption" else 7.8);s.text(425,75,"Б–Б",4.8 if mode=="small_section_caption" else 7.8)
    aa=A if mode!="bore_floor" else [(x,12 if z==8 else z) for x,z in A]
    bb=B if mode!="bore_floor" else [(x,12 if z==8 else z) for x,z in B]
    for poly,trans in ((aa,SA),(bb,SB)):
        pts=[trans(*p) for p in poly]
        if mode!="no_hatch":hatch(s,pts)
        s.poly(pts,.55)
    c.setDash([7*U,1.3*U,1*U,1.3*U])
    s.line((154,268),(154,346),.18);s.line((425,105),(425,183),.18);c.setDash()
    # Separate roughness addresses. Leader to the annular top is
    # a planar ring, not the cylindrical outside wall.
    ra56(s,(166,292) if mode!="ra_swap" else (196,316),(181,264),211,"Ra 1,6")
    ra56(s,(415,149),(419,102),452,"Ra 0,8")
    ra56(s,(114,316),(105,272),133,"Ra 3,2")
    main_style=EarlyStyle(RA56.h,RA56.H,RA56.width,25,RA56.text_size,RA56.offset)
    general(s,(522,26),main_style,value="Ra 6,3",bracket_tip=(574,26),brackets=(567,582,25),bracket_size=5.4,general_text_size=5.2)
    for i,t in enumerate(NOTES):s.text(342 if mode=="bad_tt_position" else 405,(272 if mode=="bad_tt_position" else 294)+9*i,t,3.65,False)
    form1(s,designation=ID,name=NAME,material="Не задан",scale="2:1",page_format="А2",revision=r["revision"],current_field9=mode!="legacy_field9")
    s.finish()
def audit(path,g,r):
    validate(r)
    if g["cylinders"]!={"13":[42,35,12,24],"5":[42,35,8,24]}:raise ValueError("ISLAND_GEOMETRY")
    with fitz.open(path) as doc:
        if len(doc)!=1:raise ValueError("ISLAND_PAGE")
        p=doc[0];verify_form1(p,page_format="А2",designation=ID,name=NAME,scale="2:1",material="Не задан",revision=r["revision"],current_field9=True)
        font_sizes=[(''.join(chr(c[0]) for c in t['chars']),t['size']/U) for t in p.get_texttrace()]
        if sorted(round(v,2) for t,v in font_sizes if t in ('А','Б'))!=[7.8]*4:raise ValueError("ISLAND_CUT_LABEL_SIZE")
        if sorted(round(v,2) for t,v in font_sizes if t in ('А–А','Б–Б'))!=[7.8]*2:raise ValueError("ISLAND_SECTION_CAPTION_SIZE")
        ls=segs(p)
        def has(a,b,w):
            k=(*a,*b);rev=(*b,*a)
            return any(abs(v-w)<.012 and min(math.dist(z,k),math.dist(z,rev))<.04 for z,v,_ in ls)
        def txt(box):return " ".join(p.get_textbox(fitz.Rect(*(x*U for x in box))).split())
        for a,b,w in [((64,130),(276,130),.18),((154,54),(154,206),.18),
                      ((61,139),(61,130),.25),((281,139),(281,130),.25),
                      ((163,54),(154,54),.25),((163,206),(154,206),.25)]:
            if not has(a,b,w):raise ValueError("ISLAND_CUT_DIRECTION")
        for a,b in [((70,60),(270,60)),((270,60),(270,200)),((270,200),(70,200)),((70,200),(70,60)),
                    ((106,84),(234,84)),((246,96),(246,164)),((106,176),(234,176)),((94,96),(94,164))]:
            if not has(a,b,.55):raise ValueError("ISLAND_PLAN_LINES")
        for poly,trans in ((A,SA),(B,SB)):
            for a,b in zip(poly,poly[1:]+poly[:1]):
                if not has(trans(*a),trans(*b),.55):raise ValueError("ISLAND_SECTION")
        # Check round boundaries as separate paths, not text or a rectangular bbox alone.
        curves=[]
        for d in p.get_drawings():
            if abs((d["width"] or 0)/U-.55)>.01:continue
            for item in d["items"]:
                if item[0]=="c":
                    curves.append(tuple((round(q.x/U,3),round(q.y/U,3)) for q in item[1:]))
        pairs=[((106,84),(94,96)),((234,84),(246,96)),((246,164),(234,176)),((94,164),(106,176))]
        for r0 in (26,10):
            corners=[(154+r0,130),(154,130-r0),(154-r0,130),(154,130+r0)]
            pairs.extend(zip(corners,corners[1:]+corners[:1]))
        for a,b in pairs:
            if not any((pts[0],pts[-1]) in [(a,b),(b,a)] for pts in curves):raise ValueError("ISLAND_PLAN_ARCS")
        for t,a,b,o,q in DIM:
            if not has(a,b,.22):raise ValueError("ISLAND_DIM_LINE")
            vertical=a[0]==b[0]
            box=(a[0]-10,a[1]-15,a[0],b[1]+15) if vertical else (a[0]-12,a[1]-8,b[0]+12,a[1])
            if t not in txt(box):raise ValueError("ISLAND_DIM_TEXT:"+t)
            for e,h0 in ((a,o),(b,q)):
                d=e[0]-h0[0] if vertical else e[1]-h0[1];sign=1 if d>0 else -1
                end=(e[0]+1.5*sign,e[1]) if vertical else (e[0],e[1]+1.5*sign)
                if not has(h0,end,.20):raise ValueError("ISLAND_DIM_ORIGIN")
        for q,b,e,t in LD:
            if not has(q,b,.22) or not has(b,e,.22) or t not in txt((b[0]-1,b[1]-8,e[0]+1,b[1])):raise ValueError("ISLAND_DIAM_RADIUS")
        for a,b in [((166,292),(181,264)),((415,149),(419,102)),((114,316),(105,272))]:
            if not has(a,b,.22):raise ValueError("ISLAND_RA")
        from pdf_roughness_0056_0057 import check_rough
        check_rough(p,"0056")
        for i,t in enumerate(NOTES):
            if t.strip()!=txt((404,286+i*9,588,295+i*9)):raise ValueError("ISLAND_NOTES")
        def ink(box):
            pix=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*(x*U for x in box)),colorspace=fitz.csGRAY)
            return sum(k<110 for k in pix.samples)/len(pix.samples)
        if min(ink((74,289,90,309)),ink((359,126,375,146)))<.03:raise ValueError("ISLAND_HATCH")
        if ink((118,290,124,305))>.02 or ink((382,130,390,145))>.02:raise ValueError("ISLAND_VOID")
    return {"pdf_sha256":sha256(Path(path).read_bytes()).hexdigest(),"checked_dimensions":15,"manufacturing_release_allowed":False}
