"""Проверка точного контрпримера и семи подмен конечного PDF."""

from fractions import Fraction as F
from math import dist
from pathlib import Path
import sys
import tempfile

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from assembly_sheet import Sheet, U
from common_flatness import evaluate

XS = (110, 150, 190)
ENDS = ((110, 115), (150, 115), (190, 115))
CELL = (142, 62, 174, 69)
TARGETS = ('L', 'C', 'R')


def make(path, mode):
    s = Sheet(path, 297, 210)
    s.text(65, 36, 'Учебная проба: три опорные площадки', 4, center=False)
    s.rect(94, 125, 206, 145, .55)
    for x in XS:
        s.rect(x-8, 115, x+8, 125, .55)
    frames = XS if mode == 'split' else (150,)
    for x in frames:
        s.rect(x-19, 61, x+25, 70, .30)
        s.line((x-9, 61), (x-9, 70), .25)
        if mode != 'wrong-symbol':
            points = [(x-17,67),(x-12,67),(x-11,64),(x-16,64),(x-17,67)]
            for a,b in zip(points,points[1:]):
                s.line(a,b,.30)
        suffix = ' CZ' if mode not in ('individual','removed','outside','split') else ''
        s.text(x+7, 67, '0,10'+suffix, 3.35)
        if mode == 'split':
            s.line((x,70), (x,115))
            s.arrow(x,115,0,1)
    if mode == 'outside':
        s.text(181,67,'CZ',3.35)
    if mode != 'split':
        s.line((150,70), (150,91))
        s.line((110,91), (150,91))
        s.line((150,91), (190,91))
        targets = list(ENDS)
        if mode == 'omitted':
            del targets[1]
        if mode == 'wrong-face':
            targets[2] = (190,145)
        if mode == 'duplicate':
            targets[2] = (154,115)
        for x,y in targets:
            start = (190,91) if x == 154 else (x,91)
            s.line(start, (x,y))
            s.arrow(x,y,0,1)
    s.finish()


def geometry_audit(path, *, zone):
    # Проверка фиксированного векторного шаблона, не распознавание чужого PDF.
    with fitz.open(path) as doc:
        page = doc[0]
        pix = page.get_pixmap(matrix=fitz.Matrix(4,4), colorspace=fitz.csGRAY, alpha=False)
        pixels = pix.samples_mv

        def ink(box):
            a,b,c,d = box
            return any(v < 110 for row in range(round(4*b), round(4*d))
                       for v in pixels[row*pix.stride+round(4*a):row*pix.stride+round(4*c)])

        cell = fitz.Rect(*(v*U for v in CELL))
        raw = page.get_text('rawdict', clip=cell)
        chars = [ch for b in raw['blocks'] if b['type']==0 for l in b['lines']
                 for sp in l['spans'] for ch in sp['chars']]
        if (''.join(ch['c'] for ch in chars) != ('0,10 CZ' if zone=='CZ' else '0,10')
                or not all(ink(ch['bbox']) for ch in chars if not ch['c'].isspace())):
            raise ValueError('CZ_FRAME: неверная запись или знак не виден в числовой ячейке.')
        lines, tips = [], []
        for shape in page.get_drawings():
            segs = [tuple((p.x/U,p.y/U) for p in pair) for kind,*pair in shape['items'] if kind=='l']
            if shape['fill'] is None:
                lines.extend(segs)
            elif shape['fill'] == (0.,0.,0.):
                tips.append([p for seg in segs for p in seg])

        def visible(x,y):
            return ink(tuple(v*U for v in (x-.22,y-.22,x+.22,y+.22)))

        def require(a,b, code="CZ_LINK"):
            if (not any((dist(a,v)<.04 and dist(b,w)<.04) or (dist(b,v)<.04 and dist(a,w)<.04)
                        for v,w in lines)
                    or not all(visible(*((1-f)*a[i]+f*b[i] for i in (0,1))) for f in (.2,.5,.8))):
                raise ValueError(code+': отсутствует или скрыта линия шаблона.')

        require((141,61),(141,70),"CZ_FRAME")
        symbol = [(133,67),(138,67),(139,64),(134,64),(133,67)]
        for a,b in zip(symbol,symbol[1:]):
            require(a,b,"CZ_FRAME")
        require((150,70),(150,91))
        require((110,91),(150,91))
        require((150,91),(190,91))
        for x,y in ENDS:
            require((x,91),(x,y))
            if not any(any(dist((x,y),p)<.04 for p in tip) and
                       any(p[0]<x-.3 and p[1]<y-.8 for p in tip) and
                       any(p[0]>x+.3 and p[1]<y-.8 for p in tip) for tip in tips):
                raise ValueError('CZ_LINK: нет наконечника на нужной площадке.')
            # Проверка крыла, а не только точки на контуре или стержня стрелки.
            if not (visible(x-.44,y-2.45) and visible(x+.44,y-2.45)):
                raise ValueError('CZ_LINK: наконечник на площадке скрыт.')
        return TARGETS


