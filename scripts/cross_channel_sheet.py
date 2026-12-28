"""Один А2 с двумя раздельными сечениями учебных каналов."""
from hashlib import sha256
from pathlib import Path
from decimal import Decimal as D

import fitz
from assembly_sheet import Sheet, U
from form1_layout import form1, verify_form1
from early_auxiliary_contract import verify as verify_selected_auxiliary, verify_dimension_move
from early_roughness import EarlyStyle,draw_basic
# No local graphic sign in this profile. Base sign height selected from actual dimension glyphs; base stroke half S=.6.
RA44=EarlyStyle(2.8,5.6,.30,22,3.8,.9)

W, H, S = 594, 420, 5
NAME = "Гидроблок учебный"
COLS = (270, 289, 339, 382, 425, 468, 514, 575)
ROWS = (291, 301, 311, 321)
HEAD = ("Канал", "X от торца", "Y от грани", "Z от низа", "Диаметр", "Глубина", "Связь")
SIZE = {"X": [40, .1], "Y": [32, .1], "Z": [20, .05]}
PORTS = ("Г1", "Г2", "В1", "В2")


def number(x):
    return f"{x:g}".replace(".", ",")


def label(p):
    return " ± ".join(map(number, p))


def validate(r, cad):
    expected = {"designation": "СПУРВ.0044", "revision": "01", "name": NAME,
                "source": "Авторское учебное задание", "size_mm_tol": SIZE,
                "material": "Сталь 45 ГОСТ 1050-2013", "bore_mm_tol": [4, .02],
                "pairs": [["Г1","В1"]], "bottoms": "flat", "roughness_general_um": 6.3,
                "edge_break_external_max_mm": .1}
    if (r.get("manufacturing_release_allowed") is not False or
        any(r.get(k)!=v for k,v in expected.items()) or
        r.get("step_sha256")!=cad["step_sha256"] or r["pairs"]!=cad["pairs"]):
        raise ValueError("HYDRO_REQUIREMENTS: паспорт и геометрия учебного комплекта не согласованы.")
    expected_ports = [
        {"id":name,"from":"X0","axis":"X","Y":[y,.05],"Z":[10,.05],"depth":[30,.1]}
        if name.startswith("Г") else
        {"id":name,"from":"Z20","axis":"Z","X":[20,.05],"Y":[y,.05],"depth":[depth,.05]}
        for name,y,depth in zip(PORTS,(8,24,8,24),(None,None,8.2,7.8))]
    if r.get("ports")!=expected_ports:
        raise ValueError("HYDRO_PORT_REQUIREMENTS: не подтверждены координаты, глубины или торцы.")
    # Консервативная граница по Z. Дополнительно канал В имеет достаточный охват по X,Y
    # для пересечения на оси Г1; не присваиваем этому зазору смысл расхода.
    budget=D(".05")+D(".05")+D(".05")+D(".02")/2
    stack_margins=[D(".2")-budget]*2
    ymax=D(".05")*2
    xmin=D("20")-D(".05")-(D("4")+D(".02"))/2
    xmax=D("20")+D(".05")+(D("4")+D(".02"))/2
    if min(stack_margins)<=0 or (D("4")-D(".02"))/2<=ymax or xmin<=0 or xmax>=D("29.9"):
        raise ValueError("HYDRO_STACK: на предельных размерах соединение не подтверждено.")
    return [float(v) for v in stack_margins]


def table_data(r):
    mate = {a:b for x,y in r["pairs"] for a,b in ((x,y),(y,x))}
    return [(v["id"],*(label(v[c]) if c in v else "—" for c in ("X","Y","Z")),
             "⌀"+label(r["bore_mm_tol"]), label(v["depth"]), mate.get(v["id"],"Нет"))
            for v in r["ports"]]


def chain(s,a,b):
    s.c.setDash([5*U,1.3*U,1*U,1.3*U]);s.line(a,b,.2);s.c.setDash()


def width_dim(s,a,b,y,sy,text):
    for x in (a,b):s.line((x,sy),(x,y-2 if y<sy else y+2))
    s.line((a,y),(b,y));s.arrow(a,y,-1,0);s.arrow(b,y,1,0)
    s.text((a+b)/2,y-1.6,text,3.8)


