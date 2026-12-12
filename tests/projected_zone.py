"""Регрессия: один номинальный STEP, две области расчёта и подмены PDF."""

from fractions import Fraction as F
from math import dist
from pathlib import Path
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from assembly_sheet import Sheet,U
from projected_zone import evaluate,zone_interval

FACE=78
START=68
END=38
Y=132
DASH=(6,1.3,.35,1.3,.35,1.3)
P=(84,Y)
ATTACH=((98,Y),(125,Y))
REF={"origin_face":"TOP","axis_id":"HOLE_AXIS","frame_id":"A-B-C","outward":True,"offset":5,"length":15}


def nominal(path,lib):
    sys.path.insert(0,lib)
    import FreeCAD,Part
    v=FreeCAD.Vector
    body=Part.makeBox(45,34,20,v(-22.5,-17,-20)).cut(Part.makeCylinder(5,13,v(0,0,-12)))
    body.exportStep(str(path))
    reread=Part.read(str(path))
    assert reread.isValid() and len(reread.Solids)==1
    assert abs(reread.BoundBox.ZMax)<1e-8
    walls=[f for f in reread.Faces if isinstance(f.Surface,Part.Cylinder)]
    assert len(walls)==1 and abs(walls[0].BoundBox.ZLength-12)<1e-8
    assert abs(walls[0].Surface.Radius-5)<1e-8


def dim(s, x, a,b, value):
    s.line((x,a),(x,b),.21)
    s.arrow(x,a,0,-1)
    s.arrow(x,b,0,1)
    y=(a+b)/2
    s.rect(x+2,y-2.8,x+11,y+2.8,.22)
    s.text(x+6.5,y+1.15,value,3)


def make(path, mode=""):
    s=Sheet(path,297,210)
    s.text(62,23,'Учебная проба: выступающее поле допуска',4,False)
    s.poly([(90,FACE),(125,FACE),(125,102),(145,102),(145,FACE),(180,FACE),(180,118),(90,118)],.5)
    s.line((125,102),(125,Y+1.3))
    s.line((145,102),(145,Y+1.3))
    # Размерная линия отверстия и продолжение к рамке показаны раздельно.
    s.line((125,Y),(145,Y))
    s.arrow(125,Y,-1,0)
    s.arrow(145,Y,1,0)
    s.text(135,Y-1.2,'Ø10',3)
    s.rect(61,Y-4,98,Y+4,.27)
    for x in (68,88,91,94):
        s.line((x,Y-4),(x,Y+4))
    for label,x in (('A',89.5),('B',92.5),('C',96)):
        s.text(x,Y+1.1,label,2.4)
    s.c.setLineWidth(.25*U)
    s.c.circle(*s.p(64.5,Y),1.6*U)
    s.line((62,Y),(67,Y))
    s.line((64.5,Y-2.5),(64.5,Y+2.5))
    s.text(75,Y+1.1,'Ø0,20',3)
    s.text(P[0],Y+1.1,'P',2.9)
    if mode!='uncircled':
        s.c.setLineWidth(.23*U)
        s.c.circle(*s.p(*P),1.9*U)
    s.line(*ATTACH) if mode!='wall' else s.line((98,Y),(125,98))
    y0,y1=(START,END) if mode!='inward' else (88,118)
    s.c.setDash([v*U for v in (DASH if mode!='axis-dash' else (6,1.3,.35,1.3))])
    s.poly([(125,y0),(125,y1),(145,y1),(145,y0)],.23)
    s.c.setDash()
    s.line((181,FACE if mode!='wrong-face' else 118),(195,FACE if mode!='wrong-face' else 118))
    s.line((146,START),(195,START))
    s.line((146,END),(195,END))
    dim(s,193,FACE,START,'5')
    dim(s,193,START if mode!='end-coordinate' else FACE,END,'15')
    s.finish()


