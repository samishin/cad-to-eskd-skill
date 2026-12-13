"""Однолистовой СБ А2 и отдельная спецификация учебной расточки."""

from hashlib import sha256
from math import hypot

import fitz

from assembly_sheet import Sheet, U
from form1_layout import form1, verify_form1

Y_AXIS = 106
TOP0, TOP1 = 215, 375
TOP_AXIS = 295
THIN, MAIN = .25, .6
LEFT, RIGHT = (81, 105), (285, 309)
WALLS = [((a, y), (b, y)) for a, b in (LEFT, RIGHT) for y in (76, 136)]
SOLE = ((45, 190), (345, 190))
NAME = "Опора расточенная"
BNAME = "Опора сварная"
SPEC_COLS = (20, 26, 32, 40, 110, 173, 183, 205)


def check_requirements(r):
    a = r["assembly"]
    if (r["designation"] + " СБ" != a["drawing_designation"]
            or a["revision"] != "01" or a["blank_kind"] != "assembly_unit"
            or a["stages"] != ["as_welded_with_pilots", "finish_bored_without_added_parts"]
            or a["common_frame_verified"] is not True
            or r["bore"] != {"diameter_mm": 30, "upper_deviation_mm": .021,
                             "fit": "H7", "ra_um": 1.6, "qty": 2, "height_mm": 42,
                             "offset_mm": 40, "height_and_offset_tolerance_mm": .10}
            or r["name"] != NAME or r["blank_name"] != BNAME):
        raise ValueError("Требования не совпадают с поддерживаемым учебным листом.")


def cut_hatch(s, x0, y0, x1, y1, step=4):
    # Область замкнута проверенными границами сечения; линии не маскируют контур.
    h = y1 - y0
    for i in range(-h + (h-x0-y1)%step, x1 - x0 + 1, step):
        d0 = max(0, -i)
        d1 = min(h, x1 - x0 - i)
        if d1 > d0:
            s.line((x0+i+d0, y1-d0), (x0+i+d1, y1-d1), .15)


def dash(s, a, b):
    s.c.setDash([7*U, 1.4*U, 1.3*U, 1.4*U])
    s.line(a, b, .20)
    s.c.setDash()


def vertical(s, x, upper, lower, label):
    s.line((x, upper), (x, lower), .23)
    s.arrow(x, upper, 0, -1)
    s.arrow(x, lower, 0, 1)
    s.c.saveState()
    s.c.translate(*s.p(x-1.6, (upper+lower)/2))
    s.c.rotate(90)
    s.c.setFont("Drawing", 3.9*U)
    s.c.drawCentredString(0, 0, label)
    s.c.restoreState()


def rough(s, x, y):
    # Знак при обязательном удалении материала, вершина на чистовой стенке.
    for a, b in rough_segments(x, y):
        s.line(a, b, .29)
    s.text(x+7, y-8.8, "Ra 1,6", 3.6, False)


def rough_segments(x, y):
    return [((x-2.6, y-4.4), (x, y)), ((x, y), (x+4.4, y-8)),
            ((x+1.3, y-8), (x+18, y-8))]


