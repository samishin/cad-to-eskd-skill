"""One-sheet A2 for two equal bores with distinct coating ownership (fixed profile)."""
from hashlib import sha256
from pathlib import Path
import math
import fitz
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1
from coating_address_geometry import ID,validate

NAME="Плита с покрытием"
CX,CY,SY=160,126,287
TOP=lambda x,y:(CX+2*x,CY-2*y)
SEC=lambda x,z:(CX+2*x,SY-2*z)
SECTIONS=[[(-45,0),(-19,0),(-19,15),(-32,15),(-32,25),(-45,25)],
          [(-11,0),(11,0),(11,15),(-11,15)],
          [(19,0),(45,0),(45,25),(32,25),(32,15),(19,15)]]
NOTES=[
    "1. Размеры и Ra относятся к детали до покрытия.",
    "2. Зона Б: полоса дна кармана, от −10 до +10 по Y.",
    "3. Зона В: стенка отверстия 1, от z=5 ±0,2 до дна кармана.",
    "4. Стенка отверстия 2 и стенка 1 ниже z=5 не входят в зону.",
    "5. Другие поверхности вне зон Б и В. Покрытие не задано.",
    "6. Учебный лист. Не для изготовления.",
]
TABLE=[("Отв.","⌀, мм","X, мм","Y, мм","Исполнение"),
       ("1","8 ±0,05","−15 ±0,2","0 ±0,2","Сквозное"),
       ("2","8 ±0,05","+15 ±0,2","0 ±0,2","Сквозное")]
def h(s,a,b,y,sy,t):
    for x in (a,b):s.line((x,sy),(x,y+(-1.5 if sy>y else 1.5)),.20)
    s.line((a,y),(b,y),.22);s.arrow(a,y,-1,0);s.arrow(b,y,1,0);s.text((a+b)/2,y-2,t,3.8)
def v(s,a,b,x,sx,t):
    for y in (a,b):s.line((sx,y),(x+(-1.5 if sx>x else 1.5),y),.20)
    s.line((x,a),(x,b),.21);s.arrow(x,a,0,-1);s.arrow(x,b,0,1)
    c=s.c;c.saveState();c.translate(*s.p(x-2,(a+b)/2));c.rotate(90)
    c.setFont('Drawing',3.8*U);c.drawCentredString(0,0,t);c.restoreState()
def leader(s,target,b,end,t):
    s.line(target,b,.22);s.line(b,end,.22)
    dx,dy=target[0]-b[0],target[1]-b[1];m=math.hypot(dx,dy)
    s.arrow(*target,dx/m,dy/m)
    s.text((b[0]+end[0])/2,b[1]-2,t,3.8)
