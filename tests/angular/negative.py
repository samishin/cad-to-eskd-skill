"""Re-render via source generators, then reject actual changed vector/text PDF.
Synthetic two-tier angular limit stack is explicitly independent of 0083/0086."""
from pathlib import Path
import tempfile,sys,subprocess,json
from functools import lru_cache
import fitz
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import audit
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
# Cache read-only BRep witness for these exact unchanged STEP files in this run.
audit.cad_slots=lru_cache(None)(audit.cad_slots);audit.cad_tabs=lru_cache(None)(audit.cad_tabs)
cases={}
def reject(name,fn,*args,**kwargs):
    try:fn(*args,**kwargs)
    except ValueError as exc:
        cases[name]=str(exc);print(name,str(exc),flush=True)
    else:raise AssertionError('accepted wrong case: '+name)
# In fresh process to avoid same-named module collisions.
snippet=r"""
import sys
from pathlib import Path
import drawing
S=drawing.S; name=sys.argv[1]
if name in ('arc_radius','arc_center'):
    old=S.arc
    def arc(self,x,y,r,start,extent,w=.23):
        if (x,y,r)==(145,242,69):
            if name=='arc_radius':r-=3
            else:x+=2
        return old(self,x,y,r,start,extent,w)
    S.arc=arc
elif name=='reverse_angular_arrow':
    old=S.arrow
    def arrow(self,x,y,dx,dy):
        if abs(x-214)<.0001 and abs(y-242)<.0001:dx,dy=-dx,-dy
        return old(self,x,y,dx,dy)
    S.arrow=arrow
elif name in ('wrong_angle_sign','repeat_nominal','wrong_direction','wrong_tab_radius','wrong_angle_tolerance'):
    old=S.text
    def text(self,x,y,t,*args,**kwargs):
        if name=='wrong_angle_sign' and t=='60°±0,5°':t='60°+0,5°'
        if name=='wrong_direction' and 'против часовой стрелки' in t:t=t.replace('против часовой стрелки','по часовой стрелке')
        if name=='wrong_tab_radius' and t=='3±0,1' and y>70 and y<74 and x>530:t='2±0,1'
        if name=='wrong_angle_tolerance' and t=='210°±0,5°':t='210°±1°'
        old(self,x,y,t,*args,**kwargs)
        if name=='repeat_nominal' and t=='60°±0,5°':old(self,x,y-6,t,*args,**kwargs)
    S.text=text
drawing.render(Path(sys.argv[2]),Path(sys.argv[3]),mutation=name if name in ('wrong_pitch','swapped_tab_leader') else None)
"""
def stack_render(path,case):
    U=audit.U
    pdfmetrics.registerFont(TTFont('D','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    s=canvas.Canvas(str(path),pagesize=(90*U,50*U),invariant=True)
    s.setFont('D',3.5*U);s.drawString(22*U,26*U,'60°')
    if case=='symmetric_correct':
        s.drawString(30*U,26*U,"±10'");s.showPage();s.save();return
    s.setFont('D',2.5*U)
    hi,lo="+10'","-20'";hiy,loy=28.1,25.35
    if case=='swap_tiers':hi,lo=lo,hi
    if case=='same_level':loy=hiy
    if case=='missing_unit':hi='+10'
    if case=='wrong_stack_sign':lo="+20'"
    if case=='symmetric_stacked':lo="-10'"
    if case=='zero_printed':lo="0°"
    s.drawString(30*U,hiy*U,hi);s.drawString((42 if case=='same_level' else 30)*U,loy*U,lo)
    s.showPage();s.save()
def check_stack(pdf,expected_symmetric=False):
    with fitz.open(pdf) as d:
        p=d[0];ss=[s for s,di in audit.spans(p)]
        if expected_symmetric:
            # MuPDF merges adjacent same-font/same-baseline glyph runs; one span itself
            # establishes equal size and baseline. Separate runs also supported.
            combined=[s for s in ss if s['text'].replace(' ','')=="60°±10'"]
            if len(combined)==1:return
        nominal=[s for s in ss if s['text']=='60°'];audit.require(len(nominal)==1,'STACK_NOMINAL')
        n=nominal[0]
        if expected_symmetric:
            z=[s for s in ss if s['text']=="±10'"];audit.require(len(z)==1 and abs(z[0]['size']-n['size'])<.01 and abs(z[0]['origin'][1]-n['origin'][1])<.01,'SYMMETRIC_SAME_HEIGHT')
            return
        z=[s for s in ss if s['text']=="+10'"];l=[s for s in ss if s['text']=="-20'"]
        audit.require(len(z)==len(l)==1,'STACK_SIGN_VALUE_UNIT')
        z,l=z[0],l[0]
        audit.require(z['origin'][1]<n['origin'][1]<l['origin'][1] and abs(z['origin'][0]-l['origin'][0])<.05,'STACK_UPPER_LOWER_VERTICAL')
        audit.require(z['size']<n['size'] and l['size']<n['size'],'STACK_TIER_GLYPH_SIZE')
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td)
    suites=[('0083',audit.audit83,['wrong_pitch','wrong_angle_sign','arc_radius','arc_center','reverse_angular_arrow','repeat_nominal']),
            ('0086',audit.audit86,['wrong_direction','wrong_tab_radius','wrong_angle_tolerance','swapped_tab_leader'])]
    for sid,fn,names in suites:
        directory=ROOT/'examples'/f'hlr-{sid}';step=directory/f'SPURV-{sid}.step'
        for name in names:
            out=tmp/(name+'.pdf')
            subprocess.run([sys.executable,'-c',snippet,name,str(step),str(out)],cwd=directory,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            reject(name,fn,step,out)
        reject(sid+'_old_layout',fn,step,BASE/f'legacy-negative-{sid}.pdf')
    for valid,symmetric in (('stack_correct',False),('symmetric_correct',True)):
        p=tmp/(valid+'.pdf');stack_render(p,valid);check_stack(p,symmetric)
        # Positive synthetic fixtures are disposable.
    for name in ('swap_tiers','same_level','missing_unit','wrong_stack_sign','symmetric_stacked','zero_printed'):
        p=tmp/(name+'.pdf');stack_render(p,name);reject(name,check_stack,p)
# Result goes to stdout; source files remain read-only.
print(json.dumps({'accepted_stack_examples':2,'rejected':cases},ensure_ascii=False,indent=2))
