"""Проверка оформления одного листа: формат, рамка и выбранные графы формы 1."""
import argparse
import json
from math import hypot
from pathlib import Path

from assembly_sheet import U
from form1_mass import check_mass
from pdf_page_geometry import check_page_geometry, PageGeometryError

FORMATS = {"А0":(841,1189), "А1":(594,841), "А2":(420,594), "А3":(297,420), "А4":(210,297)}

def form1(s, *, designation, name, material, scale, page_format, revision="02", auxiliary=True, mass_display="", organization="", blank_organization=False, name_size=None, paper_mode=False):
    """Форма 1, приложение Б ГОСТ Р 2.104-2023. Подписи не подставляются."""
    x,y=s.w-190,s.h-60
    def line(x0,y0,x1,y1,w=.24):
        s.line((x+x0,y+y0),(x+x1,y+y1),.30 if paper_mode and w in (.20,.24,.27) else w)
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
    line(155,35,155,40,.30)
    text(180,3.8,"Вер.",2.35)
    if revision is not None:text(180,12,revision,3.3)
    text(120,10,designation,5.2)
    if name=="Корпус учебный с наклонными площадками":
        text(100,25.5,"Корпус учебный",3.5)
        text(100,32.5,"с наклонными площадками",3.5)
    elif name=="Блок учебный ступенчатый с раздельными полостями":
        text(100,25.5,"Блок учебный ступенчатый",3.5)
        text(100,32.5,"с раздельными полостями",3.5)
    elif name=="Диск учебный с разноуровневыми секторными окнами":
        text(100,25.5,"Диск учебный с разноуровневыми",3.1)
        text(100,32.5,"секторными окнами",3.5)
    elif name=="Пластина учебная с тремя разноформными отверстиями":
        text(100,25.5,"Пластина учебная с тремя",3.5)
        text(100,32.5,"разноформными отверстиями",3.5)
    elif name=="Блок учебный с двумя косыми сквозными окнами":
        text(100,25.5,"Блок учебный с двумя",3.5)
        text(100,32.5,"косыми сквозными окнами",3.5)
    elif name=="Пластина учебная с пирамидальным и коническим проёмами":
        text(100,24,"Пластина учебная",3.5)
        text(100,30.5,"с пирамидальным",3.5)
        text(100,37,"и коническим проёмами",3.5)
    elif name=="Пластина учебная с открытыми вырезами и наклонным дном":
        text(100,24,"Пластина учебная",3.5)
        text(100,30.5,"с открытыми вырезами",3.5)
        text(100,37,"и наклонным дном",3.5)
    elif name=="Образец учебный со сферической и эллиптической выемками":
        text(100,24,"Образец учебный",3.5)
        text(100,30.5,"со сферической и",3.5)
        text(100,37,"эллиптической выемками",3.5)
    elif name=="Образец учебный с двумя ортогональными цилиндрическими выступами":
        text(100,24,"Образец учебный",3.5)
        text(100,30.5,"с двумя ортогональными",3.1)
        text(100,37,"цилиндрическими выступами",3.1)
    elif name=="Пластина учебная с разнесёнными коническими выступами":
        text(100,24,"Пластина учебная",3.5)
        text(100,30.5,"с разнесёнными",3.5)
        text(100,37,"коническими выступами",3.5)
    elif name=="Палец выставочный с продольной прорезью и поперечной полостью":
        text(100,24,"Палец выставочный",3.5)
        text(100,30.5,"с продольной прорезью",3.5)
        text(100,37,"и поперечной полостью",3.5)
    elif name=="Переходник фланцевый с наклонным торцом, выставочный":
        text(100,24,"Переходник фланцевый",3.5)
        text(100,30.5,"с наклонным торцом,",3.5)
        text(100,37,"выставочный",3.5)
    elif name=="Шайба учебная с двухуровневым секторным разрывом":
        text(100,24,"Шайба учебная",3.5)
        text(100,30.5,"с двухуровневым",3.5)
        text(100,37,"секторным разрывом",3.5)
    elif name=="Образец профильный с двумя эллиптическими поясами":
        text(100,24,"Образец профильный",3.5)
        text(100,30.5,"с двумя эллиптическими",3.3)
        text(100,37,"поясами",3.5)
    elif name=="Переходник фланцевый учебный с тремя секторными перемычками":
        text(100,24,"Переходник фланцевый",3.5)
        text(100,30.5,"учебный с тремя",3.5)
        text(100,37,"секторными перемычками",3.3)
    elif name=="Фланец учебный с внутренней поперечной перемычкой":
        text(100,24,"Фланец учебный",3.5)
        text(100,30.5,"с внутренней поперечной",3.5)
        text(100,37,"перемычкой",3.5)
    elif name=="Корпус учебный сферический с эксцентрической эллипсоидальной полостью":
        text(100,24,"Корпус учебный сферический",3.1)
        text(100,30.5,"с эксцентрической",3.5)
        text(100,37,"эллипсоидальной полостью",3.2)
    else:
        if name_size is not None and s.c.stringWidth(name,"Drawing",name_size*U)>68*U:
            raise ValueError("TITLE_DISPLAY: название не помещается в графу 1.")
        text(100,30.5,name,4.7 if name_size is None else name_size)
    text(100,49.5,material,3.5)
    for a,t in ((142.5,"Лит."),(158.5,"Масса"),(176,"Масштаб")):text(a,18.7,t,2.45)
    text(176,30,scale,3.7)
    if mass_display:
        if s.c.stringWidth(mass_display,"Drawing",3.3*U)>15*U:
            raise ValueError("MASS_DISPLAY: надпись не помещается в графу 5.")
        text(158.5,30,mass_display,3.3)
    text(145,38.7,"Лист  1",2.5);text(170,38.7,"Листов  1",2.5)
    if blank_organization and organization:raise ValueError("ORG_DISPLAY: организация не подтверждена.")
    if organization:
        if s.c.stringWidth(organization,"Drawing",2.8*U)>48*U:
            raise ValueError("ORG_DISPLAY: организация не помещается в графу 9.")
        text(160,49.5,organization,2.8)
    text(167,58.4,"Формат "+page_format,2.4)
    if auxiliary:
        # Дополнительные графы располагаются слева от рамки.
        for start,rows in ((s.h-292,[(60,"Перв. примен."),(60,"Справ. №")]),
                           (s.h-150,[(35,"Подп. и дата"),(25,"Инв. № дубл."),(25,"Взам. инв. №"),
                                      (35,"Подп. и дата"),(25,"Инв. № подл.")])):
            top=start
            for height,title in rows:
                s.rect(8,top,20,top+height,.35)
                s.line((13,top),(13,top+height),.30 if paper_mode else .24)
                s.c.saveState();s.c.translate(*s.p(11.9,top+height/2));s.c.rotate(90)
                s.c.setFont("Drawing",2.45*U);s.c.drawCentredString(0,0,title);s.c.restoreState()
                top+=height
        # ГОСТ Р 2.104-2023, табл. 1 гр.26 и прил. Б, В.1–В.3.
        # Только графическая КД; тот же авторизованный реквизит, что в графе 2.
        if page_format!="А4" and s.w<s.h:
            s.rect(s.w-19,5,s.w-5,75,.48)
            fx,fy,angle=s.w-10.0,40,90
        else:
            s.rect(20,5,90,19,.48)
            fx,fy,angle=55,10.0,180
        if not designation or s.c.stringWidth(designation,"Drawing",5.2*U)>68*U:
            raise ValueError("FORM1_FIELD26: обозначение не помещается в графу 26.")
        s.c.saveState();s.c.translate(*s.p(fx,fy));s.c.rotate(angle)
        s.c.setFont("Drawing",5.2*U);s.c.drawCentredString(0,0,designation);s.c.restoreState()


