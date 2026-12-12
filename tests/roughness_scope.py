"""Одна геометрия рамки STEP, две редакции и подмены обозначения в конечном PDF."""

from datetime import date
from math import cos, dist, pi, sin
from pathlib import Path
import sys
import tempfile

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from assembly_sheet import Sheet, U
from roughness_scope import contour_range, in_range, verify_binding

ORIGIN = (60,80)
NODE = (162,55)
TIP_OUT = (162,80)
TIP_IN = (162,130)
TEXT = "Ra 1,6"
DATE = date(2026,12,12)
OLD = contour_range("2.309-73",DATE)
NEW = contour_range("Р 2.309-2026",DATE,early_authorized=True)
OUTER = ("E1","E2","E3","E4")
INNER = ("I1","I2","I3","I4")


def get_step_loops(path,lib):
    sys.path.insert(0,lib)
    import FreeCAD
    import Part
    v = FreeCAD.Vector
    Part.makeBox(120,80,12).cut(Part.makeBox(50,30,14,v(55,20,-1))).exportStep(str(path))
    body = Part.read(str(path))
    assert body.isValid() and len(body.Solids)==1
    section = body.section(Part.makePlane(130,90,v(-5,-5,6)))
    wires = [Part.Wire(group) for group in Part.sortEdges(section.Edges)]
    wires.sort(key=lambda w:w.BoundBox.XLength,reverse=True)
    assert len(wires)==2 and all(w.isClosed() and len(w.Edges)==4 for w in wires)
    # Обе петли здесь прямоугольные; прямоугольник собирается из границ сечения STEP.
    return tuple((w.BoundBox.XMin,w.BoundBox.YMin,w.BoundBox.XMax,w.BoundBox.YMax) for w in wires)


def sheet_box(box):
    a,b,c,d=box
    x,y=ORIGIN
    return x+a,y+80-d,x+c,y+80-b


def make(path, loops, d, mode=""):
    s = Sheet(path,297,210)
    s.text(60,35,"Учебная проба: шероховатость по контуру",4,False)
    for box in loops:
        s.rect(*sheet_box(box),.55)
    end = TIP_IN if mode=="inner" else TIP_OUT
    # Полка над условным знаком, отдельная выноска вниз на выбранный контур.
    s.line((158,51),NODE)
    s.line(NODE,(167,46))
    s.line((167,46),(194,46))
    s.text(169,45,TEXT,3.35,False)
    r = (d/2 if mode not in ("missing","method") else 0)
    s.line((NODE[0],NODE[1]+r),end)
    s.arrow(*end,0,1)
    if r or mode=="method":
        x,y=s.p(*(NODE if r else (164.5,50)))
        r=(r or 1.1)*U
        s.c.setLineWidth(.25*U)
        s.c.ellipse(x-r,y-r*(2 if mode=="ellipse" else 1),x+r,y+r*(2 if mode=="ellipse" else 1))
    s.finish()


