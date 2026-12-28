"""Воспроизведение четырёх, шести и восьми крепёжных отверстий учебного фланца."""
import json
from math import cos, sin, tau, hypot
from pathlib import Path
import sys
import tempfile
import pymupdf

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from flange_sheet import BACK, CX, CY, SX, drawing, check

src=root/"examples/flange"
original=json.loads((src/"geometry.json").read_text())
with tempfile.TemporaryDirectory() as work:
    pdf=Path(work)/"drawing.pdf"
    # Сохранённый комплект с корректными выносками должен пройти без изменений.
    assert check(src/"drawing.pdf",original,drawing(pdf,original))==json.loads((src/"acceptance.json").read_text())
    # Physical negative: recreate the former rear-sign position six mm left,
    # retaining the leader, shelf, text, nominal dimensions and all metadata.
    from flange_sheet import Sheet
    original_line=Sheet.line
    def crossed(self,a,b,width=.24):
        if (abs(width-.24)<1e-8 and
            ((abs(a[1]-145.8)<1e-8 and abs(b[1]-148)<1e-8 and abs(b[0]-a[0]-2)<1e-8) or
             (abs(a[1]-148)<1e-8 and abs(b[1]-142)<1e-8 and abs(b[0]-a[0]-3)<1e-8))):
            a=(a[0]-6,a[1]);b=(b[0]-6,b[1])
        return original_line(self,a,b,width)
    old=pdf.with_name("crossed-ra.pdf")
    try:
        Sheet.line=crossed
        old_meta=drawing(old,original)
    finally:
        Sheet.line=original_line
    try:check(old,original,old_meta)
    except ValueError as exc:
        assert "пересекает знак шероховатости" in str(exc),exc
    else:raise AssertionError("Проверка пропустила пересечение выноски и Ra")
    for plate in (5,10,12,13,16,22):
        g=dict(original,plate=plate)
        zones,tips=drawing(pdf,g)
        check(pdf,g,(zones,tips))
        with pymupdf.open(pdf) as doc:
            hit,=doc[0].search_for(zones["plate"]["text"])
            y0,y1=(y*25.4/72 for y in (hit.y0,hit.y1))
            assert all(y0-y>.5 or y-y1>.5 for y in (BACK-plate,BACK)),(plate,y0,y1)
            # На полке за наклонной линией оставляем целый знак шероховатости.
            lines=[(p*25.4/72,q*25.4/72) for path in doc[0].get_drawings()
                   for op,p,q,*_ in path["items"] if op=="l"]
            tip,elbow=next((p,q) for p,q in lines if hypot(p.x-tips[3][0],p.y-BACK)<.01 and q.y>BACK+10)
            strokes=[(a,b) for a,b in lines if abs(a.y-elbow.y)<.01 and abs(b.y-a.y+6)<.01]
            assert len(strokes)==1
            foot,top=strokes[0]
            for y,x in ((2.2,foot.x-2),(6,top.x)):
                assert elbow.x+(tip.x-elbow.x)*y/(elbow.y-BACK)<x-.2
            # Случайно пропавшая при выгрузке стрелка не должна пройти по оставшемуся отрезку выноски.
            ref,=doc[0].get_contents()
            commands=doc.xref_stream(ref).splitlines(keepends=True)
            triangles=[i for i,line in enumerate(commands) if line.strip().endswith((b"f*",b" f"))]
            assert len(triangles)>=4
            commands[triangles[-1]]=b""
            doc.update_stream(ref,b"".join(commands))
            changed=pdf.with_name("lost-tip.pdf")
            doc.save(changed)
        try: check(changed,g,(zones,tips))
        except ValueError: pass
        else: raise AssertionError("Проверка пропустила отсутствие наконечника в PDF")
    for n,rb,rp,rr in [(8,25,48,4),(6,28,45,4),(4,24,42,4)]:
        holes=[(rp*cos(i*tau/n),rp*sin(i*tau/n)) for i in range(n)]
        diameters=dict(original["diameters"],outer=120,bore=2*rb,pcd=2*rp,holes=2*rr,hub=66)
        g=dict(original,diameters=diameters,hole_centers=holes)
        zones,tips=drawing(pdf,g)
        p,q,b,back=tips
        assert abs(hypot(p[0]-CX,p[1]-CY)-rp)<.01
        assert all(hypot(p[0]-CX-x,p[1]-CY+y)>rr for x,y in holes)
        assert any(abs(hypot(q[0]-CX-x,q[1]-CY+y)-rr)<.01 for x,y in holes)
        assert back[1]==BACK and rb<abs(back[0]-SX)<60 and abs(abs(back[0]-SX)-rp)>rr
        assert abs(b[0]-SX)==rb and BACK-g["total"]<b[1]<BACK
        assert check(pdf,g,(zones,tips))["release_allowed"] is False
        for wrong in [((CX+rp,CY),q,b,back),(p,q,b,(SX-rp,BACK)),(p,q,(SX-rb,BACK+1),back)]:
            try: check(pdf,g,(zones,wrong))
            except ValueError: pass
            else: raise AssertionError("Принята выноска в отверстии или вне материала")
print("Сохранённый лист и 3 массива проверены. Выноски на пустоту отклонены.")
