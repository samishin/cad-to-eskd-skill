"""Reproducible diagnostic PDF, not a new working drawing."""
import sys,json,hashlib
from pathlib import Path
import fitz
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from pdf_dimension_terminators import check,verify,U
OUT=ROOT/'verification/dimension-terminators'
OUT.mkdir(exist_ok=True,parents=True)
pdfmetrics.registerFont(TTFont('Diagnostic','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
W,H=210,148
def render(path,mut=''):
    c=canvas.Canvas(str(path),pagesize=(W*U,H*U),invariant=True)
    def line(a,b,width=.22):
        c.setStrokeColorRGB(0,0,0);c.setLineWidth(width*U);c.line(a[0]*U,(H-a[1])*U,b[0]*U,(H-b[1])*U)
    def circle(x,y,r):
        c.setLineWidth(.6*U);c.circle(x*U,(H-y)*U,r*U)
    def txt(x,y,s,h=3.5):
        c.setFont('Diagnostic',h*U/.73);c.drawCentredString(x*U,(H-y)*U,s)
    def tri(x,y,sign):
        p=c.beginPath();p.moveTo(x*U,(H-y)*U)
        p.lineTo((x-sign*3)*U,(H-y+0.65)*U);p.lineTo((x-sign*3)*U,(H-y-0.65)*U);p.close()
        c.setFillColorRGB(0,0,0);c.drawPath(p,fill=1,stroke=0)
    def mask(x1,y1,x2,y2):
        c.setFillColorRGB(1,1,1);c.rect(x1*U,(H-y2)*U,(x2-x1)*U,(y2-y1)*U,fill=1,stroke=0);c.setFillColorRGB(0,0,0)
    # One-arrow diameter, two concentric actual circles. Ø30 is the inner.
    circle(39,44,20)
    if mut!='missing_inner_contour':circle(39,44,15)
    target=24 if mut=='mirror' else 59 if mut=='wrong_circle' else 54
    start=44 if mut=='mirror' else 39 if mut=='at_center' else 40 if mut in ('before_center','isolated_extension') else 34
    line((start,44),(target,44))
    if mut=='isolated_extension':line((34,44),(37,44))
    tri(target,44,-1 if mut in ('reverse_diameter','mirror') else 1)
    txt(31 if mut=='mirror' else 47,41,'Ø15' if mut=='half_diameter' else 'Ø30')
    # Tiny step: both arrow tails outside, tips on extension lines.
    for x in (100,103):line((x,24),(x,48),.6)
    line((85,48),(100,48),.6);line((103,48),(120,48),.6)
    line((100,24),(103,24),.6);line((85,48),(85,58),.6);line((120,48),(120,58),.6);line((85,58),(120,58),.6)
    for x in (100,103):
        if mut!='no_witness_extension' or x!=103:line((x,24),(x,12),.22)
    y=16
    for a,b in ([(100,103)] if mut=='no_extension' else [(99,104)] if mut=='short_extension' else [(91,112)]):
        line((a,y),(b,y))
    tri(100,y,-1 if mut=='reverse_step' else 1);tri(103,y,-1)
    txt(101.5,12,'3')
    # Broken silhouette with both ends shown; whole dimension continuous.
    a,b,y=30,180,112
    for x in (a,b):line((x,80),(x,95),.6);line((x,95),(x,115))
    # Long shaft simplified, visible break lines.
    for v in (80,95):
        line((a,v),(99,v),.6);line((111,v),(b,v),.6)
    for x in (99,111):
        line((x,80),(x+2,85),.22);line((x+2,85),(x-2,90),.22);line((x-2,90),(x,95),.22)
    if mut=='broken_dimline':
        line((a,y),(101,y));line((109,y),(b,y))
    else:line((a,y),(b,y))
    tri(a,y,-1);tri(b,y,1);txt(105,109,'150' if mut=='visual_length' else '220')
    if mut=='white_mask_arrow':mask(50.5,43.2,54.1,44.8)
    if mut=='white_mask_line':mask(72,111.4,80,112.6)
    txt(105,137,'Учебный фрагмент, не рабочий чертёж',3)
    c.save()
S=[
 dict(kind='broken_diameter',target_id='inner_circle',y=44,window=[30,62],center=39,radius=15,scale=1,side=1,text='Ø30',label_bbox=[37,35,57,42],contour_witnesses=[[54,44],[39,29]]),
 dict(kind='external_step',target_id='step_3mm',y=16,window=[88,115],ends=[100,103],scale=1,text='3',label_bbox=[94,6,109,13],contour_witnesses=[[100,24],[103,24]]),
 dict(kind='broken_object_length',target_id='length_220',y=112,window=[27,183],ends=[30,180],true_length=220,text='220',label_bbox=[94,103,116,110],contour_witnesses=[[30,95],[180,95]])]
def main():
    variants=['','mirror','wrong_circle','missing_inner_contour','at_center','before_center','isolated_extension','reverse_diameter','half_diameter','no_extension','short_extension','no_witness_extension','reverse_step','broken_dimline','visual_length','white_mask_arrow','white_mask_line']
    results=[]
    for mut in variants:
        p=OUT/((mut or 'valid')+'.pdf');render(p,mut)
        specs=[dict(S[0],side=-1,label_bbox=[21,35,41,42],window=[17,47],contour_witnesses=[[24,44],[39,29]]) if mut=='mirror' else S[0],*S[1:]]
        m=dict(schema=1,scope='addressed-horizontal-dimensions',pdf_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),specifications=specs)
        if mut in ('','mirror'):(OUT/((mut or 'valid')+'.json')).write_text(json.dumps(m,indent=2,ensure_ascii=False))
        r=[t['errors'] for t in verify(p,m)['targets']]
        accepted=not any(r);results.append(dict(case=mut or 'valid',accepted=accepted,errors=r,pdf_sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
        print(mut or 'valid',r)
        assert accepted==(mut in ('','mirror'))
    # A manifest for one actual PDF is not proof of any other PDF.
    try:verify(OUT/'wrong_circle.pdf',json.loads((OUT/'valid.json').read_text()))
    except ValueError as exc:assert 'revision' in str(exc)
    else:raise AssertionError('revision mismatch passed')
    (OUT/'report.json').write_text(json.dumps({'scope':'addressed diagnostic, no STEP/production verification','specifications':S,'cases':results},indent=2,ensure_ascii=False))
if __name__=='__main__':main()
