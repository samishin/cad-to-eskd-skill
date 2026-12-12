"""Тест: тот же цилиндр и графика не определяют параметры многозаходной Tr."""

from math import atan2, dist, hypot, pi
from pathlib import Path
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from assembly_sheet import Sheet, U
from multistart_thread import check_pair, parse

LABEL="Tr20×8(P4) LH–8e"
LEADER=((117,115),(168,78))
SHELF=((168,78),(238,78))


def pdf(path, label=LABEL, moved=False, tip=True):
    s=Sheet(path,297,210)
    s.text(40,38,"Учебная проба: многозаходная наружная резьба",4,center=False)
    s.poly([(60,115),(160,115),(160,108),(225,108),(225,162),(160,162),
            (160,155),(60,155)],.58)
    for y in (119.5,150.5):
        s.line((60,y),(155,y),.22)
    s.line((155,115),(155,155),.52)
    for x in range(52,232,18):
        s.line((x,135),(x+11,135),.21)
        s.line((x+13,135),(x+14,135),.21)
    a=(192,108) if moved else LEADER[0]
    knee=LEADER[1]
    s.line(a,knee);s.line(*SHELF)
    L=dist(a,knee)
    if tip:
        s.arrow(*a,(a[0]-knee[0])/L,(a[1]-knee[1])/L)
    s.text(170,76,label,3.8,center=False)
    s.finish()


def audit(path, requirement):
    with fitz.open(path) as doc:
        page=doc[0]
        area=fitz.Rect(*(v*U for v in (165,69,240,78)))
        chars=[ch for b in page.get_text("rawdict",clip=area)["blocks"] if b["type"]==0
               for line in b["lines"] for span in line["spans"] for ch in span["chars"]]
        text="".join(ch["c"] for ch in chars)
        if parse(text,role="external")!=requirement:
            raise ValueError("TR_CONTRACT: обозначение не соответствует назначенной резьбе.")
        pix=page.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        pixels=pix.samples_mv

        def ink(box):
            a,b,c,d=box
            return any(v<128 for row in range(round(4*b),round(4*d))
                       for v in pixels[row*pix.stride+round(4*a):row*pix.stride+round(4*c)])

        if not all(ink(ch["bbox"]) for ch in chars if not ch["c"].isspace()):
            raise ValueError("TR_VISIBLE: извлекаемое обозначение частично скрыто.")
        drawings=page.get_drawings()
        lines=[((a.x/U,a.y/U),(b.x/U,b.y/U)) for obj in drawings
               for kind,*line in obj["items"] if kind=="l" for a,b in [line]]
        for x,y in (LEADER,SHELF):
            if not any(dist(a,x)<.04 and dist(b,y)<.04 for a,b in lines):
                raise ValueError("TR_TARGET: выносная отнесена не к наружному диаметру резьбы.")
        if not any(obj["fill"] is not None and len(obj["items"]) in (2,3) and
                   any(dist((q.x/U,q.y/U),LEADER[0])<.04 for item in obj["items"]
                       if item[0]=="l" for q in item[1:]) for obj in drawings):
            raise ValueError("TR_TARGET: отсутствует наконечник на цилиндре резьбы.")
        for x,y in ((142.5,96.5),(195,78),(117.7,114.4)):
            if not ink(tuple(U*v for v in (x-.32,y-.32,x+.32,y+.32))):
                raise ValueError("TR_TARGET: не видны полка, выносная или наконечник.")


def reject(call,code):
    try:
        call()
    except ValueError as exc:
        assert str(exc).startswith(code+":"), exc
    else:
        raise AssertionError("Не обнаружено: "+code)


