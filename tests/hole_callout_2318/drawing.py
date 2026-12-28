"""One educational PDF fragment, actual OCCT HLR top view; no manufacturing drawing."""
from pathlib import Path
import math
import cadquery as cq
from OCP.HLRBRep import HLRBRep_Algo,HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from fontTools.ttLib import TTFont as FT
from geometry import R,ROOT
U=72/25.4
W,H=297,210
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf'
f=FT(FONT);CAP=f['glyf'][f.getBestCmap()[ord('H')]].yMax/f['head'].unitsPerEm
P=lambda p:(85+p[0],130-p[1])
SHELVES={'H1':((70,150),(25,150)),'H2':((220,150),(272,150)),'H3':((70,35),(25,35)),'H4':((220,35),(272,35))}
def hlr(solid):
    a=HLRBRep_Algo();a.Add(solid.wrapped);a.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1),gp_Dir(1,0,0))));a.Update();a.Hide()
    q=HLRBRep_HLRToShape(a).VCompound();assert not q.IsNull();return cq.Shape.cast(q).Edges()
def text(q):
    d1=str(q['d1_mm']);t=q['type']
    if t==1:return '⌀'+d1
    if t==2:return '⌀'+d1+'×'+str(q['l1_mm'])
    if t==3:return '⌀'+d1+'/⌀'+str(q['d2_mm'])+'×'+str(q['l3_mm'])
    return '⌀'+d1+'/⌀'+str(q['d2_mm'])+'×'+str(q['phi_deg'])+'°'
def render(step,pdf,mutation=None):
    s=cq.importers.importStep(str(step)).val();pdfmetrics.registerFont(TTFont('Drawing',FONT));c=canvas.Canvas(str(pdf),pagesize=(W*U,H*U),invariant=True,initialFontName='Drawing');c.setTitle('Учебный фрагмент: отверстия 1–4')
    p=lambda q:(q[0]*U,(H-q[1])*U)
    def line(a,b,w=.22):c.setLineWidth(w*U);c.line(*p(a),*p(b))
    def circle(a,r,w=.6,fill=False):c.setLineWidth(w*U);c.circle(*p(a),r*U,stroke=int(not fill),fill=int(fill))
    def txt(x,y,t,k=3.5,center=True):
        c.setFont('Drawing',k*U/CAP);(c.drawCentredString if center else c.drawString)(*p((x,y)),t)
    for e in hlr(s):
        if e.geomType()=='CIRCLE':v=e.Center();circle(P((v.x,v.y)),e.radius())
        elif e.geomType()=='LINE':
            a,b=e.startPoint(),e.endPoint();line(P((a.x,a.y)),P((b.x,b.y)),.6)
        else:raise ValueError('unsupported HLR geometry')
    labels={q['id']:text(q) for q in R['holes']}
    if mutation=='swap_labels':labels['H1'],labels['H2']=labels['H2'],labels['H1']
    if mutation=='wrong_blind_apex':labels['H2']='⌀8×12,4'
    if mutation=='wrong_cb_depth':labels['H3']='⌀5/⌀10×5'
    if mutation=='wrong_angle':labels['H4']='⌀7/⌀13×45°'
    if mutation=='wrong_cs_depth_instead_angle':labels['H4']='⌀7/⌀13×3'
    if mutation=='wrong_separator':labels['H3']='⌀5×⌀10×4'
    for q in R['holes']:
        id=q['id'];x,y=P(q['center_mm']);r=q.get('d2_mm',q['d1_mm'])/2
        # The main centre cross, extending beyond largest projected circle.
        line((x-r-2,y),(x+r+2,y));line((x,y-r-2),(x,y+r+2))
        bend,end=SHELVES[id];anchor=(x+r,y) if mutation=='edge_not_axis' and id=='H4' else (x,y)
        line(anchor,bend);line(bend,end)
        if not (mutation=='missing_dot' and id=='H2'):circle(anchor,.35,fill=True)
        txt((bend[0]+end[0])/2,bend[1]-1.5,labels[id])
    txt(148.5,12,'СПУРВ — упрощённые размеры отверстий',5)
    txt(148.5,20,'Учебный фрагмент, вид сверху, 1:1',3.5)
    txt(25,175,'ГОСТ 2.318-81, пп. 2–4, типы 1–4.',3.5,False)
    txt(25,183,'Продольные разрезы по осям отверстий отсутствуют.',3.5,False)
    txt(25,191,'Материал, допуски и технология не заданы. Не для производства.',3.5,False)
    c.save()
if __name__=='__main__':render(ROOT/'educational.step',ROOT/'educational.pdf')
