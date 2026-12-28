"""Лист А2 направляющей: продольный разрез, поперечное сечение и таблица."""

from hashlib import sha256
from pathlib import Path
from math import hypot
from fractions import Fraction

import fitz

from assembly_sheet import Sheet, U
from form1_layout import form1, verify_form1

NAME = "Планка направляющая"
W, H = 594, 420
X, T, A, B, E = 63, 105, 226, 445, 222
HEAD = ("№", "От торца", "От плоск. А–А", "⌀ отв.", "⌀ расточки", "Глубина", "Вход", "Окончание")
COLS = (40, 62, 126, 201, 269, 345, 412, 488, 566)
RAY = (310, 322, 334, 346)
F = lambda v: Fraction(str(v))


def n(v):
    return f"{v:g}".replace(".", ",")


def d(v, t, sign="±"):
    return n(v) + " " + sign + t.replace(".", ",")


def design(g, r):
    if (r.get("step_sha256") != g["step_sha256"] or r.get("designation") != "СПУРВ.0024"
            or r.get("revision") != "01" or r.get("source") != "Авторское учебное задание"):
        raise ValueError("GUIDE_PAIR: требования не связаны с этим STEP.")
    size, tol, ht = (r[k] for k in ("size", "deviation", "hole_deviation"))
    if set(size) != set(tol) or set(ht) != {"station", "across", "through", "step_diameter",
                                          "step_depth", "blind", "blind_depth"}:
        raise ValueError("GUIDE_LIMIT: рабочий размер остался без допуска.")
    if any(F(t) <= 0 for t in (*tol.values(), *ht.values())):
        raise ValueError("GUIDE_LIMIT: неположительный допуск.")
    lo, hi = ({k: F(v)+s*F(tol[k]) for k,v in size.items()} for s in (-1, 1))
    if not (0 < lo["shelf"] < hi["shelf"] < lo["height"] and
            0 < lo["neck"] < hi["neck"] < lo["crown"] < hi["crown"] < lo["base"]):
        raise ValueError("GUIDE_LIMIT: профиль может потерять уступ или наклон.")
    min_land = None
    if list(h["id"] for h in r["holes"]) != [1,2,3,4]:
        raise ValueError("GUIDE_HOLES: идентификаторы не уникальны или неполны.")
    holes = sorted(r["holes"], key=lambda h: h["station"])
    radii = []
    for h in holes:
        t = h["kind"] == "top_step"
        depth = F(h["depth"]) + F(ht["step_depth" if t else "blind_depth"])
        wide = (F(h["step_diameter"])+F(ht["step_diameter"]) if t
                else F(h["diameter"])+F(ht["blind"]))
        if (depth >= (lo["height"]-hi["shelf"] if t else lo["shelf"]) or
                (t and F(h["step_diameter"]) <= F(h["diameter"])+F(ht["through"]))):
            raise ValueError("GUIDE_LIMIT: на пределе исчезают дно или уступ отверстия.")
        # Консервативная боковая перемычка: по самому узкому участку.
        land = (lo["neck"]-wide)/2 - F(ht["across"])
        min_land = land if min_land is None else min(land, min_land)
        radii.append(wide/2)
    s = F(ht["station"])
    pos = [F(h["station"]) for h in holes]
    if (min_land <= 0 or pos[0]-s-radii[0] <= 0 or lo["length"]-pos[-1]-s-radii[-1] <= 0
            or any(pos[i+1]-pos[i]-2*s-radii[i]-radii[i+1] <= 0 for i in range(len(pos)-1))):
        raise ValueError("GUIDE_LIMIT: на пределе отверстие пересекает границу или соседа.")
    return min_land


def contours(g):
    return [[[(x0+2*x,y0-2*z) for x,z in poly] for poly in g[key]]
            for key,x0,y0 in (("a",X,A),("b",B,E))]