def pads(h, *, rotated=False):
    sections = dict(zip(TARGETS, (((-60,0),(-45,0)),((-10,h),(10,h)),((45,0),(60,0)))))
    if not rotated:
        return sections
    return {key: tuple(((3*x-4*z)/F(5),(4*x+3*z)/F(5)) for x,z in pair)
            for key, pair in sections.items()}


def run(folder):
    good = folder/'CZ.pdf'
    baseline = folder/'individual.pdf'
    make(good,'CZ')
    make(baseline,'individual')
    ids = geometry_audit(good,zone='CZ')
    assert geometry_audit(baseline,zone='individual') == ids
    for h in map(F, ('0','.099','.100','.101','.160','-.160')):
        for rotated in (False,True):
            dat = pads(h,rotated=rotated)
            opts = dict(targets=ids,limit='.10',span_y=30,shared_coordinates=True)
            out = evaluate(dat,zone='CZ',**opts)
            assert out['width_sq_mm2'] == h*h, out
            assert out['status'] == ('pass' if abs(h)<=F('.10') else 'fail')
            assert evaluate(dat,zone='individual',**opts)['width_sq_mm2'] == 0
    dat = pads(F('.160'))
    for missing in ids:
        remaining = {k:v for k,v in dat.items() if k != missing}
        opts = dict(zone='CZ',limit='.10',span_y=30,shared_coordinates=True)
        assert evaluate(remaining,targets=ids,**opts)['status'] == 'unconfirmed'
        assert evaluate(remaining,targets=tuple(remaining),**opts)['status'] == 'pass'
    assert evaluate(dat,targets=ids,zone='CZ',limit='.10',span_y=30,
                    shared_coordinates=False)['status'] == 'unconfirmed'
    for mode,code in (('removed','FRAME'),('masked','FRAME'),('outside','FRAME'),
                      ('omitted','LINK'),('wrong-face','LINK'),('duplicate','LINK'),('split','FRAME'),
                      ('wrong-symbol','FRAME'),('masked-tip','LINK')):
        path = folder/f'{mode}.pdf'
        if mode in ('masked','masked-tip'):
            with fitz.open(good) as doc:
                page = doc[0]
                before = page.get_text()
                box = (page.search_for('CZ')[0] if mode == 'masked'
                       else fitz.Rect(*(v*U for v in (109.3,112.2,110.7,115))))
                page.draw_rect(box,color=None,fill=(1,1,1),overlay=True)
                assert page.get_text() == before
                doc.save(path)
        else:
            make(path,mode)
        try:
            geometry_audit(path,zone='CZ')
        except ValueError as exc:
            assert str(exc).startswith(f'CZ_{code}:'), exc
        else:
            raise AssertionError(f'Пропущена подмена: {mode}')
    print('PASS: поля по отдельности и CZ, поворот, неполное покрытие, 9 подмен PDF.')


if __name__ == '__main__':
    if len(sys.argv)>1:
        out = Path(sys.argv[1])
        out.mkdir(parents=True,exist_ok=True)
        run(out)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp))
