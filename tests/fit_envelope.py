"""Проверка местной ширины, глобальной границы и отдельного символа Ⓔ в PDF."""
from math import cos,dist,pi,sin
from pathlib import Path
import sys
import tempfile

import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from assembly_sheet import Sheet,U
from fit_envelope import evaluate


def contact(t,R,a):
    h=R+a*cos(3*t)
    hp=-3*a*sin(3*t)
    return h*cos(t)-hp*sin(t),h*sin(t)+hp*cos(t)


def sheet(path,*,letter=True,ring=True,position=45,mask=False):
    s=Sheet(path,210,297)
    s.rect(20,5,205,292,.6)
    s.text(112,29,"Проверка требования прилегания",4.7)
    s.text(40,45,"I",4)
    s.text(75,45,"⌀30 g6",4.2)
    s.text(40,64,"II",4)
    s.text(75,64,"⌀30 p6",4.2)
    if letter:
        s.text(93,position,"E",3.1)
    if ring:
        s.c.setLineWidth(.3*U)
        s.c.circle(*s.p(93,position-1.15),2.15*U,stroke=1,fill=0)
    if mask:
        s.c.setFillColorRGB(1,1,1)
        s.c.rect(*s.p(90,position+2),6*U,6*U,stroke=0,fill=1)
    s.text(112,88,"Учебная проба. Не для производства.",3.7)
    s.finish()


def audit(path,required):
    with fitz.open(path) as doc:
        page,=doc
        txt=page.get_text("words")
        pix=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY)
        def ink(x,y):
            x0,y0=round(x*U*3),round(y*U*3)
            return any(pix.pixel(x0+i,y0+j)[0]<160 for i in (-1,0,1) for j in (-1,0,1))
        circles=[]
        for q in page.get_drawings():
            if q["type"]=="s" and len(q["items"])==4 and all(s[0]=="c" for s in q["items"]):
                r=q["rect"]
                circles.append(((r.x0+r.x1)/(2*U),(r.y0+r.y1)/(2*U),r.width/(2*U)))
        words=lambda a,b,c,d:[w[4] for w in txt
                              if a<(w[0]+w[2])/(2*U)<c and b<(w[1]+w[3])/(2*U)<d]
        for y,key,fit in ((45,"I","g6"),(64,"II","p6")):
            if words(36,y-6,86,y+1)!=[key,"⌀30",fit]:
                raise ValueError("PDF_FIT: неверный участок или допуск.")
        marker=words(90,38,96,46)
        foreign=words(90,57,96,65)
        if not required:
            if marker or foreign or circles:
                raise ValueError("PDF_ENVELOPE: добавлен неподтверждённый символ.")
            return
        if marker!=["E"] or foreign or len(circles)!=1 or dist(circles[0],(93,43.85,2.15))>.08:
            raise ValueError("PDF_ENVELOPE: Ⓔ потеряно или привязано не к g6.")
        if not all(ink(93+2.15*cos(a*pi/4),43.85+2.15*sin(a*pi/4)) for a in range(8)) or not ink(92.30,43.0):
            raise ValueError("PDF_ENVELOPE: символ или его контур не виден.")


def rejects(code, f, *args, **kw):
    try:
        f(*args,**kw)
    except ValueError as exc:
        assert str(exc).startswith(code),exc
    else:
        raise AssertionError(code)


for a,d,excess,expected,ideal in (("0",29990,0,"pass",10),("1.5",29993,0,"pass",7),
                                  ("10",30010,17,"fail",-10)):
    r=evaluate(14995,a,40000,envelope_required=True)
    assert r["local_status"]=="pass" and r["local_diameter_um"]==29990
    assert r["envelope_diameter_um"]==d and r["envelope_status"]==expected
    assert r["envelope_excess_um"]==excess and r["ideal_channel_clearance_um"]==ideal
    assert r["table_clearance_um"]==[7,41] and r["actual_assembly_status"]=="not_established"
    for i in range(3600):
        t=i*pi/1800
        assert abs(dist(contact(t,14995,float(a)),contact(t+pi,14995,float(a)))-29990)<1e-8
assert evaluate(14995,10,40000,envelope_required=False)["envelope_status"]=="not_required"
assert evaluate(14995,5,40000,envelope_required=True)["ideal_channel_status"]=="contact"
assert evaluate(14989,0,40000,envelope_required=True)["local_status"]=="fail"
rejects("Требование",evaluate,14995,0,40000,envelope_required=None)
rejects("Форма",evaluate,14995,10,20000,envelope_required=True)

with tempfile.TemporaryDirectory() as work:
    w=Path(work)
    proper=w/"good.pdf"
    sheet(proper)
    audit(proper,True)
    audit_plain=w/"plain.pdf"
    sheet(audit_plain,letter=False,ring=False)
    audit(audit_plain,False)
    rejects("PDF_ENVELOPE",audit,proper,False)
    for name,args in (("missing",{"letter":False,"ring":False}),("plain-E",{"ring":False}),
                      ("wrong-zone",{"position":64}),("masked",{"mask":True})):
        bad=w/(name+".pdf")
        sheet(bad,**args)
        if name in {"plain-E","masked"}:
            with fitz.open(bad) as p,fitz.open(proper) as q:
                assert p[0].get_text()==q[0].get_text()
        rejects("PDF_ENVELOPE",audit,bad,True)
print("PASS: 10 800 пар, проверка огибающей и пять ошибок символа Ⓔ.")