def draw(path, r, defect=""):
    check_requirements(r)
    s = Sheet(path, 594, 420)
    s.c.setTitle(r["assembly"]["drawing_designation"] + " • " + NAME)
    s.rect(20, 5, 589, 415, .5)
    # Главный разрез через номинальную общую ось. Старые границы — тонкие.
    cut_hatch(s, 45, 166, 345, 190)
    for a, b in (LEFT, RIGHT):
        cut_hatch(s, a, 50, b, 76)
        cut_hatch(s, a, 136, b, 166)
        s.line((a,50),(b,50),THIN)
        for x in (a, b):
            s.line((x,50),(x,76),THIN)
            s.line((x,136),(x,166),THIN)
    # Верх подошвы на разрезе не пересекает условно слитное тело опоры.
    for a, b in ((45,81), (105,285), (309,345)):
        s.line((a,166),(b,166),THIN)
    for x in (45, 345):
        s.line((x,166),(x,190),THIN)
    s.line(*SOLE, MAIN if defect == "old-thick" else THIN)
    for i, (a, b) in enumerate(WALLS):
        s.line(a, b, THIN if defect=="new-thin" and i==2 else MAIN)
    dash(s,(69,Y_AXIS),(320,Y_AXIS))
    s.text(195,35,"А–А",5)
    for y in (76,136):
        s.line((309,y),(333,y),.22)
    vertical(s,329,76,136,"2 отв. ⌀30 H7")
    for p in [((345,190),(379,190)), ((335,106),(379,106))]:
        s.line(*p,.20)
    vertical(s,375,106,190,"42 ±0,10")
    rough(s, 92, 136)
    rough(s, 297, 135 if defect=="rough-shift" else 136)
    # Единая позиция исходной сборки; заготовку не раскрываем до деталей.
    s.line((342,178),(355,170),.23)
    s.line((355,170),(366,170),.23)
    s.c.circle(*s.p(342,178),.65*U,stroke=0,fill=1)
    s.text(360,168,"1",4)

    # Вид слева размещён справа от А–А в проекционной связи.
    s.rect(415,166,575,190,THIN)
    for a,b in (((447,166),(447,50)),((447,50),(543,50)),((543,50),(543,166))):
        s.line(a,b,THIN)
    s.c.setLineWidth(MAIN*U)
    s.c.circle(*s.p(495,106),30*U,stroke=1,fill=0)
    dash(s,(455,106),(535,106))
    dash(s,(495,66),(495,146))
    s.text(495,205,"Вид слева",3.9)

    # Вид сверху в проекционной связи; сплошной контур верхов проушин.
    s.rect(45,TOP0,345,TOP1,THIN)
    for a,b in (LEFT,RIGHT):
        s.rect(a,247,b,343,THIN)
    for xp in (36,354):
        s.line((xp-3,TOP_AXIS),(xp+3,TOP_AXIS),.78)
        s.line((xp,TOP_AXIS+9),(xp,TOP_AXIS),.35)
        s.arrow(xp,TOP_AXIS,0,-1)
        s.text(xp,TOP_AXIS+16,"А",4.4)
    dash(s,(45,TOP_AXIS),(345,TOP_AXIS))
    for y in (TOP_AXIS,TOP1):
        s.line((345,y),(380,y),.22)
    vertical(s,375,TOP_AXIS,TOP1,"40 ±0,10")
    s.text(195,388,"Вид сверху",3.9)

    lines = [
        "1. Расточить оба отверстия по общей оси за один установ.",
        "2. Размер 42 — от нижней плоскости основания.",
        "3. Размер 40 — от продольной боковой плоскости,",
        "    указанной на виде сверху.",
        "4. На крайних торцах двух проушин разность координат",
        "    оси не более 0,05 мм отдельно по высоте и ширине.",
        "5. Предельные размеры обоих отверстий:",
        "    30,000…30,021 мм.",
        "6. Имеющиеся пилотные отверстия повторно не сверлить.",
    ]
    s.text(408,235,"Технические требования",4.5,False)
    for i,t in enumerate(lines):
        s.text(408,248+i*8,t,3.55,False)
    s.text(408,340,"Учебный образец. Не для производства.",3.5,False)
    form1(s,designation=r["assembly"]["drawing_designation"],name=NAME,
          material="",scale="2:1",page_format="А2",revision=r["assembly"]["revision"],auxiliary=False)
    s.finish()