def draw(path,g,r,mode=""):
    validate(r)
    if g["solid_count"]!=1: raise ValueError("COATING_REQUIRED_GEOMETRY")
    s=Sheet(path,594,420);c=s.c
    s.rect(20,5,589,415,.55)
    s.text(160,28,"Вид сверху",4.6)
    s.rect(70,62,250,190,.48);s.rect(96,86,224,166,.48)
    h(s,70,250,43,62,"90 ±0,2");h(s,96,224,202,166,"64 ±0,2")
    v(s,62,190,49,70,"64 ±0,2");v(s,86,166,270,224,"40 ±0,2")
    for x,j in ((-15,1),(15,2)):
        a,b=TOP(x,0);c.setLineWidth(.48*U);c.circle(*s.p(a,b),8*U,stroke=1,fill=0)
        c.setDash([6*U,1.3*U,1*U,1.3*U]);s.line((a,b-11),(a,b+13),.19);c.setDash()
        leader(s,(a+5.66,b+5.66),(a+15,b+28),(a+27,b+28),str(j))
    c.setDash([7*U,1.4*U,1*U,1.4*U]);s.line((62,126),(257,126),.19);c.setDash()
    for x in (61,260):
        s.line((x-3,126),(x+3,126),.62);s.line((x,116),(x,126),.28)
        s.arrow(x,126,0,1);s.text(x,112,"А",4.1)
    s.text(160,228,"А–А",4.9)
    for poly in SECTIONS:
        p=[SEC(*xy) for xy in poly]
        if mode!="no_hatch":s.hatch(p,1,4)
        s.poly(p,.48)
    v(s,237,287,282,250,"25 ±0,1");v(s,257,287,266,250,"15 ±0,1")
    for x,j in ((-15,1),(15,2)):
        a,b=SEC(x,0);s.text(a,b+10,str(j),3.7)
    # Roughness symbol with an independent leader to uncoated floor.
    dest=(203,257) if mode!="ra_swap" else (250,237)
    s.line(dest,(219,220),.22);s.line((219,220),(215.2,215),.22)
    s.line((219,220),(224,209),.22);s.line((224,209),(247,209),.22)
    s.text(235,207,"Ra 3,2",3.7)
    # Independent graphical zone anchors, same ink weights in all variants.
    c.saveState();c.setDash([3.3*U,1.3*U,.6*U,1.3*U])
    delta=3 if mode=="shift" else 0
    for y in (-10+delta,10+delta):
        s.line(TOP(-32,y),TOP(32,y),.69)
    if mode=="mask_floor":
        c.saveState();c.setFillColorRGB(1,1,1)
        c.rect(*s.p(96.5,147),126*U,2*U,stroke=0,fill=1);c.restoreState()
    if mode=="clip_wall":
        p=c.beginPath();p.rect(*s.p(20,246),569*U,40*U);c.clipPath(p,stroke=0,fill=0)
    off={"scaled":1.8,"min":.8,"max":1.0}.get(mode,.9)
    for x in {"swap":[15],"both":[-15,15],"none":[]}.get(mode,[-15]):
        for k in (-1,1):
            u,v0=SEC(x+k*4,2 if mode=="long_wall" else 5)
            s.line((u-k*off,v0),(u-k*off,257),.69)
    c.restoreState()
    leader(s,(208,106),(231,78),(246,78),"Б")
    leader(s,(122.9,266),(129,308),(145,308),"В")
    s.line((122.9,277),(132.5,277),.22)
    s.text(337,55,"Таблица отверстий",4.6,False)
    cols=(337,356,398,448,490,553)
    for y in (64,76,88,100):s.line((cols[0],y),(cols[-1],y),.25)
    for x in cols:s.line((x,64),(x,100),.25)
    for i,row in enumerate(TABLE):
        for a,b,t in zip(cols,cols[1:],row):s.text((a+b)/2,72+12*i,t,3.75)
    s.text(337,113,"X и Y отсчитывать от центра кармана по виду сверху.",3.7,False)
    s.text(337,123,"Карман расположен симметрично наружному контуру.",3.7,False)
    s.text(337,133,"z=0 — нижняя плоскость детали на А–А.",3.7,False)
    s.text(337,144,"Границы полосы по Y: −10 ±0,2 и +10 ±0,2.",3.7,False)
    s.text(337,173,"Технические требования",4.6,False)
    for i,t in enumerate(NOTES):s.text(337,187+10*i,t,3.75,False)
    form1(s,designation=ID,name=NAME,material="Не задан",scale="2:1",page_format="А2",revision=r["revision"])
    s.finish()

def segs(page):
    out=[]
    def record(a,b,d):
        q=lambda x:round(x/U,3)
        out.append(((q(a.x),q(a.y),q(b.x),q(b.y)),d["width"]/U,d))
    for d in page.get_drawings():
        if d["width"] is None:continue
        for item in d["items"]:
            if item[0]=="l":record(item[1],item[2],d)
            elif item[0]=="re":
                x,y,z,t=item[1];corners=[fitz.Point(*p) for p in ((x,y),(z,y),(z,t),(x,t),(x,y))]
                for a,b in zip(corners,corners[1:]):record(a,b,d)
    return out
