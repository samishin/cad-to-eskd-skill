"""Civil fixture: actual STEP, cut-only vs full cut and opposite direction."""
from pathlib import Path
import sys,json,hashlib,math,tempfile,argparse
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import cadquery as cq,fitz
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from section_geometry import cut_projection,hlr,closed_loops
U=72/25.4
def make(p):
    # Civil locating fixture: base plate, rear upright and through mounting hole.
    s=cq.Solid.makeBox(80,60,12).fuse(cq.Solid.makeBox(20,20,24,cq.Vector(8,0,12)))
    s=s.cut(cq.Solid.makeCylinder(5,14,cq.Vector(40,30,-1))).clean()
    cq.exporters.export(s,str(p))
def lines(data):return data['sharp']+data['silhouette']
def maxy(ps):return max(y for row in ps for x,y in row)
def near(a,b,t=.00001):return abs(a-b)<t
def render(p,view,cut,rev):
    pdfmetrics.registerFont(TTFont('OSIFONT','/usr/share/fonts/truetype/osifont/osifont-italic.ttf'))
    c=canvas.Canvas(str(p),pagesize=(420*U,297*U),invariant=True)
    c.setFont('OSIFONT',5*U);c.drawString(20*U,282*U,'Геометрическая проверка: вид, разрез и сечение')
    c.setFont('OSIFONT',3.3*U);c.drawString(20*U,271*U,'Учебный пример. Масштаб 1:1. Не рабочий чертеж.')
    def draw(polys,origin,width=.6):
        c.setLineWidth(width*U)
        for q in polys:
            for a,b in zip(q,q[1:]):c.line((origin[0]+a[0])*U,(origin[1]+a[1])*U,(origin[0]+b[0])*U,(origin[1]+b[1])*U)
    def hatched(loops,origin):
        c.saveState();path=c.beginPath()
        for row in loops:
            path.moveTo((origin[0]+row[0][0])*U,(origin[1]+row[0][1])*U)
            for x,y in row[1:]:path.lineTo((origin[0]+x)*U,(origin[1]+y)*U)
            path.close()
        c.clipPath(path,stroke=0,fill=0,fillMode=0);c.setLineWidth(.22*U)
        for k in range(-50,150,4):c.line((origin[0]+k)*U,origin[1]*U,(origin[0]+k+40)*U,(origin[1]+40)*U)
        c.restoreState()
    for title,o,geo,loops in [('Вид сверху',(25,172),lines(view),None),
                            ('Сечение А-А',(150,195),cut['section'],closed_loops(cut['section'])),
                            ('Разрез А-А',(275,195),lines(cut['full']),closed_loops(cut['section'])),
                            ('Обратное направление (сравнение)',(150,83),lines(rev['full']),closed_loops(rev['section']))]:
        if loops:hatched(loops,o)
        draw(geo,o);c.setFont('OSIFONT',4*U);c.drawString(o[0]*U,(o[1]-13)*U,title)
    # Trace on actual support top view, marks labelled A/B to opposite sides.
    c.setLineWidth(.6*U)
    for x in (18,112):
        c.setLineWidth(.6*U);c.line((x-3)*U,202*U,(x+3)*U,202*U)
        c.setLineWidth(.22*U);c.line(x*U,213*U,x*U,202*U)
        path=c.beginPath();path.moveTo(x*U,202*U);path.lineTo((x-1)*U,205.5*U);path.lineTo((x+1)*U,205.5*U);path.close();c.drawPath(path,stroke=0,fill=1)
        c.setFont('OSIFONT',4*U);c.drawString((x-5)*U,215*U,'А')
    c.setFont('OSIFONT',3.3*U)
    c.drawString(23*U,242*U,'Плоскость Y=30; стрелки А направлены вниз')
    c.drawString(20*U,37*U,'У сечения нет стойки за плоскостью; в разрезе А-А она видна.')
    c.drawString(20*U,28*U,'В обратном направлении стойка удалена вместе с ближней половиной.')
    c.showPage();c.save()
def main(OUT):
    step=OUT/'fixture.step';make(step)
    s=cq.importers.importStep(str(step)).val()
    # +Y observer and xdir -X => +Z projected up, coordinates negative X.
    # Choose xdir +X for +Y: local "up" is -Z; use -Y observer instead on mirrored fixture?
    # Explicitly choose observer +Y with xdir -X, then translate projected
    # coordinates by +80 for readability; no change in topology.
    a=cut_projection(s,1,30,1,(-1,0,0))
    b=cut_projection(s,1,30,-1,(1,0,0))
    v=hlr(s,(0,0,1),(1,0,0))
    assert near(maxy(a['section']),12) and near(maxy(lines(a['full'])),36)
    assert near(maxy(b['section']),12) and near(maxy(lines(b['full'])),12)
    assert abs(a['remaining_volume_mm3']+b['remaining_volume_mm3']-s.Volume())<1e-4
    def shift(ps):return [[(x+80,y) for x,y in row] for row in ps]
    a['section']=shift(a['section']);a['full']={k:shift(q) for k,q in a['full'].items()}
    assert len(closed_loops(a['section']))==2 and len(closed_loops(b['section']))==2
    pdf=OUT/'section-vs-cut.pdf';render(pdf,v,a,b)
    # direct check in PDF view zone: back top edge from real x=8..28 -> local x=52..72 at z=36.
    with fitz.open(str(pdf)) as d:
        p=d[0]
        def ink(x,y):
            q=fitz.Rect((x-.3)*U,(297-y-.3)*U,(x+.3)*U,(297-y+.3)*U);px=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=q,colorspace=fitz.csGRAY,alpha=False);return min(px.samples)<100
        assert all(ink(275+x,231) for x in (54,58,62,66,70))
        assert not any(ink(150+x,231) for x in (54,58,62,66,70))
        assert not any(ink(150+x,119) for x in (10,14,18,22,26))
    negatives=[]
    for args in [(1,100,1,(-1,0,0)),(1,30,1,(0,1,0)),(1,30,0,(1,0,0))]:
        try:cut_projection(s,*args)
        except ValueError:negatives.append(str(args))
        else:raise AssertionError('invalid section accepted')
    result={'section_height_mm':12,'full_cut_height_mm':36,'reverse_cut_height_mm':12,'negative_rejected':negatives,'step_sha256':hashlib.sha256(step.read_bytes()).hexdigest(),'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'release_allowed':False,'drawings_added':0}
    (OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path);a=p.parse_args()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False);main(a.out)
    else:
        with tempfile.TemporaryDirectory() as td:main(Path(td))
