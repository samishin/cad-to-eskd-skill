"""One A2 sheet: four aligned views, two addressed eccentricities and phase."""
from hashlib import sha256
import math
from pathlib import Path
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from early_roughness import EarlyStyle,draw_basic,general
RA57=EarlyStyle(2.65,5.3,.22,34,3.5,.9)
from coating_address_sheet import segs
from cross_channel_sheet import chain
from double_eccentric_geometry import ID,validate
NAME="Вал эксцентриковый"
X0=210; FRONT=115; TOP=250; RIGHT=100; LEFT=450
def projections(g):
    # Front viewed from -Y: upward +Z; top viewed from +Z: upward +Y.
    result=[]
    for base,direction in ((FRONT,3),(TOP,2)):
        cyl=[]
        for x0,x1,y,z,rad in g["cylinders"]:
            c=(y,z)[direction-2]
            cyl.append((X0+2*x0,X0+2*x1,base-2*(c+rad),base-2*(c-rad)))
        # Shoulder edge is visible full outer diameter at both interfaces.
        a,b,c=cyl
        # Adjacent edges at same x are collinear; draw full shoulder exactly once.
        lines=[((r[0],r[2]),(r[1],r[2])) for r in cyl]+[((r[0],r[3]),(r[1],r[3])) for r in cyl]
        lines += [((a[0],a[2]),(a[0],a[3])),((b[0],b[2]),(b[0],b[3])),
                  ((b[1],b[2]),(b[1],b[3])),((c[1],c[2]),(c[1],c[3]))]
        axes=[((X0-4,base),(X0+140,base)),
              ((a[0]-4,(a[2]+a[3])/2),(a[1]+4,(a[2]+a[3])/2)),
              ((c[0]-4,(c[2]+c[3])/2),(c[1]+4,(c[2]+c[3])/2))]
        result.append((lines,[axes[0]]+[p for p in axes[1:] if p[0][1]!=base]))
    return result
def circles(g):
    a,b,c=g["cylinders"]
    # First-angle projection: right view goes LEFT of front; left view goes RIGHT.
    return [(RIGHT,FRONT,2*b[4]),(RIGHT+2*c[2],FRONT-2*c[3],2*c[4]),
            (LEFT,FRONT,2*b[4]),(LEFT-2*a[2],FRONT-2*a[3],2*a[4])]
def end_axes(g):
    a,b,c,d=circles(g)
    return [((RIGHT-49,FRONT),(RIGHT+49,FRONT)),((RIGHT,FRONT-49),(RIGHT,FRONT+49)),
            ((b[0],FRONT-32),(b[0],FRONT+49)),
            ((LEFT-49,FRONT),(LEFT+49,FRONT)),((LEFT,FRONT-49),(LEFT,FRONT+49)),
            ((LEFT-32,d[1]),(LEFT+49,d[1]))]
DIMS=[
 ("68 ±0,1",(210,36),(346,36),(210,83),(346,91)),
 ("22 ±0,05",(210,52),(254,52),(210,83),(254,71)),
 ("20 ±0,05",(254,52),(294,52),(254,71),(294,71)),
 ("⌀24 ±0,02",(189,83),(189,131),(210,83),(210,131)),
 ("⌀24 ±0,03",(367,91),(367,139),(346,91),(346,139)),
 ("⌀44 ±0,1",(367,206),(367,294),(294,206),(294,294)),
]
RAS=[((230,131),(221,182),257,"Ra 0,8"),((324,139),(330,184),361,"Ra 1,6"),
     ((273,206),(270,196),304,"Ra 3,2")]