def height_dim(s,a,b,x,sx,text):
    for y in (a,b):s.line((sx,y),(x-2,y))
    s.line((x,a),(x,b));s.arrow(x,a,0,-1);s.arrow(x,b,0,1)
    s.c.saveState();s.c.translate(*s.p(x-2,(a+b)/2));s.c.rotate(90)
    s.c.setFont("Drawing",3.8*U);s.c.drawCentredString(0,0,text);s.c.restoreState()


def mark(s,x,y,t):
    s.line((x,y-3),(x,y+3),.85)
    s.line((x+10,y),(x,y),.30);s.arrow(x,y,-1,0)
    s.text(x+13,y-2,t,7.68)


def port_mark(s,x,y,t,shift):
    s.c.setLineWidth(.6*U);s.c.circle(*s.p(x,y),2*S*U)
    chain(s,(x-13,y),(x+13,y));chain(s,(x,y-13),(x,y+13))
    tip=(x+7.071,y-7.071); bend=(x+18,y-18+shift)
    s.line(tip,bend);s.line(bend,(bend[0]+15,bend[1]))
    s.text(bend[0]+8,bend[1]-1.5,t,4)


def section_lines(depth):
    """Контуры в плоскости конкретной пары. Координаты X,Z, без штриховки."""
    vz=20-depth
    shell=[(0,0,40,0),(40,0,40,20),(40,20,22,20),(18,20,0,20),
           (0,20,0,12),(0,8,0,0),(0,8,30,8),(30,8,30,12)]
    if vz<12:
        return shell+[(0,12,18,12),(18,12,18,20),(22,20,22,12),(22,12,30,12)]
    return shell+[(0,12,30,12),(18,20,18,vz),(18,vz,22,vz),(22,vz,22,20)]


def hatch_intervals(k, depth):
    # Диагональ z=x+k. Пересечение c габаритом минус интервалы обеих пустот.
    lo,hi=max(0,-k),min(40,20-k)
    if lo>=hi:return []
    chunks=[(lo,hi)]
    for x1,x2,z1,z2 in ((0,30,8,12),(18,22,20-depth,20)):
        a,b=max(x1,z1-k),min(x2,z2-k)
        if b<=a:continue
        nxt=[]
        for u,v in chunks:
            if b<=u or a>=v:nxt.append((u,v))
            else:
                if u<a:nxt.append((u,a))
                if b<v:nxt.append((b,v))
        chunks=nxt
    return chunks


def plot_section(s,x0,y0,depth,title):
    p=lambda x,z:(x0+x*S,y0+(20-z)*S)
    for i in range(-39,21):
        for x1,x2 in hatch_intervals(i,depth):
            s.line(p(x1,x1+i),p(x2,x2+i),.2)
    for a,b,c,d in section_lines(depth): s.line(p(a,b),p(c,d),.60)
    chain(s,p(-.8,10),p(30.8,10));chain(s,p(20,20.8),p(20,20-depth-.8))
    s.text(x0+100,y0-14,title,7.68)


