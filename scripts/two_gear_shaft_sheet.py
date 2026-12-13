"""Однолистовой профиль СПУРВ.0025: условное изображение и контроль венцов."""

from hashlib import sha256
from math import hypot
from pathlib import Path
from decimal import Decimal
import gzip

import fitz

from assembly_sheet import Sheet,U
from form1_layout import form1,verify_form1

NAME="Вал двухвенцовый"
X=66
Y=140
S=305
RIMS={"А":(24,38),"Б":(62,76)}
TABLE_X=(344,483,536,585)
ROWS=(("Венец",None),("Нормальный модуль mₙ, мм","2"),
      ("Число зубьев z","30"),("Угол наклона β","20°"),("Направление линии зуба",None),
      ("Исходный контур","См. ТТ, п. 1"),("Коэффициент смещения x","0"),
      ("Степень точности, ГОСТ 1643-81",None),("Число зубьев при измерении W","4"),
      ("Предельные значения W, мм",None),("Делительный диаметр d, мм","63,851"))


def unpack(archive,out,r):
    # Проверяем два хеша. Не распаковываем произвольный путь или дерево файлов.
    if sha256(archive.read_bytes()).hexdigest()!=r["step_sha256"]:
        raise ValueError("GEAR_ARCHIVE: архив не соответствует паспорту.")
    with gzip.open(archive,"rb") as f:
        raw=f.read(8*1024*1024+1)
    if len(raw)>8*1024*1024 or sha256(raw).hexdigest()!=r["native_step_sha256"]:
        raise ValueError("GEAR_ARCHIVE: STEP после распаковки не соответствует паспорту.")
    with out.open("xb") as f:
        f.write(raw)
    return out


def design(g,r):
    if (r.get("native_step_sha256")!=g["step_sha256"] or r.get("designation")!="СПУРВ.0025" or
            r.get("source")!="Авторское учебное задание" or r.get("revision")!="01"):
        raise ValueError("GEAR_PAIR: подменены модель, задание или ревизия.")
    if (r["method"]!="W" or r["accuracy"]!="8–В" or r["span_teeth"]!=4 or
            r["normal_limits_mm"]!=["21.468","21.568"]):
        raise ValueError("GEAR_CONTROL: не подтверждён заданный одиночный W, не Wₘ.")
    if g["axial"]!=[0,8,24,38,62,76,98,110] or set(g["rims"])!=set(RIMS):
        raise ValueError("GEAR_PAIR: не подтверждены осевые плоскости и венцы.")
    if set(r["deviations"])!={"8","24","62","98","110","bA","bB","d30","d32","d40","da"} or any(
        Decimal(s.replace(",", "."))<=0 for s in r["deviations"].values()
    ):
        raise ValueError("GEAR_SIZE: не все рабочие размеры имеют пределы.")
    for tag in RIMS:
        rim=g["rims"][tag]
        if (rim["hand"]!=("правое" if tag=="А" else "левое") or not rim["span"]["feasible"]
                or not (21.668 < rim["span"]["nominal_w"] < 21.669)):
            raise ValueError("GEAR_HAND: направление или W не подтверждены в этом венце.")
    return g["rims"]["А"]["span"]


def x(z):
    return X+2*z


def transverse(g,y,root=False):
    data=g["rims"]["А"]["span"]
    d=data["root_diameter" if root else "tip_diameter"]
    steps=[(0,30),(8,30),(8,40),(24,40),(24,d),(38,d),(38,40),(62,40),
           (62,d),(76,d),(76,40),(98,40),(98,32),(110,32)]
    return [(x(z),y-v) for z,v in steps]+[(x(z),y+v) for z,v in reversed(steps)]


def pitch(g,y):
    d=g["rims"]["А"]["span"]["diameter"]
    return [((x(a),y+k*d),(x(b),y+k*d)) for a,b in RIMS.values() for k in (-1,1)]


def flanks(g):
    out=[]
    for tag,(a,b) in RIMS.items():
        direction=1 if g["rims"][tag]["hand"]=="правое" else -1
        for offset in (-11,0,11):
            mid=Y+offset
            out.append((tag,(x(a)+4,mid-3.6*direction),(x(b)-4,mid+3.6*direction)))
    return out


def rows(r,g,mode):
    for i,(label,value) in enumerate(ROWS):
        values=(value,value)
        if i==0: values=("А","Б")
        if i==4:
            values=tuple(g["rims"][t]["hand"].capitalize() for t in RIMS)
            if mode=="swap_columns":values=values[::-1]
        if i==7: values=(r["accuracy"],)*2
        if i==9:
            label="Предельные значения Wₘ, мм" if mode=="wm" else label
            values=("…".join(v.replace(".",",") for v in r["normal_limits_mm"]),)*2
        yield [label,*values]


def line(s,a,b,w=.24,dash=False):
    if dash:s.c.setDash([7*U,2*U,U,2*U])
    s.line(a,b,w)
    if dash:s.c.setDash()


def tag_geometry():
    return {t:((x(a)+19,Y-49),(x(a)+9,Y-67)) for t,(a,b) in RIMS.items()}