NOTES=[
    "1. Оси Л и П — оси левой и правой шеек; О — ось средней поверхности.",
    "2. Направление угла — от ОЛ к ОП по часовой стрелке,",
    "    в направлении взгляда справа (см. схему).",
    "3. Оси трёх цилиндрических поверхностей номинально параллельны.",
    "4. Размер правой шейки по длине замыкает цепь габарита.",
    "5. Материал не задан. Учебный лист, не для изготовления.",
]
def dim_components(t,a,b,o,p):
    vert=a[0]==b[0]
    ext=[]
    for e,h in ((a,o),(b,p)):
        d=e[0]-h[0] if vert else e[1]-h[1];k=1 if d>0 else -1
        to=(e[0]+1.5*k,e[1]) if vert else (e[0],e[1]+1.5*k)
        ext.append((h,to))
    dirs=((0,-1),(0,1)) if vert else ((-1,0),(1,0))
    return vert,ext,dirs
def dimension(s,t,a,b,o,p,seen_ext=None):
    vert,ext,dirs=dim_components(t,a,b,o,p)
    for h,e in ext:
        if seen_ext is None or (h,e) not in seen_ext:
            s.line(h,e,.20)
            if seen_ext is not None:seen_ext.add((h,e))
    s.line(a,b,.22)
    for e,d in zip((a,b),dirs):s.arrow(*e,*d)
    if vert:
        c=s.c;c.saveState();c.translate(*s.p(a[0]-2,(a[1]+b[1])/2));c.rotate(90)
        c.setFont("Drawing",3.5*U);c.drawCentredString(0,0,t);c.restoreState()
    else:s.text((a[0]+b[0])/2,a[1]-1.7,t,3.5)
# Offset dimension arrows outside the short dimension interval. Axis traces
# and extensions start at the outer tips of the corresponding centres.
OFF_R=[((100,164),(100,179.5),.20),((108,164),(108,179.5),.20),
       ((90,177),(136,177),.22)]
OFF_L=[((499,107),(507,107),.20),((499,115),(507,115),.20),
       ((505,96),(505,125),.22),((505,96),(535,96),.22)]