def audit(path, loops, limits):
    """Аудит фиксированного авторского шаблона, не импорт произвольного листа."""
    with fitz.open(path) as doc:
        page=doc[0]
        pix=page.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY,alpha=False)
        pixels=pix.samples_mv

        def visible(p,r=.19):
            x,y=p
            a,b,c,d=(round(v*5*U) for v in (x-r,y-r,x+r,y+r))
            return any(v<125 for i in range(b,d) for v in pixels[i*pix.stride+a:i*pix.stride+c])

        circles, lines, tips, boxes = [], [], [], []
        for obj in page.get_drawings():
            its=obj['items']
            xy=lambda p:(p.x/U,p.y/U)
            if len(its)==4 and all(it[0]=='c' for it in its):
                circles.append(obj['rect'])
            for it in its:
                if it[0]=='re':
                    boxes.append(tuple(v/U for v in it[1]))
                if it[0]=='l':
                    a,b=map(xy,it[1:])
                    if obj['fill'] is None:
                        lines.append((a,b))
                    else:
                        tips.extend((a,b))

        target=[]
        for box,ids in zip(loops,(OUTER,INNER)):
            expected=sheet_box(box)
            if not any(all(abs(a-b)<.015 for a,b in zip(expected,actual)) for actual in boxes):
                raise ValueError("RA_SCOPE: граница PDF не совпадает с петлёй STEP.")
            mid_top=(162,expected[1])
            if any(dist(p,mid_top)<.015 for p in tips):
                target.append((mid_top,ids))
        if len(target)!=1:
            raise ValueError("RA_SCOPE: не выделена ровно одна петля.")
        end,ids=target[0]
        verify_binding(OUTER,ids)
        if not (visible((end[0]-.44,end[1]-2.45),.12)
                and visible((end[0]+.44,end[1]-2.45),.12)):
            raise ValueError("RA_SCOPE: наконечник выноски не виден.")

        labels=page.search_for(TEXT)
        if (len(labels)!=1 or not 168< labels[0].x0/U <170
                or not visible(((labels[0].x0+labels[0].x1)/2/U,44),1.25)):
            raise ValueError("RA_LABEL: нет записи на требуемой полке.")

        rings=[q for q in circles if dist((q.tl+q.br)/(2*U),NODE)<.02]
        if len(rings)!=1:
            raise ValueError("RA_RING: вспомогательный кружок отсутствует в узле.")
        dx,dy=rings[0].width/U,rings[0].height/U
        if abs(dx-dy)>.006:
            raise ValueError("RA_RING: неравномерно масштабированный знак.")
        # Только компенсация дискретизации векторного формата этого шаблона.
        # Нормативные пределы отдельно проверяются без допуска в in_range().
        d=round((dx+dy)/2,4)
        if not in_range(d,limits):
            raise ValueError("RA_RING: диаметр не соответствует выбранной редакции.")
        if not all(visible((NODE[0]+d/2*cos(a*pi/8),NODE[1]+d/2*sin(a*pi/8)))
                   for a in range(16)):
            raise ValueError("RA_RING: видимая окружность неполна.")
        start=(NODE[0],NODE[1]+d/2)
        if not any(dist(a,start)<.015 and dist(b,end)<.015 for a,b in lines):
            raise ValueError("RA_SCOPE: выноска не соединяет узел с подтверждённым контуром.")


def reject(call,code):
    try:
        call()
    except ValueError as exc:
        assert str(exc).startswith(code+':'),exc
    else:
        raise AssertionError('Не отклонено: '+code)


def run(folder,lib):
    reject(lambda:contour_range("Р 2.309-2026",DATE),"RA_EDITION")
    reject(lambda:contour_range("неизвестно",DATE),"RA_EDITION")
    assert NEW==contour_range("Р 2.309-2026",date(2027,10,1))
    reject(lambda:verify_binding(OUTER,("E1","E2","E3","E3")),"RA_SCOPE")
    loops=get_step_loops(folder/'frame.step',lib)
    for d, old, new in (("2.9",0,0),("3.0",0,1),("3.5",0,1),("4.0",1,1),("5.0",1,1),("5.1",0,0)):
        path=folder/f'd{d}.pdf'
        make(path,loops,float(d))
        for limits, expected in ((OLD,old),(NEW,new)):
            assert in_range(d,limits)==expected
            if expected:
                audit(path,loops,limits)
            else:
                reject(lambda:audit(path,loops,limits),"RA_RING")
    good=folder/'contour.pdf'
    make(good,loops,4.5)
    audit(good,loops,OLD)
    for mode,code in (("missing","RA_RING"),("inner","RA_SCOPE"),("method","RA_RING"),
                      ("ellipse","RA_RING"),("mask","RA_RING"),("mask-tip","RA_SCOPE")):
        path=folder/f'{mode}.pdf'
        if mode in ("mask","mask-tip"):
            with fitz.open(good) as doc:
                page=doc[0]
                before=page.get_text()
                x,y=NODE if mode=="mask" else TIP_OUT
                area=((x+.8,y-2.6,x+2.6,y-.8) if mode=="mask"
                      else (x-.7,y-2.9,x+.7,y-.25))
                page.draw_rect(fitz.Rect(*(v*U for v in area)),
                               color=None,fill=(1,1,1),overlay=True)
                assert page.get_text()==before
                doc.save(path)
        else:
            make(path,loops,4.5,mode)
        with fitz.open(path) as actual,fitz.open(good) as reference:
            assert actual[0].get_text()==reference[0].get_text()
        reject(lambda:audit(path,loops,OLD),code)
    print("PASS: реальный STEP с двумя петлями, 6 граничных размеров, 6 подмен PDF.")


if __name__=="__main__":
    lib=sys.argv[1]
    if len(sys.argv)>2:
        out=Path(sys.argv[2])
        out.mkdir(parents=True,exist_ok=True)
        run(out,lib)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp),lib)
