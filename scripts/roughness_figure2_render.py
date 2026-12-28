"""Separate renderer: a controlled flat synthetic vector PDF, never mutates old Ra gate."""
from pathlib import Path
import math
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from fontTools.ttLib import TTFont as FT
from roughness_figure2_authority import validated,require
U=72/25.4
FONT=Path('/usr/share/fonts/truetype/osifont/osifont-italic.ttf')
CAP=FT(str(FONT));CAP=CAP['glyf'][CAP.getBestCmap()[ord('H')]].yMax/CAP['head'].unitsPerEm
H0=3.5
TITLE='УЧЕБНЫЕ ЗНАКИ. НЕ ЧЕРТЕЖ ДЕТАЛИ'
def fmt(v):return v.replace('.',',')
class Page:
    def __init__(self,path):
        pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(297*U,210*U),invariant=True,initialFontName='Drawing');self.c.setTitle('СПУРВ: знаки шероховатости, учебная проверка')
    @staticmethod
    def p(p):return (p[0]*U,(210-p[1])*U)
    def line(self,a,b,w=.3):
        self.c.setLineWidth(w*U);self.c.line(*self.p(a),*self.p(b))
    def circle(self,c,r,w):
        self.c.setLineWidth(w*U);self.c.circle(*self.p(c),r*U,stroke=1,fill=0)
    def curve(self,pts,w):
        self.c.setLineWidth(w*U);self.c.bezier(*(v for p in pts for v in self.p(p)))
    def text(self,p,t,h=3.5,center=False):
        self.c.setFont('Drawing',h*U/CAP);(self.c.drawCentredString if center else self.c.drawString)(*self.p(p),t)
    def arrow(self,t,d):
        n=math.hypot(*d);ux,uy=d[0]/n,d[1]/n;a=(t[0]-2.7*ux,t[1]-2.7*uy);b=(a[0]-.55*uy,a[1]+.55*ux);c=(a[0]+.55*uy,a[1]-.55*ux)
        p=self.c.beginPath();p.moveTo(*self.p(t));p.lineTo(*self.p(b));p.lineTo(*self.p(c));p.close();self.c.drawPath(p,stroke=0,fill=1)
    def finish(self):self.c.showPage();self.c.save()
def bracket(p,c,scale=1,mut=None):
    x,y=c;h=H0*scale;H=2.5*h;w=.3*scale;xl=x-H0*scale/math.sqrt(3);xr=x+H/math.sqrt(3)
    p.line((xl,y-h),c,w);p.line(c,(xr,y-H),w)
    if mut=='bracket_shelf':p.line((xr,y-H),(xr+4,y-H),w)
    if mut=='bracket_method':p.circle((x,y-2*h/3),h/3,w)
    a=xl-1.6*scale;b=xr+1.6*scale;top=y-H-.5*scale;bottom=y+.7*scale
    p.curve([(a,top),(a-2*scale,top+2.6*scale),(a-2*scale,bottom-2.6*scale),(a,bottom)],w)
    p.curve([(b,top),(b+2*scale,top+2.6*scale),(b+2*scale,bottom-2.6*scale),(b,bottom)],w)
