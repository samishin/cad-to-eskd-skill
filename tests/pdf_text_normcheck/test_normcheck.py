"""Actual vector PDF text screen; no full standard claims."""
import sys,tempfile,json
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from pdf_text_normcheck import inspect,U
def render(p,variant):
    pdfmetrics.registerFont(TTFont('Diagnostic','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    c=canvas.Canvas(str(p),pagesize=(594*U,420*U),invariant=True)
    def t(x,y,v,size=3.5):
        c.setFont('Diagnostic',size*U/.73);c.drawString(x*U,(420-y)*U,v)
    for i,txt in enumerate(('10±0,1','20±0,2','50±0,3')):t(30+30*i,60,txt)
    t(100,50,'I' if variant=='roman' else 'Б',7)
    t(250,70,'I (5:1)' if variant=='roman' else 'Б (3:1)' if variant=='bad_scale' else 'Б (200:1)' if variant=='conditional_scale' else 'Б (2,5:1)' if variant=='decimal_scale' else 'Б (5:1)',5 if variant=='small_label' else 7)
    if variant=='slope_ratio':t(300,95,'3:8')
    x=30 if variant=='left_no_header' else 410
    if variant in ('wrong_header','valid_characteristics'):t(x,310,'Технические требования:')
    if variant=='valid_characteristics':t(410,290,'Техническая характеристика')
    t(x,325,'1. Неуказанные предельные отклонения: линейных ±0,2'+('' if variant=='missing_mm' else ' мм')+'.')
    t(x,333,'2. Заусенцы удалить.')
    c.save()
def main():
    variants={'valid':set(),'roman':{'ROMAN_IMAGE_LABEL'},'wrong_header':{'TT_HEADER_NO_CHARACTERISTICS'},'valid_characteristics':set(),'missing_mm':{'TT_LINEAR_UNIT_NOT_IN_LINE'},'left_no_header':{'TT_LEFT_LOWER_POSITION'},'small_label':{'IMAGE_LABEL_SIZE_RATIO'},'bad_scale':{'IMAGE_SCALE_OUTSIDE_GOST_SERIES'},'conditional_scale':{'IMAGE_SCALE_CONDITIONAL_ENLARGEMENT'},'decimal_scale':set(),'slope_ratio':set()}
    results=[]
    with tempfile.TemporaryDirectory() as td:
        for v,expect in variants.items():
            p=Path(td)/(v+'.pdf');render(p,v);found={f['code'] for f in inspect(p)};assert found==expect,(v,found,expect)
            results.append({'case':v,'flags':sorted(found)})
    positive=ROOT/'examples/hlr-0065/SPURV-0065.pdf'
    assert not inspect(positive)
    results.append({'case':'actual 0065 corrected PDF','flags':[]})
    print(json.dumps({'cases':results,'scope':'selected text screening; not full review'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