def table(r):
    t = r["hole_deviation"]
    out = []
    for h in r["holes"]:
        common = (str(h["id"]), d(h["station"],t["station"]), d(0,t["across"]))
        if h["kind"] == "top_step":
            tail = (d(h["diameter"],t["through"],"+"), d(h["step_diameter"],t["step_diameter"],"+"),
                    d(h["depth"],t["step_depth"]), "Сверху", "Сквозное")
        else:
            tail = (d(h["diameter"],t["blind"],"+"), "—", d(h["depth"],t["blind_depth"]),
                    "Снизу", "Плоское дно")
        out.append(common + tail)
    return out


def hdim(s,a,b,y,sy,label,inside=False):
    for x in (a,b):
        s.line((x,sy),(x,y+(1.6 if y>sy else -1.6)))
    s.line((a,y),(b,y))
    s.arrow(a,y,-1,0); s.arrow(b,y,1,0)
    if inside:
        s.c.setFillColorRGB(1,1,1)
        s.poly([((a+b)/2+u,y+v) for u,v in ((-15,-5),(15,-5),(15,-.4),(-15,-.4))],fill=1)
        s.c.setFillColorRGB(0,0,0)
    s.text((a+b)/2,y-1.6,label,3.55)


def vdim(s,a,b,x,sx,label):
    for y,s0 in zip((a,b),sx):
        s.line((s0,y),(x+(1.6 if x>s0 else -1.6),y))
    s.line((x,a),(x,b))
    s.arrow(x,a,0,-1); s.arrow(x,b,0,1)
    s.c.saveState(); s.c.translate(*s.p(x-1.6,(a+b)/2)); s.c.rotate(90)
    s.c.setFont("Drawing",3.55*U); s.c.drawCentredString(0,0,label); s.c.restoreState()


def rough(s,tip,knee,value,right=True):
    # Знак со снятием материала, полка на выноске.
    x,y = knee
    s.line(tip,knee)
    sign = 1 if right else -1
    s.line(knee,(x-2*sign,y-3))
    s.line(knee,(x+4*sign,y-6))
    s.line((x+4*sign,y-6),(x+19*sign,y-6))
    s.text(x+11*sign,y-7,"Ra "+value,3.35)


def marking(s,x,y,t,direction):
    # Утолщённый край следа, стрелка направления взгляда.
    dx,dy = direction
    s.line((x-3*dy,y-3*dx),(x+3*dy,y+3*dx),.85)
    s.line((x-9*dx,y-9*dy),(x,y))
    s.arrow(x,y,dx,dy)
    s.text(x-15*dx,y-14*dy+1+(6 if t=="Б" and y>T else 0),t,7.2)


def dimension_labels(r):
    return {k:d(r["size"][k],r["deviation"][k]) for k in r["size"]}


def symbols(r):
    return [((415,194),(377,177),r["flank_ra"],False),
            ((475,194),(514,175),r["flank_ra"],True),
            ((466,E),(520,238),r["base_ra"],True)]


