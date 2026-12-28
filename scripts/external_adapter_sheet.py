"""Черновой А2 по внешней модели, с вынесенной стороной зенковки."""
import hashlib
from math import hypot
from pathlib import Path
import fitz
from assembly_sheet import Sheet,U
from cross_channel_sheet import chain,width_dim,height_dim
from form1_layout import form1,verify_form1

MUTATIONS={
    "change_angle":("90°","120°","COUNTERSINK"),
    "change_diameter":("⌀17,5","⌀18,5","COUNTERSINK"),
    "change_allowance":("±0,1","±1","GENERAL_TOLERANCE"),
    "replace_iso":("ISO 2768-mK","ISO 2768:2026","GENERAL_TOLERANCE"),
    "drop_iso":("ISO 2768-mK. ","","GENERAL_TOLERANCE"),
    "widen_scope":("в пределах одного массива","для всех отверстий","GENERAL_TOLERANCE"),
    "change_edge":("0,2–0,4","0,2–0,8","EDGES"),
    "fake_ra":("Ra не задана","Ra 3,2","EDGES"),
    "fake_release":("не разрешает","разрешает","RELEASE_GUARD"),
}
LABELS=[("1","M5–6H, скв.","15; 57","30","—"),
        ("2","M4–6H, скв.","135; 315","8; 92","—"),
        ("3","⌀9, скв.","86; 284","30; 70","Лицевая"),
        ("4","⌀9, скв.","380; 410","35; 65","Обратная")]
COLS=(66,92,155,227,283,373)
TITLE="Плита переходная"
DX=66


def note_section(s,x,y,t,side):
    # Показан фрагмент шириной 26, глубина 10 мм, масштаб 5:1.
    z=[0,4.25,10] if side=="+" else [0,5.75,10]
    widths=[8.75,4.5,4.5] if side=="+" else [4.5,4.5,8.75]
    left=[(x-65,y),(x-widths[0]*5,y)]+[(x-w*5,y+5*d) for w,d in zip(widths[1:],z[1:])]+[(x-65,y+50)]
    right=[(2*x-a,b) for a,b in left]
    for poly in (left,right):
        # Штрихуем в ограниченном контуре; не пересекаем пустоту.
        for k in range(int(min(a+b for a,b in poly))+1,int(max(a+b for a,b in poly)),5):
            pts=[]
            for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
                u,v=a+b,c+d
                if u<=k<v or v<=k<u:
                    a0=(k-u)/(v-u);pts.append((a+(c-a)*a0,b+(d-b)*a0))
            if len(pts)==2:s.line(*pts,.18)
        s.poly(poly,.55)
    chain(s,(x,y-6),(x,y+52))
    s.text(x,y-11,t,7.8)


def wrapped_note(s,t):
    result=[];line=""
    for word in t.split():
        trial=(line+" "+word).strip()
        if line and s.c.stringWidth(trial,"Drawing",3.52*U)/U>72.5:
            result.append(line);line=word
        else:line=trial
    if line:result.append(line)
    return result

