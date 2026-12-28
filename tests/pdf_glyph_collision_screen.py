"""The screen recognizes actual glyph ink, not text bounding boxes."""
import sys,tempfile
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from pdf_glyph_collision_screen import screen
U=72/25.4
def draw(path,kind):
    pdfmetrics.registerFont(TTFont('DiagnosticGlyph','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    c=canvas.Canvas(str(path),pagesize=(210*U,148*U),invariant=True,initialFontName='DiagnosticGlyph')
    c.setFont('DiagnosticGlyph',5*U)
    if kind!='no-text':c.drawString(40*U,80*U,'28±0,1')
    y=82 if kind=='crossing' else 72
    c.setLineWidth(.3*U);c.line(38*U,y*U,70*U,y*U)
    if kind=='mask':
        c.setFillColorRGB(1,1,1);c.rect(40*U,79*U,10*U,6*U,stroke=0,fill=1)
    c.save()
def main():
    with tempfile.TemporaryDirectory() as td:
        for kind,state in [('clear','NO_SELECTED_INK_OVERLAP'),('crossing','REVIEW_SELECTED_INK_OVERLAP'),('no-text','UNKNOWN_UNSUPPORTED'),('mask','UNKNOWN_UNSUPPORTED')]:
            p=Path(td)/(kind+'.pdf');draw(p,kind);r=screen(p);print(kind,r['state'],r.get('reason',''));assert r['state']==state,r
        p=ROOT/'examples/hlr-0240/SPURV-0240.pdf';r=screen(p);assert r['state']=='NO_SELECTED_INK_OVERLAP' and r['all_text_runs']==102,r
if __name__=='__main__':main()
