"""Addressed center-line gaps; actual PDF vector witnesses. Not automatic OCR."""
from pathlib import Path
import tempfile,sys,json
import fitz
from reportlab.pdfgen.canvas import Canvas
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from centerlines import center_segments,center_segments_with_breaks,check_cross
U=72/25.4
A=(10,40);B=(100,40);C=(30,40);BOX=(60,36,70,44)
def segments(a=A,b=B,anchors=(C,),box=(BOX,)):
    return center_segments_with_breaks(a,b,anchors=anchors,break_boxes=box)
def verify(pdf):
    with fitz.open(pdf) as d:
        page=d[0];check_cross(page,C)
        paths=[(v[1].x/U,v[2].x/U) for p in page.get_drawings() for v in p['items'] if v[0]=='l' and abs(v[1].y/U-40)<.01 and abs(v[2].y/U-40)<.01]
        assert all(max(x,y)<=59.71 or min(x,y)>=70.29 for x,y in paths),'axis enters measured text box with margin'
        assert any(max(x,y)<60 and max(x,y)>50 for x,y in paths) and any(min(x,y)>70 and min(x,y)<80 for x,y in paths),'unnecessary full-axis deletion'
def render(pdf,variant):
    c=Canvas(str(pdf),pagesize=(115*U,90*U),invariant=True);c.setLineWidth(.2*U)
    def line(p,q):c.line(p[0]*U,(90-p[1])*U,q[0]*U,(90-q[1])*U)
    base=segments() if variant=='good' else center_segments(A,B,anchors=[C]) if variant=='restore' else [s for s in segments() if s[1][0]<50]
    for p,q in base:line(p,q)
    for p,q in center_segments((30,20),(30,60),anchors=[C]):line(p,q)
    # This rotated label's declared box is deliberately conservative; the
    # actual 0132 is independently checked by source-separated glyph masks.
    c.saveState();c.translate(65*U,(90-42)*U);c.rotate(90);c.setFont('Helvetica',8);c.drawString(0,0,'12');c.restoreState();c.save()
def main():
    report={'positive':[],'negative':[],'release_allowed':False}
    assert segments(box=())==center_segments(A,B,anchors=[C])
    for a,b,anchor,box in [(A,B,C,BOX),((10,10),(10,100),(10,30),(6,60,14,70)),((10,10),(100,100),(30,30),(60,60,70,70))]:
        segs=segments(a,b,(anchor,),(box,))
        assert segs and any(p[0]<=anchor[0]<=q[0] and p[1]<=anchor[1]<=q[1] for p,q in segs)
        report['positive'].append({'a':a,'b':b,'box':box,'strokes':len(segs)})
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'good.pdf';render(p,'good');verify(p);report['positive'].append('physical_pdf')
        for m in ['restore','oversized_gap']:
            p=Path(td)/(m+'.pdf');render(p,m)
            try:verify(p)
            except AssertionError:report['negative'].append(m)
            else:raise AssertionError(m+' accepted')
    for b in [(29,38,31,42),(9,38,11,42),(99,38,101,42),(60,44,70,36)]:
        try:segments(box=(b,))
        except ValueError:report['negative'].append(b)
        else:raise AssertionError(b)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