def draw(pdf,g,req,mode=""):
    swap=mode=="swap_table"
    flip=mode=="flip_sections"
    s=Sheet(pdf,594,420);s.rect(20,5,589,415,.6)
    s.text(277,22,"Плита переходная. Номинальная геометрия открытой модели",5.2)
    s.c.setTitle(TITLE+" · MEC-004 J")
    s.rect(DX,56,491,66,.57)
    width_dim(s,DX,491,42,56,"425")
    height_dim(s,56,66,526,491,"10")
    s.rect(DX,104,491,204,.57)
    height_dim(s,104,204,44,DX,"100")
    face={tuple(x) for x in g["cones"]["+Y"]}
    for x,z,d in g["holes"]:
        cz=100-z if mode=="mirror_m5_view" and d==4.2 else z
        cx,cy=DX+x,204-cz
        group="1" if d==4.2 else "2" if d==3.3 else "3" if (x,z) in face else "4"
        s.c.setLineWidth(.48*U);s.c.circle(*s.p(cx,cy),d/2*U)
        if group in ("1","2"):
            nominal=2.5 if group=="1" else 2
            s.c.setLineWidth(.20*U)
            s.c.arc((cx-nominal)*U,(420-cy-nominal)*U,
                    (cx+nominal)*U,(420-cy+nominal)*U,25,270)
        if group=="3":
            s.c.setLineWidth(.38*U);s.c.circle(*s.p(cx,cy),8.75*U)
        chain(s,(cx-5,cy),(cx+5,cy));chain(s,(cx,cy-5),(cx,cy+5))
        s.text(cx+8,cy+4 if z>=90 else cy-7,group,3.8)
        if (x,z) in ((86,30),(410,35)):
            c="А" if x==86 else "Б"
            for k in (-19,19):
                a=cx+k
                s.line((a-2,cy),(a+2,cy),.75)
                s.line((a,cy+8),(a,cy+1),.25);s.arrow(a,cy+1,0,-1)
                s.text(a+(-6 if k<0 else 6),cy+12,c,7.8)
    s.text(489,100,"Вид с лицевой стороны",3.9)
    s.text(66,216,"Координаты центров от левой и нижней границ вида, мм",3.9,False)
    for x in COLS:s.line((x,223),(x,272),.23)
    for y in (223,232,242,252,262,272):s.line((66,y),(373,y),.23)
    def row(y,cells):
        for a,b,t in zip(COLS,COLS[1:],cells):s.text((a+b)/2,y,t,3.65)
    row(229,("Группа","Отверстие","X","Z","Сторона зенковки"))
    for i,cells in enumerate(LABELS):
        if swap and i>=2:cells=(*cells[:-1],LABELS[5-i][-1])
        row(239+10*i,cells)
    note_section(s,485,232,"А–А (5:1)","+" if not flip else "-")
    note_section(s,485,299,"Б–Б (5:1)","-" if not flip else "+")
    ny=74
    for y,row in req["requirements"].items():
        t=row["text"]
        if mode in MUTATIONS:
            old,new,req_id=MUTATIONS[mode]
            if row["id"]==req_id:
                if old not in t: raise ValueError(f"Мутация не применена: {mode}")
                t=t.replace(old,new,1)
        for line in wrapped_note(s,t):
            s.text(515,ny,line,3.52,False);ny+=6.4
    form1(s,designation=req["designation"],name=TITLE,material="EN AW-6082-T6",scale="1:1",
          page_format="А2",revision="J",auxiliary=False)
    s.finish()