def draw(path,g,r,mode=""):
    design(g,r)
    size = r["size"]
    s = Sheet(path,W,H)
    s.c.setTitle(r["designation"]+" "+NAME)
    s.rect(20,5,589,415,.60)
    length = 2*size["length"]
    # Сверху видны только два верхних устья; глухие снизу раскрывает А–А.
    s.rect(X,T-size["base"],X+length,T+size["base"],.60)
    for y in (T-size["crown"],T+size["crown"]):
        s.line((X,y),(X+length,y),.60)
    for row in r["holes"]:
        if row["kind"] != "top_step":
            continue
        sx=X+2*row["station"]
        for rad in (row["diameter"],row["step_diameter"]):
            s.c.setLineWidth(.60*U); s.c.circle(*s.p(sx,T),rad*U)
        axis(s,(sx,T-15),(sx,T+15))
    axis(s,(X-9,T),(X+length+9,T))
    for xp in (X-12,X+length+12):
        marking(s,xp,T,"А",(0,1))
    bx=X+56
    for yp in (T-size["base"]-5,T+size["base"]+5):
        marking(s,bx,yp,"Б",(1,0))
    dim = dimension_labels(r)
    hdim(s,X,X+length,35,T-size["base"],dim["length"])
    s.text(X+length/2,165,"Вид сверху",4)
    for i, polygons in enumerate(contours(g)):
        for j, p in enumerate(polygons):
            s.hatch(p,1,3)
            if not (mode=="missing_contour" and i==0 and j==1):
                s.poly(p,.60)
    s.text(X+length/2,179,"А–А",7.2)
    s.text(B,164,"Б–Б",7.2)
    axis(s,(B,E-47),(B,E+8))
    # На Б–Б изображено только фактическое поперечное сечение.
    hdim(s,B-size["crown"],B+size["crown"],151,E-2*size["height"],dim["crown"])
    hdim(s,B-size["neck"],B+size["neck"],211,E-2*size["shelf"],dim["neck"],True)
    hdim(s,B-size["base"],B+size["base"],251,E,dim["base"])
    vdim(s,E-2*size["height"],E,349,(B-size["crown"],B-size["base"]),dim["height"])
    vdim(s,E-2*size["shelf"],E,550,(B+size["base"],B+size["base"]),dim["shelf"])
    for i,(tip,knee,value,right) in enumerate(symbols(r)):
        if mode=="wrong_roughness" and i==0:
            tip=(412,E)
        rough(s,tip,knee,value,right)
    s.rect(357,238,384,247)
    s.line((368,238),(368,247))
    s.poly([(359.5,244.5),(363,240.5),(366.3,240.5),(362.8,244.5)],.24)
    s.text(376,244,r["sole_flatness"],3.6)
    p,q=(384,242.5),(423,E if mode!="wrong_flatness" else E-16)
    s.line(p,q)
    length = hypot(q[0]-p[0],q[1]-p[1])
    s.arrow(*q,*[(b-a)/length for a,b in zip(p,q)])
    for h in r["holes"]:
        x = X+2*h["station"]
        axis(s,(x,A-43 if h["kind"]=="top_step" else A-16),(x,A+9))
        s.c.setLineWidth(.25*U); s.c.circle(*s.p(x,245),3.7*U)
        s.text(x,246.15,str(h["id"]),3.35)
    s.text(40,288,"Положение от левого торца и плоскости А–А. Глубина от поверхности входа; для сквозного отверстия указана глубина расточки.",3.58,False)
    s.rect(COLS[0],298,COLS[-1],351)
    for x in COLS[1:-1]:
        s.line((x,298),(x,351))
    for y in (306,317,329,341):
        s.line((COLS[0],y),(COLS[-1],y))
    for y,cells in zip((303.8,*RAY),(HEAD,*table(r))):
        for j,((l,u), txt) in enumerate(zip(zip(COLS,COLS[1:]),cells)):
            if mode=="wrong_depth" and y==322 and j==5:
                txt="5 ±0,10"
            if mode=="wrong_entry":
                if j==6 and y in (310,322):
                    txt="Снизу" if y==310 else "Сверху"
            s.text((l+u)/2,y,txt,3.45)
    s.line((544,15),(548,22)); s.line((548,22),(554,10)); s.line((554,10),(574,10))
    s.text(563,9,"Ra "+r["general_ra"],3.6)
    s.text(575,20,"(",4.4)
    s.line((578,17),(580,20)); s.line((580,20),(584,13))
    s.text(586,20,")",4.4)
    s.text(408,47,"1. Продольные грани профиля симметричны относительно плоскости А–А.",3.45,False)
    s.text(408,55,"2. Радиус сопряжения наклонной грани с уступом не более "+r["root_radius_max"]+" мм с каждой стороны.",3.45,False)
    s.text(408,63,"3. Заусенцы удалить.",3.45,False)
    s.text(408,75,"УЧЕБНЫЙ ЛИСТ. НЕ ДЛЯ ПРОИЗВОДСТВА.",3.55,False)
    form1(s,designation=r["designation"],name=NAME,material=r["material"],
          page_format="А2",scale="2:1",revision=r["revision"],auxiliary=False)
    s.finish()


