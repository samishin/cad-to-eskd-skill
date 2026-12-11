"""Размерная сетка основной надписи формы 1 для учебного листа."""
from assembly_sheet import U

def form1(s, *, designation, name, material, scale, page_format, revision="02"):
    """Форма 1, приложение Б ГОСТ Р 2.104-2023. Подписи не подставляются."""
    x,y=s.w-190,s.h-60
    def line(x0,y0,x1,y1,w=.24):
        s.line((x+x0,y+y0),(x+x1,y+y1),w)
    def text(a,b,t,k=2.5):
        s.text(x+a,y+b,t,k)
    s.rect(x,y,x+185,y+55,.55)
    line(65,0,65,55,.52)
    # Таблица изменений и служебные строки. Зона (33) и поле (30) не используются.
    for i in range(1,11):
        line(0,5*i,65,5*i,.24)
    for dx in (17,40,55):
        line(dx,0,dx,55,.27)
    line(7,0,7,25)
    for a,t in ((3.5,"Изм."),(12,"Лист"),(28.5,"№ докум."),(47.5,"Подп."),(60,"Дата")):
        text(a,23.5,t,2.1 if a<9 else 2.4)
    for b,t in ((28.5,"Разраб."),(33.5,"Пров."),(38.5,"Т. контр."),(48.5,"Н. контр."),(53.5,"Утв.")):
        text(8.5,b,t,2.35)
    line(65,15,185,15,.52)
    line(65,40,185,40,.52)
    line(135,15,135,55,.52)
    line(175,0,175,15,.24)
    line(175,5,185,5,.24)
    for b in (20,35):line(135,b,185,b,.24)
    for a in (150,167):line(a,15,a,35,.30)
    for a in (140,145):line(a,20,a,35,.24)
    line(155,35,155,55,.30)
    text(180,3.8,"Вер.",2.35)
    text(180,12,revision,3.3)
    text(120,10,designation,5.2)
    text(100,30.5,name,4.7)
    text(100,49.5,material,3.5)
    for a,t in ((142.5,"Лит."),(158.5,"Масса"),(176,"Масштаб")):text(a,18.7,t,2.45)
    text(176,30,scale,3.7)
    text(145,38.7,"Лист  1",2.5);text(170,38.7,"Листов  1",2.5)
    text(170,49.5,"Учебный образец",2.8)
    text(167,58.4,"Формат "+page_format,2.4)
    # Дополнительные графы располагаются слева от рамки.
    for start,rows in ((78,[(60,"Перв. примен."),(60,"Справ. №")]),
                       (s.h-150,[(35,"Подп. и дата"),(25,"Инв. № дубл."),(25,"Взам. инв. №"),
                                  (35,"Подп. и дата"),(25,"Инв. № подл.")])):
        top=start
        for height,title in rows:
            s.rect(8,top,20,top+height,.35)
            s.line((13,top),(13,top+height),.24)
            s.c.saveState();s.c.translate(*s.p(11.9,top+height/2));s.c.rotate(90)
            s.c.setFont("Drawing",2.45*U);s.c.drawCentredString(0,0,title);s.c.restoreState()
            top+=height
    s.rect(20,5,90,19,.48)


def verify_form1(page,revision="02"):
    """Проверяется граница, сетка и набор заголовков, не факт подписания."""
    import fitz
    import math
    x,y=404,360
    seg=[]
    for path in page.get_drawings():
        for item in path["items"]:
            if item[0]=="l":
                seg.append(tuple((p.x/U,p.y/U) for p in item[1:]))
            elif item[0]=="re":
                r=item[1];a,b,c,d=(q/U for q in r)
                corners=[(a,b),(c,b),(c,d),(a,d),(a,b)]
                seg.extend(zip(corners,corners[1:]))
    def near(p,q):return math.hypot(p[0]-q[0],p[1]-q[1])<.05
    def has(a,b):
        aa,bb=((x+u,y+v) for u,v in (a,b))
        return any((near(p,aa) and near(q,bb)) or (near(q,aa) and near(p,bb)) for p,q in seg)
    checks=(((0,0),(185,0)),((0,55),(185,55)),((65,0),(65,55)),
            ((65,15),(185,15)),((65,40),(185,40)),((135,15),(135,55)))
    if not all(has(*line) for line in checks):
        raise ValueError("PDF: нарушена размерная сетка основной надписи 185×55.")
    box=fitz.Rect(*(v*U for v in (x,y,x+185,y+55)))
    visible=page.get_text(clip=box)
    texts=("Разраб.","Пров.","Т. контр.","Н. контр.","Утв.","№ докум.","Масса",
           "Масштаб","Вер.",revision,"СПУРВ.0018","Стакан подшипника","Сталь 20Х","2:1")
    if any(t not in visible for t in texts):
        raise ValueError("PDF: отсутствуют графы или данные основной надписи.")