def audit(path):
    with fitz.open(path) as doc:
        page=doc[0]
        pix=page.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False)
        pixels=pix.samples_mv

        def visible(p,r=.19):
            x,y=p
            a,b,c,d=(round(v*4*U) for v in (x-r,y-r,x+r,y+r))
            return any(v<128 for i in range(b,d) for v in pixels[i*pix.stride+a:i*pix.stride+c])

        segments,curves,dashed=[],[],[]
        for obj in page.get_drawings():
            items=obj['items']
            if len(items)==4 and all(k=='c' for k,*_ in items):
                curves.append(obj['rect'])
            for k,*args in items:
                if k=='l' and obj['fill'] is None:
                    pair=tuple((p.x/U,p.y/U) for p in args)
                    segments.append(pair)
                    params=obj['dashes']
                    if '[' in params and ']' in params:
                        dashes=params.split('[',1)[1].split(']',1)[0].split()
                        if len(dashes)==len(DASH) and all(abs(float(a)/U-b)<.012 for a,b in zip(dashes,DASH)):
                            dashed.append(pair)

        def contains(lines,a,b):
            return any((dist(a,v)<.025 and dist(b,w)<.025) or
                       (dist(b,v)<.025 and dist(a,w)<.025) for v,w in lines)

        def expect(a,b,code):
            if (not contains(segments,a,b) or not all(visible(tuple((1-f)*a[i]+f*b[i] for i in (0,1)))
                        for f in (.2,.5,.8))):
                raise ValueError(code+": нет видимой связи с нужной линией.")

        if not any(dist((q.tl+q.br)/(2*U),P)<.035 and abs(q.width/U-3.8)<.025 for q in curves):
            raise ValueError("PROJECTED_SIGN: буква P без окружности.")
        if not all(visible(p) for p in ((82.1,Y),(85.9,Y),(84,Y-1.9),(84,Y+1.9),(83.4,Y+.3))):
            raise ValueError("PROJECTED_SIGN: знак закрыт или неполон.")
        virtual=[((125,START),(125,END)),((125,END),(145,END)),
                 ((145,END),(145,START))]
        if not all(contains(dashed,a,b) for a,b in virtual):
            raise ValueError("PROJECTED_EXTENT: контур не на внешнем интервале или тип линии неверен.")
        expect((181,FACE),(195,FACE),"PROJECTED_ORIGIN")
        expect((193,FACE),(193,START),"PROJECTED_DIM")
        expect((193,START),(193,END),"PROJECTED_DIM")
        for a,b,value in ((FACE,START,'5'),(START,END,'15')):
            mid=(a+b)/2
            box=fitz.Rect(*(v*U for v in (195,mid-3,204,mid+3)))
            if page.get_text(clip=box).strip()!=value or not visible((199.5,mid),1.7):
                raise ValueError("PROJECTED_DIM: нет теоретически точного размера в своей области.")
        expect(*ATTACH,"PROJECTED_AXIS")


def reject(call,code):
    try:
        call()
    except ValueError as exc:
        assert str(exc).startswith(code+':'),exc
    else:
        raise AssertionError('Не отклонено: '+code)


def run(folder,lib):
    nominal(folder/'nominal.step',lib)
    scope=zone_interval(**REF)
    assert scope==(5,20)
    for k in ('origin_face','axis_id','frame_id','outward','offset','length'):
        reject(lambda:zone_interval(**(REF|{k:None})),'PROJECTED_SOURCE')
    args={"slope_xy":(".004","0"),"diameter":".200"}
    for interval,x,max_r,status in (
        ((-12,0),'.030','.030','inside'),
        ((0,15),'.030','.090','inside'),
        ((-20,-5),'.030','.050','inside'),
        (scope,'.030','.110','outside'),
        (scope,'.019','.099','inside'),
        (scope,'.020','.100','boundary'),
        (scope,'.021','.101','outside'),
    ):
        result=evaluate(axis_xy=(x,0),interval=interval,**args)
        assert result["status"]==status and result["max_radius_sq_mm2"]==F(max_r)**2
    good=folder/'direct.pdf'
    make(good)
    audit(good)
    for mode,code in (('uncircled','SIGN'),('mask','SIGN'),('wrong-face','ORIGIN'),
                      ('end-coordinate','DIM'),('inward','EXTENT'),('axis-dash','EXTENT'),('wall','AXIS')):
        path=folder/f'{mode}.pdf'
        if mode=='mask':
            with fitz.open(good) as doc:
                page=doc[0]
                before=page.get_text()
                page.draw_rect(fitz.Rect(*(v*U for v in (81.8,Y-2.2,86.2,Y+2.2))),
                               color=None,fill=(1,1,1),overlay=True)
                assert page.get_text()==before
                doc.save(path)
        else:
            make(path,mode)
        reject(lambda:audit(path),"PROJECTED_"+code)
    print("PASS: номинальный STEP, точные границы прямой оси, семь подмен PDF.")


if __name__=='__main__':
    lib=sys.argv[1]
    if len(sys.argv)>2:
        out=Path(sys.argv[2])
        out.mkdir(parents=True,exist_ok=True)
        run(out,lib)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp),lib)