def audit_main_view(paths,g):
    """Match closed cubic circle contours to their STEP size and address.
    PDF coordinates are in pt, top-left origin; do not count open thread arcs."""
    eps=.035
    def near(a,b):
        return all(abs(x-y)<eps for x,y in zip(a,b))
    frame=(66,104,491,204)
    if sum(near(tuple(v/U for v in d["rect"]),frame)
           and len(d["items"])==1 and d["items"][0][0]=="re" for d in paths)!=1:
        raise ValueError("MEC_VIEW_FRAME")
    hits=[]
    for path in paths:
        curves=path["items"]
        if not curves or any(c[0]!="c" for c in curves):
            continue
        x0,y0,x1,y1=(v/U for v in path["rect"])
        if not (x0>=frame[0]-eps and x1<=frame[2]+eps
                and y0>=frame[1]-eps and y1<=frame[3]+eps):
            continue
        pts=lambda p:(p.x/U,p.y/U)
        if not near(pts(curves[-1][-1]),pts(curves[0][1])):
            if len(curves)!=3: raise ValueError("MEC_OPEN_CONTOUR")
            continue
        if len(curves)!=4 or abs((x1-x0)-(y1-y0))>=eps:
            raise ValueError("MEC_VIEW_SHAPE")
        cx,cy=(x1+x0)/2,(y1+y0)/2
        radius=(x1-x0)/2
        for i,c in enumerate(curves):
            if not near(pts(c[-1]),pts(curves[(i+1)%4][1])):
                raise ValueError("MEC_VIEW_SHAPE")
            start,pt1,pt2,stop=c[1:]
            # Five parameters across each cubic test shape, not merely its bbox.
            for t in (0,.25,.5,.75,1):
                q=1-t
                ws=(q**3,3*q*q*t,3*q*t*t,t**3)
                a,b=(sum(w*getattr(p,k)/U for w,p in zip(ws,(start,pt1,pt2,stop))) for k in ("x","y"))
                if abs(hypot(a-cx,b-cy)-radius)>=eps:
                    raise ValueError("MEC_VIEW_SHAPE")
        hits.append((cx-frame[0],frame[3]-cy,2*radius))
    expected=[tuple(h) for h in g["holes"]]+[(*p,17.5) for p in g["cones"]["+Y"]]
    for e in expected:
        matches=[h for h in hits if near(h,e)]
        if len(matches)!=1:
            raise ValueError("MEC_VIEW_ADDRESS")
        hits.remove(matches[0])
    if hits: raise ValueError("MEC_VIEW_ADDRESS")

def audit(pdf,g,req,*,check_main_view=True):
    if req["release_allowed"] is not False:
        raise ValueError("MEC_RELEASE_STATE")
    with fitz.open(pdf) as doc:
        page,=doc
        verify_form1(page,page_format="А2",designation=req["designation"],name=TITLE,
                     material="EN AW-6082-T6",scale="1:1",revision="J")
        box=lambda r:" ".join(page.get_textbox(fitz.Rect(*(v*U for v in r))).split())
        for i,row in enumerate(LABELS):
            y=239+i*10
            for a,b,t in zip(COLS,COLS[1:],row):
                if box((a,y-5,b,y+2))!=t:raise ValueError("MEC_TABLE")
        note_lines=[l for l in page.get_text("dict")["blocks"] if l["type"]==0]
        printed=[]
        for block in note_lines:
            for line in block["lines"]:
                for span in line["spans"]:
                    x,y=span["origin"]
                    if abs(x/U-515)<.06 and 68<y/U<215:printed.append((y/U,span["text"]))
        chunks=[]
        for y,t in sorted(printed):
            if len(t)>2 and t[0].isdigit() and t[1:3]==". ":chunks.append(t.strip())
            elif chunks:chunks[-1]+=" "+t.strip()
        rows=list(req["requirements"].values())
        for i,row in enumerate(rows):
            if i>=len(chunks) or chunks[i]!=row["text"]:raise ValueError("MEC_TT_"+row["id"])
        if len(chunks)!=len(rows):raise ValueError("MEC_TT_EXTRA")
        lines=[]
        paths=page.get_drawings()
        if check_main_view: audit_main_view(paths,g)
        for d in paths:
            for kind,*p in d["items"]:
                if kind=="l":lines.append(tuple((a.x/U,a.y/U) for a in p))
        def has(a,b):
            return any(max(abs(x-y) for q,p in zip((a,b),c) for x,y in zip(q,p))<.035
                       for d in lines for c in (d,d[::-1]))
        # Наружный край расширенной стенки находится на разных торцах; текст не заменяет контур.
        if not (has((441.25,232),(462.5,253.25)) and has((462.5,327.75),(441.25,349))):
            raise ValueError("MEC_SECTION_SIDE")


    return dict(pdf_sha256=hashlib.sha256(Path(pdf).read_bytes()).hexdigest(),
                verified_axes=len(g["holes"]), front_mouths=len(g["cones"]["+Y"]),
                rear_mouths=len(g["cones"]["-Y"]), manufacturing_release_allowed=False)