def draw(path,cad,r,mode=""):
    validate(r,cad)
    s=Sheet(path,W,H);s.c.setTitle(r["designation"]+" "+NAME)
    s.rect(20,5,589,415,.6)
    # Главный вид от X=0; Y+ идёт влево. Сверху — под главным видом.
    s.rect(75,29,235,129,.60)
    for x,t in ((195,"Г1"),(115,"Г2")):port_mark(s,x,79,t,0)
    width_dim(s,75,235,20 if mode=="old_layout" else 141,29 if mode=="old_layout" else 129,label(SIZE["Y"]))
    height_dim(s,29,129,57,75,label(SIZE["Z"]))
    s.rect(75,160,235,360,.60)
    for x,t,section in ((195,"В1","А"),(115,"В2","Б")):
        port_mark(s,x,260,t,4)
        for y in (150,370):mark(s,x,y,section)
    height_dim(s,160,360,57,75,label(SIZE["X"]))
    depths=[h["depth"][0] for h in r["ports"][2:]]
    if mode=="swap_sections":depths.reverse()
    plot_section(s,340,43,depths[0],"А–А")
    plot_section(s,340,170,depths[1],"Б–Б")
    if mode!="missing_rough":
        # All surfaces have the same author requirement; no exception bracket.
        draw_basic(s,(548,27),RA44,value="Ra "+number(r["roughness_general_um"]),scale=1.5)
    s.text(274,273,"Координаты и связи каналов",4,False)
    for x in COLS:s.line((x,276),(x,324),.28)
    for y in (276,284,294,304,314,324):s.line((COLS[0],y),(COLS[-1],y),.28)
    for a,b,t in zip(COLS,COLS[1:],HEAD):s.text((a+b)/2,282,t,3.5)
    data=list(table_data(r))
    if mode=="swap_table":
        a,b=data[2],data[3]
        data[2]=a[:5]+(b[5],)+a[6:];data[3]=b[:5]+(a[5],)+b[6:]
    for y,row in zip(ROWS,data):
        for a,b,t in zip(COLS,COLS[1:],row):s.text((a+b)/2,y,t,3.7)
    if mode!="missing_bottom":
        s.text(408,333,"1. Глубины Г — от входного торца, В — от верхней плоскости. Дно плоское.",3.35,False)
    s.text(408,340,"2. Отсчёт X и Z — от входного торца и низа; Y — от правой грани вида.",3.35,False)
    s.text(408,347,"3. Притупить наружные кромки до 0,1 мм. Заусенцы в каналах не допускаются.",3.35,False)
    s.text(408,354,"4. Учебный чертёж. Для изготовления не применять.",3.35,False)
    form1(s,designation=r["designation"],name=NAME,material=r["material"],scale="5:1",
          page_format="А2",revision=r["revision"],auxiliary=(mode!="auxiliary_missing"))
    s.finish()


def audit(path,cad,r):
    margins=validate(r,cad)
    def cell(page,x0,y0,x1,y1):
        clip=fitz.Rect(x0*U,y0*U,x1*U,y1*U)
        return " ".join(page.get_textbox(clip).split())
    with fitz.open(path) as doc:
        page,=doc
        verify_form1(page,page_format="А2",designation=r["designation"],name=NAME,
                     material=r["material"],scale="5:1",revision=r["revision"])
        verify_selected_auxiliary(page,r["designation"]);verify_dimension_move(page,r["designation"])
        for y,row in zip(ROWS,table_data(r)):
            for a,b,t in zip(COLS,COLS[1:],row):
                if cell(page,a,y-6,b,y+2)!=t:
                    raise ValueError("HYDRO_PDF_TABLE: значение не привязано к исходной строке.")
        if "Дно плоское." not in cell(page,272,326,588,335):
            raise ValueError("HYDRO_PDF_REQUIREMENTS: потеряно указание поверхности или дна.")
        from pdf_roughness_0044 import check_rough
        check_rough(page)
        for t,box in (("А–А",(423,19,460,36)),("Б–Б",(423,146,460,162)),
                      ("Г1",(210,48,230,63)),("Г2",(130,48,150,63)),
                      ("В1",(210,233,230,249)),("В2",(130,233,150,249))):
            if cell(page,*box)!=t: raise ValueError("HYDRO_PDF_ADDRESS: потеряна метка "+t)
        lines=set()
        for d in page.get_drawings():
            if abs((d["width"] or 0)/U-.6)>.02:continue
            for op,*pts in d["items"]:
                if op=="l":
                    lines.add(tuple(sorted((round(p.x/U,2),round(p.y/U,2)) for p in pts)))
        # Адресные векторные инварианты, не слепое сравнение текстового слоя:
        # в A нет дна поперёк горловины, в Б есть и оно на 1 мм выше свода Г2 на листе.
        wanted=[((430,83),(430,43)),((450,43),(450,83)),((340,83),(430,83)),
                ((430,209),(450,209)),((340,210),(490,210))]
        forbidden=[((430,84),(450,84)),((340,83),(490,83)),((430,210),(430,170))]
        canon=lambda a:tuple(sorted(a))
        if not all(canon(v) in lines for v in wanted) or any(canon(v) in lines for v in forbidden):
            raise ValueError("HYDRO_PDF_SECTION: неверная связность или адрес изображения.")
        text=page.get_text()
        if any(label(v) not in text for v in SIZE.values()):
            raise ValueError("HYDRO_PDF_SIZE: нет габаритных размеров.")
    return {"pdf_sha256":sha256(Path(path).read_bytes()).hexdigest(),"one_sheet":True,
            "margin_mm":margins,"verified_cells":28,"pairs":r["pairs"]}
