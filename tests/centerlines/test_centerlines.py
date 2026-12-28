"""Actual PDF vector and raster control at known centres; diagnostic mutations."""
from pathlib import Path
import tempfile,sys,json,math
import fitz
from reportlab.pdfgen import canvas
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from centerlines import center_segments,check_cross,check_raster_cross
U=72/25.4
def draw(p,mutation=None):
    c=canvas.Canvas(str(p),pagesize=(90*U,90*U),invariant=True)
    for x,y,r in [(30,30,10),(25,66,3.5),(65,66,3.5)]:
        c.setLineWidth(.6*U);c.circle(x*U,(90-y)*U,r*U)
    def line(a,b):
        c.line(a[0]*U,(90-a[1])*U,b[0]*U,(90-b[1])*U)
    c.setLineWidth((.30 if mutation=='paper_030' else .31 if mutation=='too_thick' else .2)*U)
    for x,y,r in [(30,30,10),(25,66,3.5),(65,66,3.5)]:
        for i in [0,1]:
            a,b=((x-r-3,y),(x+r+3,y)) if i==0 else ((x,y-r-3),(x,y+r+3))
            if mutation=='legacy' and r==10:
                c.setDash([8*U,1.5*U,1.2*U,1.5*U]);line(a,b);c.setDash();continue
            if mutation=='small_dashed' and r<6:
                c.setDash([3*U,1*U,1.2*U,1*U]);line(a,b);c.setDash();continue
            if mutation=='missing_axis' and i==1 and r==10:continue
            if mutation=='shifted_center' and r==10:
                a=(a[0]+(1 if i else 0),a[1]+(0 if i else 1));b=(b[0]+(1 if i else 0),b[1]+(0 if i else 1))
            p=(x,y) if mutation!='shifted_center' or r!=10 else (x+(1 if i else 0),y+(0 if i else 1))
            solid=r<6 and mutation!='small_dashed'
            for q,z in center_segments(a,b,anchors=[p],solid=solid):line(q,z)
    c.save()
def verify(p):
    with fitz.open(str(p)) as d:
        page=d[0]
        rs=[check_cross(page,(30,30)),check_cross(page,(25,66),solid=True,radius=6.4),check_cross(page,(65,66),solid=True,radius=6.4)]
        assert all(check_raster_cross(page,xy) for xy in [(30,30),(25,66),(65,66)])
        return rs
def main():
    report={'positive':[],'negative':[],'manufacturing_release_allowed':False}
    for l,a in [(26,[13]),(146,[13,133]),(153,[76]),(12,[6]),(81,[32]),(200,[20,90,170]),(6,[])]:
        segs=center_segments((0,0),(l,0),anchors=[(p,0) for p in a])
        assert abs(segs[0][0][0])<1e-8 and abs(segs[-1][1][0]-l)<1e-8
        assert all(any(v[0]<p<w[0] for v,w in segs) for p in a)
        assert all(abs(n[0]-m[0]-1.5)<1e-6 for (_,m),(n,_) in zip(segs,segs[1:]))
        report['positive'].append({'length':l,'anchors':a,'strokes':len(segs)})
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);p=t/'good.pdf';draw(p);report['positive'].append({'actual_pdf':verify(p)})
        p=t/'paper.pdf';draw(p,'paper_030');report['positive'].append({'actual_paper_030_pdf':verify(p)})
        for m in ['legacy','missing_axis','shifted_center','small_dashed','too_thick']:
            p=t/(m+'.pdf');draw(p,m)
            try:verify(p)
            except AssertionError as e:report['negative'].append({'case':m,'reason':str(e)})
            else:raise AssertionError(m+' accepted')
        p=t/'mask.pdf';draw(p)
        with fitz.open(str(p)) as d:
            d[0].draw_rect(fitz.Rect(29.6*U,29.6*U,30.4*U,30.4*U),color=(1,1,1),fill=(1,1,1),overlay=True);q=t/'masked.pdf';d.save(q)
        try:verify(q)
        except AssertionError as e:report['negative'].append({'case':'white mask','reason':str(e)})
        else:raise AssertionError('white mask accepted')
    for xy in [(2,1),(-1,0),(20,0)]:
        try:center_segments((0,0),(10,0),anchors=[xy])
        except ValueError:report['negative'].append({'case':'invalid anchor','center':xy})
        else:raise AssertionError('bad anchor accepted')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
