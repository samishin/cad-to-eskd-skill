"""Лист-кандидат: подготовка композиции, не приёмщик ЕСКД."""
from math import hypot
from pathlib import Path
import sys
from assembly_sheet import Sheet, U
from form1_layout import form1
from z_bracket_sheet import dim, leader

s = Sheet(Path(sys.argv[1]), 594, 420)
s.c.setTitle("Кандидат • Корпус с обратной цековкой")
s.rect(20, 5, 589, 415, .5)
s.text(32, 18, "КОРПУС С ОБРАТНОЙ ЦЕКОВКОЙ • РАБОЧИЙ ЭСКИЗ", 4, False)


def xz(ox, oy, scale):
    return lambda x, z: (ox + x * scale, oy - z * scale)


def block(proj, x0, z0, x1, z1):
    a=proj(x0,z1); b=proj(x1,z0)
    s.rect(*a,*b,.55)


def hdim(a,b,y,label):
    dim(s,a,b,(a[0],y),(b[0],y),label)


def vdim(a,b,x,label):
    # Стрелки вверх и вниз; надпись читается снизу.
    p,q=sorted((a,b),key=lambda p:-p[1])
    dim(s,p,q,(x,p[1]),(x,q[1]),label)


def center(a,b):
    s.c.setDash([6*U,1.3*U,1.2*U,1.3*U])
    s.line(a,b,.18); s.c.setDash()


def circle(x,y,r):
    s.c.setLineWidth(.48*U); s.c.circle(*s.p(x,y),r*U)


def rough(tip, elbow, value):
    x,y=elbow; s.line(tip,elbow,.2)
    s.line((x-2,y-2.8),(x,y),.25); s.line((x,y),(x+3.4,y-5.8),.25)
    s.line((x+3.4,y-5.8),(x+19,y-5.8),.25)
    s.text(x+4,y-7,value,3.0,False)


p=xz(58,191,2)
block(p,0,0,110,72)
s.c.setLineWidth(.5*U)
s.c.roundRect(*s.p(*p(30,14)),96*U,100*U,8*U)
hdim(p(0,72),p(110,72),33,"110 ±0,20")
vdim(p(0,0),p(0,72),38,"72 ±0,20")
hdim(p(30,64),p(78,64),47,"48 ±0,15")
hdim(p(0,0),p(30,14),202,"30 ±0,20")
vdim(p(78,14),p(78,64),236,"50 ±0,15")
vdim(p(78,14),p(110,0),289,"14 ±0,15")
leader(s,p(32,63.4),(138,66),"4 скругл. R4 ±0,15")
# След А–А изображён на торцевом виде, не на плоскости самого разреза.
q=xz(337,191,2)
block(q,0,0,74,72)
x,y=q(46,39)
circle(x,y,11)
center((x-15,y),(x+15,y)); center((x,y-15),(x,y+15))
hdim(q(0,72),q(74,72),36,"74 ±0,20")
hdim(q(46,39),q(74,0),202,"28 ±0,10")
vdim(q(0,0),q(46,39),316,"39 ±0,10")
for yy in (40,198):
    s.line((x,yy-3),(x,yy+3),.60)
    s.line((x,yy),(x-7,yy),.26); s.arrow(x-7,yy,-1,0)
    s.text(x+5,yy-1,"А",4)
# Главный разрез: X по горизонтали, Z вверх; отверстие и полость не штриховать.
r=xz(58,375,2)
zones=[
    [(0,0),(110,0),(110,72),(0,72),(0,44.5),(22,44.5),(22,51),
     (30,51),(30,64),(78,64),(78,14),(30,14),(30,27),(22,27),(22,33.5),(0,33.5)]
]
# Полость и отверстие вместе образуют разомкнутый боковой вырез стенки.
for z in zones:
    pts=[r(*t) for t in z]
    s.c.saveState(); s.c.clipPath(s.path(pts),stroke=0,fill=0)
    for k in range(0,850,6): s.line((k,0),(k-430,430),.19)
    s.c.restoreState(); s.poly(pts,.54)
center(r(-6,39),r(43,39))
s.text(166,222,"А–А",4.8)
s.c.setDash([3*U,1.3*U,1.0*U,1.3*U])
s.rect(*r(19,54),*r(32,24),.21);s.c.setDash()
leader(s,r(32,54),(147,251),"Б")
s.text(344,230,"Б (5:1)",4.3)
# Выносной элемент: перенос цилиндров 0–22 и 22–30 с общими гранями.
d=xz(314,302,5)
for pts in (((0,5.5),(5,5.5),(5,12),(13,12),(13,15)),
            ((0,-5.5),(5,-5.5),(5,-12),(13,-12),(13,-15))):
    for a,b in zip(pts,pts[1:]):s.line(d(*a),d(*b),.54)
center(d(-1,0),d(15,0))
hdim(d(5,12),d(13,12),259,"8 ±0,10")
leader(s,d(10,12),(381,242),"⌀24 ±0,05")
leader(s,d(1,5.5),(400,261),"⌀11 +0,10/0")
rough(d(5,-9),(382,333),"Ra 1,6")
# Вид сверху развернут в отдельном масштабе для группы крепёжных отверстий.
a,b=453,260
s.text(a+55,238,"Вид сверху (1:1)",4)
s.rect(a,b,a+110,b+74,.5)
for v in (18,56):
    px,py=a+95,b+74-v
    circle(px,py,4.5); center((px-7,py),(px+7,py)); center((px,py-7),(px,py+7))
# Положение обоих отверстий от левого и переднего торцов; таблица ниже.
s.text(461,351,"2 отв. ⌀9 ±0,10 сквозные; X = 95 ±0,15",3.1,False)
s.text(461,356,"Y = 18 ±0,15 и 56 ±0,15 (от входа полости)",3.1,False)

s.text(34,388,"1. Глубина боковой полости 58 ±0,20 от плоскости её входа; Ra 6,3.",3.35,False)
s.text(34,395,"2. Цековка со стороны полости. Ra дна цековки 1,6; прочих поверхностей 6,3.",3.35,False)
s.text(34,402,"3. Притупить острые кромки до 0,15. Учебный эскиз. Не для производства.",3.35,False)
form1(s,designation="КАНДИДАТ",name="Корпус",material="Сталь 45 ГОСТ 1050-2013",
      scale="2:1",page_format="А2",revision="Ч",auxiliary=False)
s.finish()