def symbol(p,c,spec,scale=1,mut=None):
    x,y=c;method=spec['method'];par=dict(spec['parameter']);mode=par['mode']
    if mut=='parameter_swap':par['kind']='Rz' if par['kind']=='Ra' else 'Ra'
    if mut=='numeric_swap' and 'value'in par:par['value']='7.5'
    if mut=='converted_pair':par['kind']='Rz';par['value']='3.2'
    if mut=='method_swap':method={'not_set_by_designer':'remove_layer_required','remove_layer_required':'no_removal_required','no_removal_required':'not_set_by_designer'}[method]
    if mut=='range_inverted':par['upper'],par['lower']=par['lower'],par['upper']
    h=H0*scale;H=(3.5 if mode=='range' else 2.5)*h;w=.3*scale
    if mut=='wrong_h':h*=.7
    if mut=='wrong_H':H*=.48
    if mut=='thin_symbol':w*=.5
    k=math.tan(math.pi/3) if mut!='wrong_angle' else math.tan(math.pi/4)
    a=(x-h/k,y-h);b=(x+H/k,y-H)
    p.line(a,(x,y),w);p.line((x,y),b,w)
    if mut!='missing_shelf':p.line(b,(b[0]+24*scale,b[1]),w)
    if method=='remove_layer_required' and mut!='missing_bar' or mut=='extra_bar':
        bh=h*(.75 if mut=='bar_wrong_height' else 1);p.line((x-bh/k,y-bh),(x+bh/k,y-bh),w)
    if method=='no_removal_required' and mut!='missing_ring':
        r=h/3*(1.4 if mut=='ring_big' else 1);cc=(x+(1.6*scale if mut=='ring_detached' else 0),y-2*h/3+(2*scale if mut=='ring_at_apex' else 0))
        p.circle(cc,r,w)
    if mode=='range':
        if mut is None:
            require(max(pdfmetrics.stringWidth(fmt(par[k]),'Drawing',3.5*scale*U/CAP) for k in ('upper','lower'))<15*scale*U,'range text exceeds controlled shelf; reposition/extend with new contract')
        tx=b[0]+1.0*scale; yy=b[1]+6.35*scale
        if mut=='range_same_line':p.text((tx,b[1]+4.2*scale),par['kind']+' '+fmt(par['upper'])+' '+fmt(par['lower']),3.5*scale)
        else:
            p.text((tx,yy),par['kind'],3.5*scale);p.text((tx+8*scale,b[1]+4.2*scale),fmt(par['upper']),3.5*scale);p.text((tx+8*scale,b[1]+8.5*scale),fmt(par['lower']),3.5*scale)
    else:
        value=par['kind']+' '+fmt(par['value'])+(' min' if mode=='min' else '')
        if mut is None:require(pdfmetrics.stringWidth(value,'Drawing',3.5*scale*U/CAP)<22.5*scale*U,'parameter text exceeds controlled shelf; reposition/extend with new contract')
        p.text((b[0]+1*scale,b[1]+4.2*scale),value,3.5*scale)
def render(authority,path,mutation=None):
    a=validated(authority);p=Page(path)
    for x,y in [((20,5),(292,5)),((292,5),(292,205)),((292,205),(20,205)),((20,205),(20,5))]:p.line(x,y,.6)
    for e in a['contour']:p.line(e['start'],e['end'],.6)
    p.text((148.5,18),TITLE,3.5,True)
    # Calibrating linear dimension: actual x-span of synthetic fixture.
    xmin=min(q[k][0] for q in a['contour'] for k in ('start','end'));xmax=max(q[k][0] for q in a['contour'] for k in ('start','end'))
    y0=max(q[k][1] for q in a['contour'] for k in ('start','end'));y=y0+18
    for x in (xmin,xmax):p.line((x,y0),(x,y+2),.22)
    p.line((xmin,y),(xmax,y),.22);p.arrow((xmin,y),(-1,0));p.arrow((xmax,y),(1,0));p.text(((xmin+xmax)/2,y-1.6),f'{xmax-xmin:g}',3.5,True)
    for i,e in enumerate(a['locals']):
        sid=e['surface_id'];c=tuple(e['anchor']);spec=a['surfaces'][sid]['specification'];m=None;sc=1
        if mutation in ('parameter_swap','numeric_swap','converted_pair','extra_bar','wrong_angle','wrong_h','wrong_H','thin_symbol','missing_shelf') and i==0:m=mutation
        if mutation in ('method_swap','missing_bar','bar_wrong_height') and i==1:m=mutation
        if mutation in ('missing_ring','ring_detached','ring_big','ring_at_apex','range_inverted','range_same_line') and i==2:m=mutation
        if mutation=='anchor_shift' and i==0:c=(c[0]+10,c[1])
        if mutation=='local_address_swap' and i in (0,1):c=tuple(a['locals'][1-i]['anchor'])
        if mutation=='wrong_local_scale' and i==0:sc=1.5
        symbol(p,c,spec,sc,m)
    if mutation=='local_extra':symbol(p,(42,105),a['surfaces'][a['locals'][0]['surface_id']]['specification'])
    g=a['general']
    if g:
        sc=1 if mutation=='general_scale' else 1.5;c=tuple(g['anchor'])
        if mutation=='general_wrong_location':c=(c[0]-65,c[1])
        symbol(p,c,g['specification'],sc,'parameter_swap' if mutation=='general_swap_parameter' else None)
        if g['scope']=='remaining' and mutation!='bracket_missing':bracket(p,tuple(g['bracket_anchor']),1.5 if mutation=='bracket_scale' else 1,mutation)
        if g['scope']=='all' and mutation=='unexpected_bracket':bracket(p,(280,29))
    p.finish()
