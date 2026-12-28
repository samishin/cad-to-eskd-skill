"""Один диагностический A3 с реальными проекциями STEP и сечением материала."""
import argparse, json, math
import os
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def make(g,r,source,dst,fonts):
    if g["source_sha256"]!=r["step_sha256"] or r["pdf_sha256"]!=source["pdf_sha256"] or r["release_allowed"] is not False:
        raise ValueError("Разные копии геометрии и сверки.")
    pdfmetrics.registerFont(TTFont("D",str(fonts/"DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("B",str(fonts/"DejaVuSans-Bold.ttf")))
    c=canvas.Canvas(str(dst),pagesize=(420*mm,297*mm),invariant=True)
    c.setTitle("СПУРВ v20 | PP-MP0114 | лист сверки")
    c.setAuthor("СПУРВ — переразметка; исходник Aleph Objects, Inc.")
    K=colors.HexColor("#142339")
    D=colors.HexColor("#415771")
    V=colors.HexColor("#174F7E")
    R=colors.HexColor("#882A21")
    light=colors.HexColor("#CBD7E4")
    def t(x,y,s,size=3.0,b=False,col=K):
        c.setFont("B" if b else "D",size*mm);c.setFillColor(col);c.drawString(x*mm,y*mm,s)
    def line(x1,y1,x2,y2,w=.24,col=K):
        c.setStrokeColor(col);c.setLineWidth(w*mm);c.line(x1*mm,y1*mm,x2*mm,y2*mm)
    def shape(paths,x,y,k=4,reverse=False,closed=False):
        p=c.beginPath()
        for seq in paths:
            seq=seq[::-1] if reverse else seq
            p.moveTo((x+k*seq[0][0])*mm,(y+k*seq[0][1])*mm)
            for a,b in seq[1:]: p.lineTo((x+k*a)*mm,(y+k*b)*mm)
            if closed:p.close()
        return p
    def arrow(tip,back,col=V):
        x,y=tip;u,v=back;h=math.hypot(u-x,v-y)
        u,v=(u-x)/h,(v-y)/h
        p=c.beginPath();p.moveTo(x*mm,y*mm);p.lineTo((x+3*u+.65*v)*mm,(y+3*v-.65*u)*mm);p.lineTo((x+3*u-.65*v)*mm,(y+3*v+.65*u)*mm);p.close()
        c.setFillColor(col);c.drawPath(p,stroke=0,fill=1)
    def dimx(x1,x2,y,at,s):
        for x in (x1,x2):line(x,at,x,y+(-1 if y<at else 1),.18,V)
        line(x1,y,x2,y,.19,V);arrow((x1,y),(x2,y));arrow((x2,y),(x1,y))
        t((x1+x2)/2-4,y+1.3,s,3,True,V)
    def dimy(y1,y2,x,at,s):
        for y in (y1,y2):line(at,y,x+(-1 if x<at else 1),y,.18,V)
        line(x,y1,x,y2,.19,V);arrow((x,y1),(x,y2));arrow((x,y2),(x,y1))
        c.saveState();c.translate((x-1.6)*mm,((y1+y2)/2-5)*mm);c.rotate(90);t(0,0,s,3,True,V);c.restoreState()
    def tag(x,y,tx,ty,letter):
        line(tx,ty,x,y,.20,V);arrow((x,y),(tx,ty))
        c.setFillColor(colors.white);c.circle(tx*mm,ty*mm,2.7*mm,stroke=0,fill=1)
        c.setStrokeColor(V);c.setLineWidth(.3*mm);c.circle(tx*mm,ty*mm,2.55*mm,stroke=1,fill=0)
        t(tx-1.15,ty-1.10,letter,2.8,True,V)
    def fmt(x):return str(x).replace(".",",")
    def bounds_band(y,h,color):
        c.setFillColor(colors.HexColor(color));c.roundRect(16*mm,y*mm,388*mm,h*mm,2*mm,stroke=0,fill=1)
    c.setStrokeColor(K);c.setLineWidth(.44*mm);c.rect(12*mm,7*mm,400*mm,283*mm,fill=0)
    t(19,280,"СПУРВ  /  ВНЕШНЯЯ СВЕРКА 20",3.1,True,V)
    t(19,270,"Блок нагревателя PP-MP0114",6.4,True)
    t(249,272,"Рабочий источник: Aleph Objects · Rev. A",3.55,True)
    t(249,265,"Формат А3 · проекции и сечение 4:1 · 1/1",3.2,False,D)
    bounds_band(249,9,"#FCEFEB")
    t(20,252,"СВЕРОЧНЫЙ ЛИСТ. НЕ ДЛЯ ПРОИЗВОДСТВА.",3.4,True,R)
    t(263,252,"Числовое согласие: "+str(r["count_agree"])+"/"+str(len(r["numeric_checks"])),3.3,True)
    for name,x,y,label in (("right",33,164,"Вид справа"),("front",135,164,"Главный вид"),("top",135,67,"Вид сверху")):
        c.setStrokeColor(K);c.setLineWidth(.33*mm)
        c.drawPath(shape(g["views_mm"][name],x,y))
        t(x,y+73 if name!="top" else y-14,label,3.2,True)
    # Сечение только материалом модели. Заливка идёт по even-odd, не по прямоугольнику.
    sx,sy=33,67
    sec=shape(g["section_yz_mm"],sx,sy,closed=True)
    c.saveState();c.clipPath(sec,stroke=0,fill=0,fillMode=0)
    for k in range(-65,75,3):
        line(sx+k,sy-2,sx+k+73,sy+71,.17,D)
    c.restoreState()
    c.setStrokeColor(K);c.setLineWidth(.34*mm);c.drawPath(sec)
    t(sx,53,"А–А · материал в плоскости разреза",3.0,True)
    # Показана направленная выносная проекция сечения; координата X не назначена базой.
    cut=135+4*g["section_axis_x_mm"]
    c.saveState();c.setDash([4*mm,1.3*mm,.7*mm,1.3*mm],0)
    line(cut,63,cut,135,.20,D);c.restoreState()
    for yy,ty in ((64,61),(134,136)):
        line(cut,yy,cut+7,yy,.29,V)
        arrow((cut,yy),(cut+7,yy))
        t(cut+8,ty,"А",2.9,True,V)
    rows=r["numeric_checks"]
    src=lambda k:fmt(rows[k]["source"])
    dimx(135,207,153,164,src("width"))
    dimy(164,232,218,207,src("height"))
    dimx(33,97,153,164,src("depth"))
    tag(135+20,67+32,177,106,"1")
    tag(135+40,164+52,187,226,"2")
    tag(135+48,164+20,199,192,"3")
    tag(33+32,164+20,76,192,"4")
    incl=g["inclined"]
    axis_y=incl["center"][1] + (10-incl["center"][2])*incl["axis"][1]/incl["axis"][2]
    wall_y=axis_y+incl["radius"]/abs(incl["axis"][2])
    tag(33+4*wall_y,67+4*10,60,117,"5")
    line(242,42,242,242,.23,light)
    t(249,237,"Привязки с исходного рабочего листа",4.1,True)
    left=249
    rows=[
      ("1  Вертикальный канал", "X "+src("vertical_x")+"; Y "+src("vertical_y")+" · M6×1,0 насквозь¹"),
      ("2  Верхний канал", "X "+src("upper_x")+"; Z "+src("upper_z")+" · M3×0,5 насквозь¹"),
      ("3  Нижний канал", "X "+src("lower_x")+"; Z "+src("lower_z")+" · Ø"+src("lower_d")+" насквозь"),
      ("4  Боковой канал", "Y "+src("side_y")+"; Z "+src("side_z")+" · M3×0,5 до Ø6,10¹"),
      ("5  Наклонный канал", "Ø"+src("tilt_d")+"; "+src("tilt_angle")+"° · отметка "+src("rim_level")+" требует сверки²"),
      ("Контур и открытый паз", "4× R"+src("corner_radius")+"; паз R"+src("slot_r")+" на глубину "+src("slot_depth")),
    ]
    for i,(name,desc) in enumerate(rows):
        yy=225-i*12.6
        t(left,yy,name,3.25,True)
        t(left,yy-5.0,desc,3.04)
        line(left,yy-7.7,402,yy-7.7,.14,light)
    t(left,145,"¹ Резьбы прочитаны с PDF. STEP содержит гладкие цилиндры.",2.85,False,D)
    t(left,139,"² STEP: 2,410 мм по кромке цилиндра; 2,053 мм до вершины.",2.85,False,D)
    t(left,129,"Требования исходника, не новая спецификация",3.62,True)
    t(left,121,"6061-T6; RoHS; удалить заусенцы и стружку.",3.10)
    t(left,114,"Снятие кромок и радиус скругления: 0,1–0,5 мм.",3.0)
    t(left,106,"Общие ±, мм: 1 знак — 0,75; 2 знака — 0,25;",3.0)
    t(left,100,"3 знака — 0,125; 4 знака — 0,050. Углы: ±1°.",3.0)
    t(left,93,"Для записи «8» правило не указано. Знак «63» не переведён.",2.91,True,R)
    t(left,83,"Почему старый габарит был неверен",3.62,True)
    t(left,75,"Обычная рамка STEP дала 18 × 16,978 × 17,018 мм.",3.0)
    t(left,68,"Точный обвод и пары плоскостей дают 18 × 16 × 17 мм.",3.0)
    t(left,61,"Измеренные координаты не объявлены базами ЕСКД.",2.9,False,D)
    line(16,44,404,44,.20,light)
    t(19,34,"Исходник: Aleph Objects, Inc. (2015). Геометрия и обозначения адаптированы; CC BY-SA 4.0.",2.85)
    t(19,27,"Ревизия A читается на PDF; соответствие ревизии STEP по одному имени файла не доказано.",2.85,False,D)
    for x,label,url in ((19,"Рабочий PDF производителя",source["pdf_url"]),(110,"Исходный STEP",source["step_url"]),(173,"Лицензия CC BY-SA 4.0","https://creativecommons.org/licenses/by-sa/4.0/")):
        t(x,17,label,2.8,False,V);c.linkURL(url,(x*mm,16*mm,(x+65)*mm,21*mm))
    c.showPage();c.save()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("geometry",type=Path);p.add_argument("audit",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--fonts",type=Path,default=Path(os.environ.get("ESKD_DEJAVU_DIR","/usr/share/fonts/truetype/dejavu")))
    a=p.parse_args()
    rd=lambda f:json.loads(f.read_bytes())
    make(rd(a.geometry),rd(a.audit),rd(Path(__file__).resolve().parents[1]/"references/argon-source.json"),a.output,a.fonts)