def label_position(r):
    return {str(k):str(k)+" ±"+r["deviations"][str(k)] for k in (8,24,62,98,110)}


def hdim(s,a,b,y,sy1,sy2,value):
    q=1 if y>max(sy1,sy2) else -1
    s.line((a,sy1),(a,y+1.6*q))
    s.line((b,sy2),(b,y+1.6*q))
    s.line((a,y),(b,y))
    s.arrow(a,y,-1,0);s.arrow(b,y,1,0)
    s.text((a+b)/2,y-1.6,value,3.55)


def vdim(s,a,b,at,source,value):
    q=1 if at>source else -1
    for y in (a,b):s.line((source,y),(at+1.6*q,y))
    s.line((at,a),(at,b))
    s.arrow(at,a,0,-1);s.arrow(at,b,0,1)
    s.c.saveState();s.c.translate(*s.p(at-1.6,(a+b)/2));s.c.rotate(90)
    s.c.setFont("Drawing",3.55*U);s.c.drawCentredString(0,0,value);s.c.restoreState()


def hatch(s,polygon):
    s.c.saveState()
    s.c.clipPath(s.path(polygon),stroke=0,fill=0)
    for k in range(0,1000,3):
        s.line((k,0),(k-420,420),.21)
    s.c.restoreState()


def draw(path,g,r,mode=""):
    params=design(g,r)
    d,root=(params[k] for k in ("tip_diameter","root_diameter"))
    s=Sheet(path,594,420)
    s.c.setTitle(r["designation"]+" "+NAME)
    s.rect(20,5,589,415,.60)
    # Основной вид и условный осевой разрез: зуб не штрихуется.
    for y in (Y,S):
        outer=transverse(g,y)
        if y==S:
            hatch(s,transverse(g,y,True))
            for a,b in RIMS.values():
                for h in (S-root,S+root):
                    if mode=="hatch_to_tip" and h<S and a==24:
                        hatch(s,[(x(a),S-d),(x(b),S-d),(x(b),h),(x(a),h)])
                    s.line((x(a),h),(x(b),h),.60)
        s.poly(outer,.60)
        if y==Y:
            line(s,(X-9,y),(150,y),.22,True)
            line(s,(172,y),(x(110)+9,y),.22,True)
        else:
            line(s,(X-9,y),(x(110)+9,y),.22,True)
        for i,(a,b) in enumerate(pitch(g,y)):
            line(s,a,b,.22,not(mode=="solid_pitch" and i==0 and y==Y))
    for i,(tag,a,b) in enumerate(flanks(g)):
        if mode=="two_marks" and i==0:continue
        if mode=="wrong_slope" and tag=="А":a,b=(a[0],b[1]),(b[0],a[1])
        s.line(a,b,.22)
    links=tag_geometry()
    for tag,(p,q) in links.items():
        if mode=="wrong_leader":q=links["А" if tag=="Б" else "Б"][1]
        s.line(p,q)
        s.text(p[0],p[1]+4.2,tag,4.2)
    for at in (X-12,x(110)+12):
        s.line((at-3,Y),(at+3,Y),.85)
        s.line((at,Y-9),(at,Y))
        s.arrow(at,Y,0,1)
        s.text(at,Y-12,"В",4.2)
    s.text(182,227,"В–В",4.7)
    for l,y,end in ((8,72,30),(24,60,d),(62,48,d),(98,36,40),(110,24,32)):
        hdim(s,X,x(l),y,Y-30,Y-end,label_position(r)[str(l)])
    hdim(s,x(24),x(38),219,Y+d,Y+d,"14 ±"+r["deviations"]["bA"])
    hdim(s,x(62),x(76),219,Y+d,Y+d,"14 ±"+r["deviations"]["bB"])
    for x0,a,w,label in ((39,0,30,"d30"),(320,110,32,"d32"),(167,45,40,"d40")):
        vdim(s,Y-w,Y+w,x0,x(a),"⌀"+label[1:]+" ±"+r["deviations"][label])
    for a,b,x0 in ((24,38,44),(62,76,313)):
        z=a if x0<x(a) else b
        vdim(s,S-d,S+d,x0,x(z),"⌀67,851 ±"+r["deviations"]["da"])
    s.text(344,25,"Параметры зубчатых венцов",4.35,False)
    ys=[36+13*i for i in range(len(ROWS)+1)]
    s.rect(TABLE_X[0],ys[0],TABLE_X[-1],ys[-1],.60)
    for c in TABLE_X[1:-1]: s.line((c,ys[0]),(c,ys[-1]))
    for i,y in enumerate(ys[1:-1],1):
        s.line((TABLE_X[0],y),(TABLE_X[-1],y),.60 if i in (8,10) else .24)
    for y,vals in zip(ys,rows(r,g,mode)):
        for j,(l,u) in enumerate(zip(TABLE_X,TABLE_X[1:])):
            s.text((l+u)/2 if j else l+3,y+8.1,vals[j],3.7,center=bool(j))
    s.text(344,207,"Технические требования",4.1,False)
    notes=[
        "1. Исходный профиль: αₙ = 20°, hₐ* = 1, hꜰ* = 1,25.",
        "2. Боковые поверхности зубьев венцов А и Б: Ra "+r["tooth_ra"]+".",
        "3. Шейки ⌀30 и ⌀32: Ra "+r["shaft_ra"]+". Остальные поверхности: Ra "+r["general_ra"]+".",
        "4. Заусенцы удалить. Переходная кривая впадины в STEP условная.",
        "5. W задан для отдельного измерения, не для среднего по венцу.",
        "Учебный лист. Не для производства.",
    ]
    for i,n in enumerate(notes):s.text(344,221+9*i,n,3.6,False)
    form1(s,designation=r["designation"],name=NAME,material=r["material"],
          page_format="А2",scale="2:1",revision=r["revision"],auxiliary=False)
    s.finish()