def spec(path, r, defect=""):
    check_requirements(r)
    a = r["assembly"]
    s = Sheet(path,210,297)
    s.c.setTitle(r["designation"]+" • Спецификация")
    s.rect(20,5,205,292,.50)
    for x in SPEC_COLS[1:-1]:
        s.line((x,5),(x,252),.25)
    levels = [20]+list(range(28,253,8))
    # Нижний остаток таблицы доводится формой 2.
    for y in levels:
        s.line((20,y),(205,y),.23 if y>20 else .45)
    for x,t in ((23,"Ф-т"),(29,"Зона"),(36,"Поз."),(75,"Обозначение"),
                (141.5,"Наименование"),(178,"Кол."),(194,"Примечание")):
        s.text(x,14,t,2.4 if x in (23,29,36) else 3.2)
    s.text(112,33.6,"Документация",3.4,False)
    s.line((112,34.4),(137,34.4),.23)
    s.text(23,41.6,"А2",2.8)
    s.text(42,41.6,a["drawing_designation"],3.3,False)
    s.text(112,41.6,"Сборочный чертёж",3.3,False)
    s.text(112,57.6,"Сборочные единицы",3.4,False)
    s.line((112,58.4),(149,58.4),.23)
    if defect == "split":
        s.text(42,65.6,a["blank_designation"],3.3,False)
        s.text(112,65.6,BNAME,3.3,False)
        s.text(36,65.6,"1",3.3)
        s.text(178,65.6,"1",3.3)
        s.text(36,73.6,"2",3.3)
        s.text(42,73.6,a["blank_designation"]+".1",3.3,False)
        s.text(112,73.6,"Проушина",3.3,False)
        s.text(178,73.6,"2",3.3)
    else:
        s.text(36,65.6,"1",3.3)
        s.text(42,65.6,a["blank_designation"],3.3,False)
        s.text(112,65.6,BNAME,3.3,False)
        s.text(178,65.6,"1",3.3)
    # Основная надпись формы 2, 185×40. Служебные поля не выдумываем.
    s.rect(20,252,205,292,.52)
    s.line((85,252),(85,292),.47)
    for x in (37,60,75):
        s.line((x,252),(x,292),.24)
    s.line((27,252),(27,267),.24)
    for y in range(257,292,5):
        s.line((20,y),(85,y),.25)
    for x,t in ((23.5,"Изм."),(32,"Лист"),(48.5,"№ докум."),(67.5,"Подп."),(80,"Дата")):
        s.text(x,265.8,t,2.35)
    for i,t in enumerate(("Разраб.","Пров.","Т. контр.","Н. контр.","Утв.")):
        s.text(28.5,270.7+i*5,t,2.4,False)
    s.line((85,262),(205,262),.43)
    s.line((155,262),(155,292),.43)
    s.line((155,277),(205,277),.43)
    s.line((155,267),(205,267),.23)
    for x in (170,185):
        s.line((x,262),(x,277),.30)
    for x,t in ((162.5,"Лит."),(177.5,"Лист"),(195,"Листов")):
        s.text(x,265.7,t,2.4)
    s.text(177.5,273.5,"1",3.4)
    s.text(195,273.5,"1",3.4)
    s.text(145,259,r["designation"],4.6)
    s.text(120,277,NAME,3.6)
    s.text(180,286,"Учебный образец",3.0)
    s.finish()