def verify_form1(page, *, page_format, designation, name, scale, material=None, revision=None, mass_contract=None, blank_organization=False, organization=""):
    """Проверка типового рамочного листа, не состав/подписание всей КД."""
    mass = (check_mass(mass_contract, designation=designation, revision=revision)
            if mass_contract is not None else None)
    if page_format not in FORMATS:
        raise ValueError("PDF_FORMAT: формат не входит в профиль А0–А4.")
    try:check_page_geometry(page)
    except PageGeometryError as exc:raise ValueError(f"PDF_FORMAT: {exc}") from exc
    width,height=(round(page.rect.width/U,3),round(page.rect.height/U,3))
    if any(abs(a-b)>.1 for a,b in zip(sorted((width,height)),FORMATS[page_format])):
        raise ValueError(f"PDF_FORMAT: ожидался {page_format}, получено {width:g}×{height:g} мм.")
    if page_format=="А4" and width>height:
        raise ValueError("PDF_FORMAT: для чертежа на А4 с формой 1 нужна книжная ориентация.")

    segments=[]
    for path in page.get_drawings():
        for item in path["items"]:
            if item[0]=="l":
                segments.append(tuple((p.x/U,p.y/U) for p in item[1:]))
            elif item[0]=="re":
                a,b,c,d=(q/U for q in item[1])
                corners=[(a,b),(c,b),(c,d),(a,d),(a,b)]
                segments.extend(zip(corners,corners[1:]))

    def near(p,q):return hypot(p[0]-q[0],p[1]-q[1])<.06
    def has(a,b):
        return any((near(p,a) and near(q,b)) or (near(q,a) and near(p,b)) for p,q in segments)

    frame=[(20,5),(width-5,5),(width-5,height-5),(20,height-5),(20,5)]
    if not all(has(a,b) for a,b in zip(frame,frame[1:])):
        raise ValueError("PDF_FRAME: не подтверждена рамка 20 мм слева, 5 мм с остальных сторон.")
    x,y=width-190,height-60
    checks=(((0,0),(185,0)),((0,55),(185,55)),((0,0),(0,55)),((185,0),(185,55)),
            ((65,0),(65,55)),((65,15),(185,15)),((65,40),(185,40)),
            ((135,15),(135,55)),((135,35),(185,35)),((155,35),(155,40)),((167,15),(167,35)))
    if mass is not None:
        checks+=(((150,15),(150,35)),((135,20),(185,20)))
    if any(abs(a[0]-(x+155))<.06 and abs(b[0]-(x+155))<.06 and min(max(a[1],b[1]),y+55)-max(min(a[1],b[1]),y+40)>.1 for a,b in segments):
        raise ValueError("PDF_FORM1_FIELD9: лишняя вертикаль в графе 9.")
    if not all(has((x+a,y+b),(x+c,y+d)) for (a,b),(c,d) in checks):
        raise ValueError("PDF_FORM1_GRID: нарушена размерная сетка основной надписи 185×55.")

    # Извлечение слов само по себе пропускает белую маску поверх текста.
    # Читаем слова внутри каждой графы и проверяем, что их области не пусты в растре.
    import fitz
    words=page.get_text("words")
    raster=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False)
    pixels=raster.samples_mv

    for a,b in zip(frame,frame[1:]):
        visible=0
        for k in range(1,40):
            f=k/40
            xp=round(2*U*(a[0]+f*(b[0]-a[0])))
            yp=round(2*U*(a[1]+f*(b[1]-a[1])))
            pixels_near=(pixels[yp*raster.stride+xp+i] if a[0]==b[0]
                         else pixels[(yp+i)*raster.stride+xp] for i in range(-2,3))
            visible+=any(value<150 for value in pixels_near)
        if visible<38:
            raise ValueError("PDF_FRAME: линия рамки найдена в векторах, но не видна целиком.")

    def ink(word):
        a,b,c,d=(float(q) for q in word[:4])
        # Небольшой отступ от границы слова уменьшает вклад посторонних линий.
        x0,y0,x1,y1=int(2*a+.5),int(2*b+.5),int(2*c),int(2*d)
        return any(value<150 for row in range(y0,y1)
                   for value in pixels[row*raster.stride+x0:row*raster.stride+x1])

    cells=[
        ("1", (65,15,135,40),name), ("2",(65,0,175,15),designation),
        ("6",(167,20,185,35),scale), ("8",(155,35,185,40),"Листов 1"),
        ("10", (0,25,17,40), "Разраб. Пров. Т. контр."),
        ("10", (0,45,17,50), "Н. контр."),
    ]
    cells.append(("9",(135,40,185,55),organization))
    if blank_organization and mass is None: cells.append(("5",(150,20,167,35),""))
    if blank_organization and revision is None: cells.append(("35",(175,5,185,15),""))
    if material is not None: cells.append(("3",(65,40,135,55),material))
    if revision is not None: cells.append(("35",(175,5,185,15),revision))
    for field,(a,b,c,d),expected in cells:
        inside=[w for w in words if x+a<(w[0]+w[2])/2/U<x+c and y+b<(w[1]+w[3])/2/U<y+d]
        visible=" ".join(w[4] for w in inside)
        if visible!=" ".join(expected.split()) or not all(ink(w) for w in inside):
            raise ValueError(f"PDF_FORM1_FIELD: графа {field}: ожидалось «{expected}», прочитано «{visible}».")
    if mass is not None:
        # Не улавливать соседнюю сетку: берём внутреннюю площадь графы 5.
        cell=fitz.Rect(*[(x+151)*U,(y+21)*U,(x+166)*U,(y+34)*U])
        raw=page.get_text("rawdict",clip=cell)
        lines=[line for block in raw["blocks"] if block["type"]==0 for line in block["lines"]]
        chars=[ch for line in lines for span in line["spans"] for ch in span["chars"]]
        label=" ".join("".join(ch["c"] for ch in chars).split())
        if (label!=mass["display"] or len(lines)>1
            or not all(ink(ch["bbox"]) for ch in chars if not ch["c"].isspace())
            or (not label and ink(tuple(cell)))):
            raise ValueError(f'PDF_FORM1_MASS: графа 5: ожидалось «{mass["display"]}», прочитано «{label}»; проверьте видимость и единицы.')
    return {"format":page_format,"page_mm":[width,height],"frame_margins_mm":[20,5,5,5],
            "form1_mm":[185,55],"fields_checked":sorted({rec[0] for rec in cells} | ({"5"} if mass is not None else set()),key=int),
            "approval_checked":False, **({"mass":mass} if mass is not None else {})}


if __name__=="__main__":
    import fitz
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdf",type=Path)
    for field in ("format","designation","name","scale"):
        cli.add_argument("--"+field,required=True)
    cli.add_argument("--material")
    cli.add_argument("--revision")
    cli.add_argument("--mass-contract",type=Path)
    p=cli.parse_args()
    try:
        contract=json.loads(p.mass_contract.read_text(encoding="utf-8")) if p.mass_contract else None
        if p.mass_contract and not isinstance(contract,dict):
            raise ValueError("MASS_CONTEXT: ожидается JSON-объект.")
        with fitz.open(p.pdf) as doc:
            if len(doc)!=1:
                raise ValueError("PDF_FORMAT: проверка рассчитана на однолистовой чертёж.")
            result=verify_form1(doc[0],page_format=p.format,designation=p.designation,
                                name=p.name,scale=p.scale,material=p.material,revision=p.revision,
                                mass_contract=contract)
    except (OSError,ValueError) as exc:cli.exit(2,str(exc)+"\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