def run(folder, fc_lib):
    sys.path.insert(0,fc_lib)
    import FreeCAD as App
    import Part

    def data(label, role="external"):
        return parse(label,role=role)

    stage=data(LABEL)
    assert [stage.advance(i) for i in (.25,1,3)]==[-2,-8,-24]
    right=data(LABEL.replace(" LH",""))
    four=data(LABEL.replace("P4","P2"))
    assert [right.advance(i) for i in (.25,1,3)]==[2,8,24]
    assert four.advance(1)==stage.advance(1) and (four.starts,stage.starts)==(4,2)
    assert not check_pair(stage,data(LABEL[:-2]+"8H","internal"))["physical_fit_verified"]
    d24=data("Tr24×6(P3) LH–8e")
    d24_nut=data("Tr24×9(P3) LH–8H","internal")
    assert (d24.diameter,d24.pitch,d24.hand)==(d24_nut.diameter,d24_nut.pitch,d24_nut.hand)
    reject(lambda:check_pair(d24,d24_nut),"TR_PAIR")
    reject(lambda:check_pair(stage,data("Tr20×8(P4)–8H","internal")),"TR_PAIR")
    reject(lambda:check_pair(stage,data("Tr20×8(P2) LH–8H","internal")),"TR_PAIR")
    reject(lambda:data("Tr20×4(P8) LH–8e"),"TR_STARTS")
    reject(lambda:data("Tr20×10(P5) LH–8e"),"TR_TABLE")
    reject(lambda:data("Tr20×8(P4) LH–8H"),"TR_FIELD")

    # Независимый геометрический оракул на раздельных винтовых линиях.
    # Это НЕ нарезанное тело и НЕ автоматическое чтение резьбы из гладкого цилиндра.
    solids=Part.makeCylinder(10,50).fuse(
        Part.makeCylinder(13.5,32.5,App.Vector(0,0,50))).removeSplitter()
    smooth_step=folder/"nominal-solid.step"
    solids.exportStep(str(smooth_step))
    restored=Part.read(str(smooth_step))
    assert restored.isValid() and len(restored.Solids)==1
    assert not [e for e in restored.Edges if e.BoundBox.ZLength>1 and
                e.BoundBox.XLength>1 and e.BoundBox.YLength>1]
    for name,m in (("two-left",stage),("two-right",right),("four-left",four)):
        curves=[]
        for i in range(m.starts):
            w=Part.makeHelix(m.lead,32,10,0,m.hand=="LH")
            w.rotate(App.Vector(),App.Vector(0,0,1),i*360/m.starts)
            curves.append(w)
        step=folder/f"{name}.step"
        Part.Compound(curves).exportStep(str(step))
        result=Part.read(str(step))
        assert not result.Solids and len(result.Edges)==m.starts
        az=[]
        for edge in result.Edges:
            points=sorted(edge.discretize(Number=257),key=lambda p:p.z)
            assert all(abs(hypot(p.x,p.y)-10)<.005 for p in points)
            angles=[atan2(p.y,p.x) for p in points]
            delta=sum((b-a+pi)%(2*pi)-pi for a,b in zip(angles,angles[1:]))
            signed=(points[-1].z-points[0].z)*2*pi/delta
            assert abs(signed-m.advance(1))<.005
            az.append(angles[0]%(2*pi))
        az.sort()
        assert all(abs((b-a)-2*pi/m.starts)<.005 for a,b in zip(az,az[1:]+[az[0]+2*pi]))

    good=folder/"reference.pdf"
    pdf(good)
    audit(good,stage)
    for name,label,moved,code in (
        ("wrong-hand",LABEL.replace(" LH",""),False,"TR_CONTRACT"),
        ("inverted",LABEL.replace("8(P4)","4(P8)"),False,"TR_STARTS"),
        ("wrong-starts",LABEL.replace("P4","P2"),False,"TR_CONTRACT"),
        ("wrong-role",LABEL[:-2]+"8H",False,"TR_FIELD"),
        ("different-land",LABEL,True,"TR_TARGET"),
    ):
        out=folder/f"{name}.pdf"
        pdf(out,label,moved)
        if moved:
            with fitz.open(good) as a,fitz.open(out) as b:
                assert a[0].get_text()==b[0].get_text()
        reject(lambda:audit(out,stage),code)

    pdf(folder/"missing-tip.pdf",tip=False)
    reject(lambda:audit(folder/"missing-tip.pdf",stage),"TR_TARGET")

    with fitz.open(good) as doc:
        page=doc[0]
        old=page.get_text()
        word=next(w for w in page.get_text("words") if w[4].startswith("LH"))
        x0,y0,x1,y1=word[:4]
        # Белая плашка закрывает начало слова, оставляя исходные PDF-символы.
        glyphs=[ch for b in page.get_text("rawdict")["blocks"] if b["type"]==0
                for l in b["lines"] for s in l["spans"] for ch in s["chars"]
                if ch["c"] in "LH" and x0-.1<=ch["bbox"][0]<x1 and y0-.1<=ch["bbox"][1]<=y1]
        assert len(glyphs)==2
        for ch in glyphs:
            box=fitz.Rect(ch["bbox"]);box.y1=min(box.y1,77.4*U)
            page.draw_rect(box,color=None,fill=(1,1,1),overlay=True)
        assert page.get_text()==old
        out=folder/"hidden-hand.pdf";doc.save(out)
    reject(lambda:audit(out,stage),"TR_VISIBLE")
    print("PASS: 3 набора винтовых линий STEP, 6 отказов контракта, 7 подмен PDF.")


if __name__=="__main__":
    if len(sys.argv)>2:
        out=Path(sys.argv[2])
        out.mkdir(parents=True,exist_ok=True)
        run(out,sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp),sys.argv[1])