def audit(drawing, specification, r):
    check_requirements(r)

    def black(page, x, y, width, height):
        rect = fitz.Rect(x*U,y*U,(x+width)*U,(y+height)*U)
        raster = page.get_pixmap(matrix=fitz.Matrix(4,4),clip=rect,colorspace=fitz.csGRAY)
        return sum(k < 100 for k in raster.samples)

    def box(page, coords, expected):
        rect = fitz.Rect(*(v*U for v in coords))
        words = page.get_text("words",clip=rect)
        actual = " ".join(w[4] for w in words)
        if actual != expected or not all(black(page,w[0]/U,w[1]/U,(w[2]-w[0])/U,(w[3]-w[1])/U) for w in words):
            raise ValueError("Не подтверждена надпись в своей зоне: "+expected)

    def line(page, a, b, width, solid=True):
        def distance(q, p):
            return hypot(q.x/U-p[0], q.y/U-p[1])
        for path in page.get_drawings():
            if abs((path["width"] or 0)/U-width)>.025 or (solid and not path["dashes"].startswith("[]")):
                continue
            if path["color"] is None or max(path["color"]) > .1:
                continue
            for typ,q,z,*_ in (i for i in path["items"] if i[0]=="l"):
                if min(max(distance(q,a),distance(z,b)),max(distance(q,b),distance(z,a)))<.04:
                    for k in (.2,.5,.8):
                        x,y=(a[j]+k*(b[j]-a[j]) for j in (0,1))
                        if not black(page,x-.25,y-.25,.50,.50):
                            raise ValueError("Линия есть в PDF, но закрыта.")
                    return
        raise ValueError(f"Не совпала линия {a}–{b} толщиной {width} мм.")

    with fitz.open(drawing) as pdf, fitz.open(specification) as bom:
        if len(pdf)!=1 or len(bom)!=1:
            raise ValueError("Ожидаются СБ А2 и отдельная однолистовая спецификация.")
        page,p=pdf[0],bom[0]
        verify_form1(page,page_format="А2",designation=r["assembly"]["drawing_designation"],
                     name=NAME,scale="2:1",material="",revision=r["assembly"]["revision"])
        for a,b in WALLS:
            line(page,a,b,MAIN)
        line(page,*SOLE,THIN)
        for a,b in (LEFT,RIGHT):
            for x in (a,b):
                for j,k in ((50,76),(136,166)):
                    line(page,(x,j),(x,k),THIN)
        line(page,(69,106),(320,106),.20,solid=False)
        line(page,(45,295),(345,295),.20,solid=False)
        for x in (92,297):
            for a,b in rough_segments(x,136):
                line(page,a,b,.29)
            box(page,(x+6,121,x+26,128.35),"Ra 1,6")
        box(page,(181,28,209,38),"А–А")
        box(page,(477,198,515,208),"Вид слева")
        circles=[d for d in page.get_drawings() if len(d["items"])==4
                 and all(i[0]=="c" for i in d["items"])
                 and abs((d["width"] or 0)/U-MAIN)<.025
                 and max(abs(k/U-v) for k,v in zip(d["rect"],(465,76,525,136)))<.04]
        if len(circles)!=1 or any(not black(page,x-.25,y-.25,.5,.5) for x,y in
                                  ((495,76),(495,136),(465,106),(525,106))):
            raise ValueError("Не подтверждён видимый чистовой круг на виде слева.")
        box(page,(352,163,368,170),"1")
        box(page,(320,77,328.9,135),"2 отв. ⌀30 H7")
        box(page,(366,128,374.8,161),"42 ±0,10")
        box(page,(366,313,374.8,357),"40 ±0,10")
        box(page,(406,292,585,307),"5. Предельные размеры обоих отверстий: 30,000…30,021 мм.")
        if p.rotation or abs(p.rect.width/U-210)>.1 or abs(p.rect.height/U-297)>.1:
            raise ValueError("Неверный формат спецификации.")
        if any(abs(a-b)>.1 for a,b in zip(p.mediabox,p.cropbox)):
            raise ValueError("Обрезана спецификация.")
        box(p,(42,36,108,44),r["assembly"]["drawing_designation"])
        box(p,(111,51,172,60),"Сборочные единицы")
        box(p,(32.5,60,39.5,68),"1")
        box(p,(41,60,109,68),r["assembly"]["blank_designation"])
        box(p,(111,60,171,68),BNAME)
        box(p,(173.5,60,182.5,68),"1")
        if p.get_textbox(fitz.Rect(*(v*U for v in (21,70,204,251)))).strip():
            raise ValueError("В спецификации появились дополнительные записи.")
        box(p,(86,252,203,262),r["designation"])
    return {"pdf_sha256":sha256(drawing.read_bytes()).hexdigest(),
            "specification_sha256":sha256(specification.read_bytes()).hexdigest(),
            "verified_bore_walls":4,"verified_roughness_targets":2}