def audit(path,g,r):
    params=design(g,r)
    with fitz.open(path) as doc:
        page,=doc
        verify_form1(page,page_format="А2",designation=r["designation"],name=NAME,
                     material=r["material"],scale="2:1",revision=r["revision"])
        pix=page.get_pixmap(matrix=fitz.Matrix(2.5,2.5),colorspace=fitz.csGRAY)
        def ink(x,y,rad=1):
            a,b=round(x*U*2.5),round(y*U*2.5)
            return any(pix.pixel(i,j)[0]<145 for i in range(a-rad,a+rad+1)
                       for j in range(b-rad,b+rad+1))
        lines=[(tuple((p.x/U,p.y/U) for p in a[1:]),(obj.get("width") or 0)/U,(obj.get("dashes") or "[] 0"))
               for obj in page.get_drawings() for a in obj["items"] if a[0]=="l"]
        def segment(p,q,width=None,dash=False):
            def same(a,b):return hypot(a[0]-b[0],a[1]-b[1])<.045
            return any((width is None or abs(w-width)<.03) and
                       dash==("[]" not in da.replace(" ","")) and
                       ((same(a,p) and same(b,q)) or (same(a,q) and same(b,p)))
                       for (a,b),w,da in lines)
        for y in (Y,S):
            for a,b in pitch(g,y):
                if not segment(a,b,.22,True):
                    raise ValueError("GEAR_PDF_PITCH: делительная образующая не штрихпунктирная.")
            outline=transverse(g,y)
            if not all(segment(a,b,.60) for a,b in zip(outline,outline[1:]+outline[:1])):
                raise ValueError("GEAR_PDF_OUTLINE: утрачен основной контур вершин.")
        for _,a,b in flanks(g):
            if not segment(a,b,.22) or not ink((a[0]+b[0])/2,(a[1]+b[1])/2):
                raise ValueError("GEAR_PDF_SLOPE: знак или три линии направления не подтверждены.")
        if not all(any(ink(x0,y0) for x0 in range(75,90)) for y0 in (S-15,S+15)):
            raise ValueError("GEAR_PDF_HATCH: материал в одной половине не заштрихован.")
        root=params["root_diameter"]
        for a,b in RIMS.values():
            for sign in (-1,1):
                y=S+root*sign
                if not segment((x(a),y),(x(b),y),.60):
                    raise ValueError("GEAR_PDF_ROOT: утрачена основная линия впадин.")
                # Между корнем и вершиной белый участок (кроме делительной).
                for v in (1,1.7,7,7.7):
                    if any(ink(u,y+v*sign) for u in range(round(x(a)+4),round(x(b)-4))):
                        raise ValueError("GEAR_PDF_HATCH: штриховка попала на нерассечённый зуб.")
        for t,(p,q) in tag_geometry().items():
            if not segment(p,q) or page.get_text(clip=fitz.Rect(*[v*U for v in
                    (p[0]-5,p[1],p[0]+5,p[1]+6)])).strip()!=t:
                raise ValueError("GEAR_PDF_LEADER: неверная привязка обозначения к венцу.")
        for i,vals in enumerate(rows(r,g,"")):
            y=36+i*13
            for (l,u),value in zip(zip(TABLE_X,TABLE_X[1:]),vals):
                box=fitz.Rect(l*U,(y+2)*U,u*U,(y+11)*U)
                if page.get_text(clip=box).strip()!=value or not any(
                   ink(x0,y0) for x0 in range(l+3,u-3) for y0 in (y+5.4,y+6.6,y+7.7)):
                    raise ValueError("GEAR_PDF_TABLE: значение исчезло или попало в чужую колонку.")
        text=page.get_text()
        expected=[*label_position(r).values(),"14 ±"+r["deviations"]["bA"],"14 ±"+r["deviations"]["bB"],
                  "⌀67,851 ±"+r["deviations"]["da"],"⌀67,851 ±"+r["deviations"]["da"],
                  *("⌀"+s[1:]+" ±"+r["deviations"][s] for s in ("d30","d32","d40"))]
        if any(text.count(s)!=expected.count(s) for s in set(expected)):
            raise ValueError("GEAR_PDF_DIM: пропущен рабочий размер или предел.")
    return {"pdf_sha256":sha256(Path(path).read_bytes()).hexdigest(),"rims":2,
            "slope_lines":6,"axis_dimensions":7,"control":"W","release_allowed":False}