def audit(path,g,r):
    validate(r)
    if g["solid_count"]!=1 or len(g["sections"])!=4:raise ValueError("COATING_REQUIRED_GEOMETRY")
    with fitz.open(path) as doc:
        if len(doc)!=1:raise ValueError("COATING_SHEET_COUNT")
        p=doc[0]
        verify_form1(p,page_format="А2",designation=ID,name=NAME,scale="2:1",
                     material="Не задан",revision=r["revision"])
        ls=segs(p)
        def has(a,b,w):
            k=(*a,*b);rev=(*b,*a)
            return any(abs(v-w)<.008 and min(math.dist(z,k),math.dist(z,rev))<.035 for z,v,_ in ls)
        def txt(rect):return " ".join(p.get_textbox(fitz.Rect(*(v*U for v in rect))).split())
        for i,row in enumerate(TABLE):
            cs=(337,356,398,448,490,553)
            for a,b,word in zip(cs,cs[1:],row):
                if txt((a+.5,64+i*12,b-.5,76+i*12))!=word:raise ValueError("COATING_TABLE_ADDRESS")
        boxes=[((31,30,260,43),"90 ±0,2"),((90,192,226,202),"64 ±0,2"),
               ((39,64,49,188),"64 ±0,2"),((258,96,270,158),"40 ±0,2"),
               ((271,237,282,287),"25 ±0,1"),((255,257,266,287),"15 ±0,1"),
               ((334,136,575,147),"Границы полосы по Y: −10 ±0,2 и +10 ±0,2."),
               ((334,198,580,209),NOTES[2]),((223,200,248,209),"Ra 3,2")]
        for (box,want) in boxes:
            if want not in txt(box):raise ValueError("COATING_PDF_DIMENSION:"+want)
        if not has((203,257),(219,220),.22):raise ValueError("COATING_RA_ADDRESS")
        if not has((122.9,266),(129,308),.22):raise ValueError("COATING_ZONE_LEADER")
        if not has((208,106),(231,78),.22):raise ValueError("COATING_FLOOR_LEADER")
        for a,b in [((70,43),(250,43)),((96,202),(224,202)),((49,62),(49,190)),
                    ((270,86),(270,166)),((282,237),(282,287)),((266,257),(266,287))]:
            if not has(a,b,.21) and not has(a,b,.22):raise ValueError("COATING_DIMENSION_LINE")
        for x in (122,138,182,198):
            if not has((x,257),(x,287),.48):raise ValueError("COATING_BORE_EDGE")
        def ink(box):
            pix=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*(v*U for v in box)),
                             colorspace=fitz.csGRAY)
            return sum(k<110 for k in pix.samples)/len(pix.samples)
        if ink((86,261,98,275))<.035:raise ValueError("COATING_HATCH")
        mark=[(z,d) for z,v,d in ls if abs(v-.69)<.004]
        hor=sorted((z[1],z[0],z[2]) for z,d in mark if abs(z[1]-z[3])<.01)
        if hor!=[(106,96,224),(146,96,224)]:raise ValueError("COATING_FLOOR_ADDRESS")
        for y in (106,146):
            if not .40<ink((99,y-.10,220,y+.10))<.80:raise ValueError("COATING_BAND_NOT_VISIBLE")
        vert=sorted((z,d) for z,d in mark if abs(z[0]-z[2])<.01)
        if len(vert)!=2 or len(mark)!=4:raise ValueError("COATING_WALL_COUNT")
        for i,(z,d) in enumerate(vert):
            x=z[0];edge=(122,138)[i]
            if abs(x-edge)>5:raise ValueError("COATING_WALL_ADDRESS")
            if not .799< (x-edge)*(1 if i==0 else -1)<1.001:raise ValueError("COATING_PAPER_OFFSET")
            if sorted((z[1],z[3]))!=[257,277]:raise ValueError("COATING_INTERVAL")
            if d["dashes"].startswith("[]") or not .42<ink((x-.10,258,x+.10,276))<.82:
                raise ValueError("COATING_WALL_NOT_VISIBLE")
    return {"pdf_sha256":sha256(Path(path).read_bytes()).hexdigest(),"checked_dimensions":len(boxes),
            "wall_membership":{"1":"z=5..15","2":"excluded"},"manufacturing_release_allowed":False}
