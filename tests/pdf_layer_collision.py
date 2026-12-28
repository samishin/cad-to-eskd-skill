"""Real PDF fragments to test source-separated line/text masks, not corpus sheets."""
from pathlib import Path
import sys,tempfile,json
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import fitz
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pdf_layer_collision import review,U
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf'
pdfmetrics.registerFont(TTFont('Technical',FONT))
ZONE=[20,15,85,65]
def create(path,layer,case,mut=None):
    c=Canvas(str(path),pagesize=(115*U,90*U),invariant=True,initialFontName='Technical')
    c.setFont('Technical',4.8*U)
    if layer in ('text','full'):
        c.saveState();c.translate((50+(1 if mut=='shift_text' else 0))*U,45*U)
        if case=='rotated':c.rotate(90)
        c.drawCentredString(0,0,'Ø20   ±0,2' if case=='bbox_only' else 'Ø20±0,2');c.restoreState()
    if layer in ('stroke','full'):
        c.setLineWidth((.5 if mut=='wrong_width' else .2)*U)
        y=46.5 if case in ('collision','rotated') else 40
        if mut=='shift_stroke':y+=1
        if case=='rotated':
            c.line(49.5*U,28*U,49.5*U,62*U)
        elif case=='bbox_only':
            x=50+(pdfmetrics.stringWidth('Ø20','Technical',4.8*U)+pdfmetrics.stringWidth('   ','Technical',4.8*U)/2-pdfmetrics.stringWidth('Ø20   ±0,2','Technical',4.8*U)/2)/U
            c.line(x*U,45.4*U,x*U,48.2*U)
        else:c.line(30*U,y*U,70*U,y*U)
    if mut=='white_mask':
        c.setFillColorRGB(1,1,1);c.rect(30*U,40*U,40*U,8*U,stroke=0,fill=1)
    if mut=='extra_path':c.line(90*U,10*U,100*U,20*U)
    c.save()
def main(out):
    out.mkdir(exist_ok=False,parents=True);positive=[];negative=[]
    for case in ('collision','clear','rotated','bbox_only'):
        files=[out/(case+'-'+l+'.pdf') for l in ('full','text','stroke')]
        for p,l in zip(files,('full','text','stroke')):create(p,l,case)
        x=review(*files,zone_mm=ZONE)
        assert bool(x['overlap_pixels'])==(case in ('collision','rotated')),x
        if case=='bbox_only':
            with fitz.open(files[0]) as d:
                p=d[0];assert fitz.Rect(p.get_texttrace()[0]['bbox']).intersects(p.get_drawings()[0]['rect']) or fitz.Rect(p.get_texttrace()[0]['bbox']).contains(p.get_drawings()[0]['rect'].tl)
        positive.append({'case':case,**x})
    f,t,s=[out/('collision-'+l+'.pdf') for l in ('full','text','stroke')]
    with tempfile.TemporaryDirectory() as work:
        q=Path(work)/'bad.pdf'
        for l,m in [('text','shift_text'),('stroke','wrong_width'),('stroke','shift_stroke'),('full','white_mask'),('full','extra_path')]:
            create(q,l,'collision',m);args=[f,t,s];args[('full','text','stroke').index(l)]=q
            try:review(*args,zone_mm=ZONE)
            except ValueError as e:negative.append({'case':m,'reason':str(e)})
            else:raise AssertionError(m)
        for label,b,dpi in [('outside',[0,0,120,90],600),('empty_zone',[3,3,8,8],600),('excess_resolution',ZONE,1200),('bad_box',[30,30,30,50],600)]:
            try:review(f,t,s,zone_mm=b,dpi=dpi)
            except ValueError as e:negative.append({'case':label,'reason':str(e)})
            else:raise AssertionError(label)
    print(json.dumps({'positive':positive,'negative':negative,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
