"""A3 actual PDF grid/label/ink and non-A3 rendering regression. No CAD."""
import sys,tempfile,hashlib
from pathlib import Path
from collections import Counter
import fitz
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from assembly_sheet import Sheet,U
from form1_layout import form1,verify_a3_auxiliary,verify_form1
FIELDS=dict(designation="СПУРВ.ТЕСТ",name="Плита",material="Сталь 45",scale="1:1",revision="01")
def make(path,w,h,format,*,legacy=None,aux=True,swap=False,stray=False):
    s=Sheet(path,w,h);s.rect(20,5,w-5,h-5,.6)
    if swap:
        old=s.c.drawCentredString
        def swapped(x,y,t):
            return old(x,y,{'Справ. №':'Перв. примен.','Перв. примен.':'Справ. №'}.get(t,t))
        s.c.drawCentredString=swapped
    form1(s,**FIELDS,page_format=format,auxiliary=aux,auxiliary_start_override=legacy)
    if stray:s.line((13,128),(13,142),.24)
    s.finish()
def check(p,required=True):
    with fitz.open(p) as d:return verify_a3_auxiliary(d[0],required=required)
def reject(p,code,required=True):
    try:check(p,required)
    except ValueError as e:assert str(e).startswith(code+':'),e
    else:raise AssertionError(code)
with tempfile.TemporaryDirectory() as td:
    t=Path(td)
    good=t/'correct.pdf';make(good,420,297,'А3')
    assert check(good)=={'state':'addressed_auxiliary_blocks','upper_start_mm':5.0,'lower_start_mm':147.0,'separation_mm':22.0,'cells_checked':7,'manufacturing_release_allowed':False}
    portrait=t/'portrait.pdf';make(portrait,297,420,'А3');assert check(portrait)['upper_start_mm']==128
    absent=t/'absent.pdf';make(absent,420,297,'А3',aux=False);assert check(absent,False)['state']=='absent_not_assessed';reject(absent,'PDF_FORM1_AUX_ABSENT')
    old=t/'old.pdf';make(old,420,297,'А3',legacy=78);reject(old,'PDF_FORM1_AUX_GRID')
    shifted=t/'shifted.pdf';make(shifted,420,297,'А3',legacy=6);reject(shifted,'PDF_FORM1_AUX_GRID')
    swapped=t/'swapped.pdf';make(swapped,420,297,'А3',swap=True);reject(swapped,'PDF_FORM1_AUX_TEXT')
    stray=t/'stray.pdf';make(stray,420,297,'А3',stray=True);reject(stray,'PDF_FORM1_AUX_DIVIDER')
    def mask(path,bbox):
        with fitz.open(good) as d:
            q=d[0];q.draw_rect(fitz.Rect(*[v*U for v in bbox]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(path)
    hidden=t/'hidden.pdf';mask(hidden,(9.8,23,12.7,47));reject(hidden,'PDF_FORM1_AUX_INK')
    hiddenline=t/'hiddenline.pdf';mask(hiddenline,(12.5,50,13.5,60));reject(hiddenline,'PDF_FORM1_AUX_INK')
    with fitz.open(good) as a,fitz.open(old) as b:
        assert Counter(w[4] for w in a[0].get_text('words'))==Counter(w[4] for w in b[0].get_text('words'))
        assert verify_form1(a[0],**FIELDS,page_format='А3',require_auxiliary=True)
    # No unrelated historical format change in this targeted migration.
    for fmt,w,h in [('А0',1189,841),('А1',841,594),('А2',594,420),('А4',210,297)]:
        a=t/'a.pdf';b=t/'b.pdf';make(a,w,h,fmt);make(b,w,h,fmt,legacy=78)
        assert a.read_bytes()==b.read_bytes(),('unrelated format bytes',fmt)
print('A3 positive 2, optional absence diagnostic, 7 negatives, non-A3 4 exact replay controls')