OA=[(100,177,1,0),(108,177,-1,0),(505,107,0,1),(505,115,0,-1)]
PHASE_LINES=[((445,250),(445,211),.25),((445,250),(484,250),.25)]
ARC=((445,226),(458.254834,226),(469,236.745166),(469,250))
def draw(path,g,r,mode=""):
    validate(r)
    if g["cylinders"]!=[[0.,22.,0.,4.,12.],[22.,42.,0.,0.,22.],[42.,68.,4.,0.,12.]]:raise ValueError("ECC_PDF_INPUT")
    s=Sheet(path,594,420);c=s.c
    s.rect(20,5,589,415,.55)
    for index,(group,axes) in enumerate(projections(g)):
        for a,b in group:
            if mode=="projection_bad" and index==1 and a==(294,218) and b==(346,218):a,b=(294,226),(346,226)
            s.line(a,b,.55)
        for a,b in axes:chain(s,a,b)
    for i,(x,y,rad) in enumerate(circles(g)):
        if mode=="right_mirror" and i==1:x=2*RIGHT-x
        if mode=="left_down" and i==3:y=2*FRONT-y
        c.setLineWidth(.55*U);c.circle(*s.p(x,y),rad*U,stroke=1,fill=0)
    if mode=="extra_circle":
        c.setLineWidth(.55*U);c.circle(*s.p(LEFT+8,FRONT),24*U,stroke=1,fill=0)
    for a,b in end_axes(g):chain(s,a,b)
    seen_ext=set()
    for i,(t,a,b,o,p) in enumerate(DIMS):
        if mode=="diam_address" and i==3:o=(210,91)
        if mode=="station_address" and i==2:o=(210,83)
        dimension(s,t,a,b,o,p,seen_ext)
    for a,b,w in OFF_R+OFF_L:
        if mode=="offset_wrong" and a==(499,107):a=(499,99)
        s.line(a,b,w)
    for x,y,dx,dy in OA:s.arrow(x,y,dx,dy)
    s.text(121,175,"4 ±0,05",3.5)
    s.text(520,94,"4 ±0,05",3.5)
    # Phase schematic has common viewing direction, no size scale, no false
    # projection of the remote journal through the middle cylinder.
    s.text(465,194,"Схема фаз (без масштаба)",4.2)
    s.text(465,201,"В направлении взгляда справа",3.5)
    for a,b,w in PHASE_LINES:s.line(a,b,w)
    s.text(440,254,"О",3.5);s.text(445,208,"П" if mode=="phase_labels" else "Л",3.5);s.text(490,251,"Л" if mode=="phase_labels" else "П",3.5)
    c.setLineWidth(.22*U)
    pts=ARC if mode!="phase_arc" else ((445,226),(431.745166,226),(421,236.745166),(421,250))
    c.bezier(*[i for p in pts for i in s.p(*p)])
    s.arrow(445,226,-1,0);s.arrow(469,250,0,1)
    s.text(483,230,"90° ±0,5°",3.5)
    for i,(tip,e,end,t) in enumerate(RAS):
        if mode=="ra_address" and i==0:tip=(239,83)
        # Standard basic sign on a leader shelf; point of leader touches the
        # named cylindrical generatrix, not a stepped end face.
        s.line(tip,e,.22);dx,dy=tip[0]-e[0],tip[1]-e[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
        x,y=e
        style=EarlyStyle(RA57.h,RA57.H,RA57.width,end-x,RA57.text_size,RA57.offset)
        draw_basic(s,e,style,value=t)
    main_style=EarlyStyle(RA57.h,RA57.H,RA57.width,25,RA57.text_size,RA57.offset)
    general(s,(522,26),main_style,value="Ra 6,3",bracket_tip=(574,26),brackets=(567,582,25),bracket_size=5,general_text_size=5)
    for i,t in enumerate(NOTES):s.text(405,299+9*i,t,3.5,False)
    form1(s,designation=ID,name=NAME,material="Не задан",scale="2:1",page_format="А2",revision=r["revision"])
    if mode=="masked_angle":
        c.setFillColorRGB(1,1,1);c.rect(*s.p(469,233),33*U,10*U,stroke=0,fill=1);c.setFillColorRGB(0,0,0)
    s.finish()

def audit(path,g,r):
    validate(r)
    with fitz.open(path) as d:
        if len(d)!=1:raise ValueError("ECC_PDF_PAGE")
        p=d[0];verify_form1(p,designation=ID,name=NAME,material="Не задан",scale="2:1",page_format="А2",revision=r["revision"])
        ls=segs(p);rec=p.get_drawings()
        def has(a,b,w):
            k=(*a,*b);rev=(*b,*a)
            return any(abs(v-w)<.012 and min(math.dist(z,k),math.dist(z,rev))<.04 for z,v,_ in ls)
        def txt(box):return " ".join(p.get_textbox(fitz.Rect(*(x*U for x in box))).split())
        def near(a,b):return max(abs(c-e) for c,e in zip(a,b))<.045
        def q(k):return (k.x/U,k.y/U)
        def ar(x,y,dx,dy):
            a,b=x-dx*2.7,y-dy*2.7
            pp=((x,y),(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx))
            for z in rec:
                if z['type']!='f':continue
                vertices=[q(t) for item in z['items'] if item[0]=='l' for t in item[1:]]
                if all(any(near(k,c) for c in vertices) for k in pp):return True
            return False
        for group,axes in projections(g):
            if not all(has(a,b,.55) for a,b in group):raise ValueError("ECC_PDF_PROJECTION")
            if not all(has(a,b,.2) for a,b in axes):raise ValueError("ECC_PDF_AXIS")
        for a,b in end_axes(g):
            if not has(a,b,.2):raise ValueError("ECC_PDF_AXIS")
        actual_circles=[z for z in rec if z["type"]=="s" and len(z["items"])==4 and all(k[0]=="c" for k in z["items"]) and abs(z["width"]/U-.55)<.02]
        if len(actual_circles)!=4:raise ValueError("ECC_PDF_CIRCLE_COUNT")
        for x,y,rad in circles(g):
            if not any(z['type']=='s' and len(z['items'])==4 and all(k[0]=='c' for k in z['items']) and near(q(z['rect'].tl),(x-rad,y-rad)) and near(q(z['rect'].br),(x+rad,y+rad)) and abs(z['width']/U-.55)<.02 for z in rec):
                raise ValueError("ECC_PDF_END_ADDRESS")
        expected_ext=[(h,e) for t,a,b,o,pp in DIMS[:3] for h,e in dim_components(t,a,b,o,pp)[1]]
        for (x,y,X,Y),w,_ in ls:
            if abs(w-.20)<.012 and min(y,Y)<60 and min(x,X)>=180 and max(x,X)<=355:
                if not any((near((x,y),h) and near((X,Y),e)) or (near((X,Y),h) and near((x,y),e)) for h,e in expected_ext):raise ValueError("ECC_PDF_DIM_ADDRESS")
        for t,a,b,o,pp in DIMS:
            vert,ext,dirs=dim_components(t,a,b,o,pp)
            if not has(a,b,.22) or not all(has(h,e,.20) for h,e in ext):raise ValueError("ECC_PDF_DIM_ADDRESS")
            if not all(ar(*e,*dr) for e,dr in zip((a,b),dirs)):raise ValueError("ECC_PDF_DIM_ARROW")
            box=(a[0]-10,a[1]-4,a[0],b[1]+4) if vert else (a[0]-1,a[1]-7,b[0]+1,a[1])
            if t not in txt(box):raise ValueError("ECC_PDF_DIM_TEXT:"+t)
        if not all(has(a,b,w) for a,b,w in OFF_R+OFF_L) or not all(ar(*v) for v in OA):raise ValueError("ECC_PDF_OFFSET")
        if txt((111,168,139,177))!="4 ±0,05" or txt((507,87,535,96))!="4 ±0,05":raise ValueError("ECC_PDF_OFFSET_VALUE")
        if not all(has(a,b,w) for a,b,w in PHASE_LINES) or not ar(445,226,-1,0) or not ar(469,250,0,1):
            raise ValueError("ECC_PDF_PHASE")
        if not any(all(near(q(a),b) for a,b in zip(k[1:],ARC)) for z in rec for k in z["items"] if k[0]=="c"):
            raise ValueError("ECC_PDF_PHASE_ARC")
        if txt((469,223,502,233))!="90° ±0,5°" or "В направлении взгляда справа" not in txt((418,196,514,203)):
            raise ValueError("ECC_PDF_PHASE_VALUE")
        if [txt(b) for b in [(436,248,444,255),(441,202,449,210),(486,245,494,252)]]!=["О","Л","П"]:raise ValueError("ECC_PDF_PHASE_LABELS")
        for tip,e,end,label in RAS:
            x,y=e;dx,dy=tip[0]-x,tip[1]-y;m=math.hypot(dx,dy)
            if not all([has(tip,e,.22),ar(*tip,dx/m,dy/m)]):raise ValueError("ECC_PDF_RA_ADDRESS")
        from pdf_roughness_0056_0057 import check_rough
        check_rough(p,"0057")
        for i,t in enumerate(NOTES):
            if txt((404,291+9*i,588,300+9*i)).strip()!=t.strip():raise ValueError("ECC_PDF_NOTES")
        # Endpoint and text masks must actually render. Check pixel density
        # in each isolated dimension/roughness/phase text band.
        boxes=[(220,29,337,36),(211,45,253,52),(255,45,293,52),
               (111,168,139,177),(507,87,535,96),(469,223,502,233)]
        boxes += [(x+3,y-4,end+1,y+1) for _,(x,y),end,_ in RAS]
        for b in boxes:
            pix=p.get_pixmap(matrix=fitz.Matrix(2,2),clip=fitz.Rect(*(v*U for v in b)),colorspace=fitz.csGRAY,alpha=False)
            if sum(v<120 for v in pix.samples)<20:raise ValueError("ECC_PDF_INVISIBLE")
    return dict(pdf_sha256=sha256(Path(path).read_bytes()).hexdigest(),phase=g["phase"],
                manufacturing_release_allowed=False,diameter_count=3,offset_count=2,phase_count=1)