def axis(s,p,q):
    s.c.setDash([7*U,2*U,U,2*U]); s.line(p,q,.22); s.c.setDash()


def audit(path,g,r):
    land = design(g,r)
    with fitz.open(path) as doc:
        page, = doc
        verify_form1(page,page_format="А2",designation=r["designation"],name=NAME,
                     material=r["material"],scale="2:1",revision=r["revision"])
        text = page.get_text()
        pix = page.get_pixmap(matrix=fitz.Matrix(2.5,2.5),colorspace=fitz.csGRAY)
        def visible(x,y):
            xp,yp=round(x*U*2.5),round(y*U*2.5)
            return any(pix.pixel(i,j)[0]<160 for j in range(yp-2,yp+3) for i in range(xp-2,xp+3))
        lines = []
        for obj in page.get_drawings():
            for i in obj["items"]:
                if i[0]=="l":
                    a,b=i[1:]
                    lines.append(((a.x/U,a.y/U),(b.x/U,b.y/U),(obj.get("width") or 0)/U))
        def segment(p,q,width=None):
            def distance(a,b):
                return hypot(a[0]-b[0],a[1]-b[1])
            return any((width is None or abs(w-width)<.03) and
                       (max(distance(p,a),distance(q,b))<.035 or max(distance(p,b),distance(q,a))<.035)
                       for a,b,w in lines)
        edge_count=0
        for group in contours(g):
            for poly in group:
                for p,q in zip(poly,poly[1:]+poly[:1]):
                    if not segment(p,q,.60) or not all(visible(p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1]))
                                                     for t in (.2,.5,.8)):
                        raise ValueError("GUIDE_PDF_SECTION: контур разреза утрачен.")
                    edge_count+=1
        for tip,knee,value,right in symbols(r):
            if not segment(tip,knee) or not visible(*(0.2*a+0.8*b for a,b in zip(tip,knee))):
                raise ValueError("GUIDE_PDF_RA: выноска не на нужной поверхности.")
            x,y=knee
            side=1 if right else -1
            if "Ra "+value not in page.get_text(clip=fitz.Rect(*[v*U for v in
                    (x+min(4*side,19*side),y-13,x+max(4*side,19*side),y-6)])):
                raise ValueError("GUIDE_PDF_RA: не читается значение на полке.")
        if (not segment((384,242.5),(423,E)) or
                r["sole_flatness"] not in page.get_text(clip=fitz.Rect(369*U,238*U,383*U,247*U))):
            raise ValueError("GUIDE_PDF_FLATNESS: не подтверждена рамка плоскостности подошвы.")
        if "Ra "+r["general_ra"] not in page.get_text(clip=fitz.Rect(546*U,5*U,574*U,12*U)):
            raise ValueError("GUIDE_PDF_RA: общая шероховатость не указана в поле.")
        for y,cells in zip((303.8,*RAY),(HEAD,*table(r))):
            for (l,u),val in zip(zip(COLS,COLS[1:]),cells):
                box=fitz.Rect(l*U,(y-5)*U,u*U,(y+2)*U)
                if page.get_text(clip=box).strip()!=val:
                    raise ValueError("GUIDE_PDF_TABLE: неверная привязка значения или входа в отверстие.")
        if any(text.count(s)!=1 for s in dimension_labels(r).values()):
            raise ValueError("GUIDE_PDF_DIM: не хватает рабочего размера.")
    return dict(pdf_sha256=sha256(Path(path).read_bytes()).hexdigest(),
                section_edges=edge_count, controlled_holes=4,
                lower_bound_side_land_mm=float(land), release_allowed=False)
