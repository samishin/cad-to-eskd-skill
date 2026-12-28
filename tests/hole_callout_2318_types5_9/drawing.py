"""One educational A3 fragment: actual HLR and explicit symbolic inner threads."""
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
U=72/25.4;W,H=420,297
FONT='/usr/share/fonts/truetype/osifont/osifont-italic.ttf'
f=FT(FONT);CAP=f['glyf'][f.getBestCmap()[ord('H')]].yMax/f['head'].unitsPerEm
P=lambda p:(120+2*p[0],190-2*p[1])
SHELVES={'H5':((90,215),(30,215)),'H6':((210,224),(160,224)),'H7':((330,215),(390,215)),'H8':((80,55),(25,55)),'H9':((340,55),(395,55))}
def hlr(solid):
 a=HLRBRep_Algo();a.Add(solid.wrapped);a.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1),gp_Dir(1,0,0))));a.Update();a.Hide()
 q=HLRBRep_HLRToShape(a).VCompound();assert not q.IsNull();return cq.Shape.cast(q).Edges()
def label(q):
 t=q['type']
 if t==9:return '⌀'+str(q['d1_mm'])+'/⌀'+str(q['d2_mm'])+'×'+str(q['l3_mm'])+'×'+str(q['phi_deg'])+'°'
 z=q['thread']['designation']
 if t==5:return z
 if t==6:return z+'×'+str(q['thread']['l2_full_mm'])+'-'+str(q['l1_mm'])+'/'+str(q['l4_mm'])+'×'+str(q['alpha_deg'])+'°'
 if t==7:return z+'×'+str(q['thread']['l2_full_mm'])
 return z+'/⌀'+str(q['d2_mm'])+'×'+str(q['phi_deg'])+'°'
def render(step,pdf,mutation=None):
 s=cq.importers.importStep(str(step)).val();pdfmetrics.registerFont(TTFont('Drawing',FONT));c=canvas.Canvas(str(pdf),pagesize=(W*U,H*U),invariant=True,initialFontName='Drawing');c.setTitle('Учебный фрагмент: отверстия 5–9')
 p=lambda q:(q[0]*U,(H-q[1])*U)
 def line(a,b,w=.22):c.setLineWidth(w*U);c.line(*p(a),*p(b))
 def circle(q,r,w=.6,fill=False):c.setLineWidth(w*U);c.circle(*p(q),r*U,stroke=int(not fill),fill=int(fill))
 def arc(q,r,w=.22,extent=270):
  x,y=p(q);r*=U;c.setLineWidth(w*U);c.arc(x-r,y-r,x+r,y+r,startAng=45,extent=extent)
 def txt(x,y,t,k=3.5,center=True):
  c.setFont('Drawing',k*U/CAP);(c.drawCentredString if center else c.drawString)(*p((x,y)),t)
 # HLR outlines from actual geometry; suppress just the ordinary chamfer rim H6.
 # Inner smooth cylinder radius remains visible, and nominal major is separate conditional decoration.
 for e in hlr(s):
  if e.geomType()=='CIRCLE':
   v=e.Center();r=e.radius();ordinary=math.dist((v.x,v.y),(45,15))<1e-5 and abs(r-4.5)<1e-5
   if ordinary and mutation!='show_ordinary_chamfer':continue
   circle(P((v.x,v.y)),2*r)
  elif e.geomType()=='LINE':
   a,b=e.startPoint(),e.endPoint();line(P((a.x,a.y)),P((b.x,b.y)),.6)
  else:raise ValueError('unsupported HLR geometry')
 labels={q['id']:label(q) for q in R['holes']}
 if mutation=='swap_labels':labels['H5'],labels['H8']=labels['H8'],labels['H5']
 if mutation=='swap_thread_drill':labels['H6']='M8×1-6H×14-10/1×45°'
 if mutation=='blind_vertex_depth':labels['H6']='M8×1-6H×10-16,1/1×45°'
 if mutation=='wrong_chamfer_text':labels['H6']='M8×1-6H×10-14/1,5×45°'
 if mutation=='missing_thread_class':labels['H7']='M12×1×12'
 if mutation=='wrong_cs_angle_text':labels['H8']='M10×1-6H/⌀14×45°'
 if mutation=='wrong_compound_order':labels['H9']='⌀6/⌀12×90°×2'
 if mutation=='threaded_type9':labels['H9']='M6×1-6H/⌀12×2×90°'
 for q in R['holes']:
  id=q['id'];x,y=P(q['center_mm']);rmax=2*max(q.get('d2_mm',0),q.get('minor_model_mm',q.get('d1_mm')),q.get('thread',{}).get('major_mm',0))/2
  if 'thread' in q:
   r=q['thread']['major_mm'] # scale 2:1, so paper radius = nominal diameter
   if not (mutation=='missing_major_arc' and id=='H7'):
    arc((x,y),r,.6 if mutation=='thick_major_arc' and id=='H5' else .22,360 if mutation=='full_major_circle' and id=='H5' else 270)
  line((x-rmax-2,y),(x+rmax+2,y));line((x,y-rmax-2),(x,y+rmax+2))
  bend,end=SHELVES[id];anchor=(x+rmax,y) if mutation=='edge_not_axis' and id=='H8' else (x,y)
  line(anchor,bend);line(bend,end)
  if not (mutation=='missing_dot' and id=='H6'):circle(bend if mutation=='reversed_dot' and id=='H7' else anchor,.35,fill=True)
  txt((bend[0]+end[0])/2,bend[1]-1.5,labels[id])
 txt(210,14,'СПУРВ — упрощённые размеры отверстий, типы 5–9',5)
 txt(210,23,'Учебный фрагмент, вид сверху, 2:1',3.5)
 txt(22,250,'ГОСТ 2.318-81, пп. 2–4; ГОСТ 2.311-68. Продольные разрезы по осям отсутствуют.',3.5,False)
 txt(22,260,'Резьба условная: в STEP гладкая цилиндрическая модель; класс, шаг и длина — из учебного задания.',3.5,False)
 txt(22,270,'Тип 9 — нерезьбовое отверстие. Материал, общие допуски и технология не заданы.',3.5,False)
 txt(22,280,'Не для производства.',3.5,False)
 c.save()
if __name__=='__main__':render(ROOT/'educational.step',ROOT/'educational.pdf')
