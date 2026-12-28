import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from local_roughness_shelf import draw_local
from reportlab.pdfbase import pdfmetrics
def F(p):return (45+2*p[0],90-2*p[1])
def T(p):return (45+2*p[0],200-2*p[1])
def A(p):return (320+2.5*p[0],120-2.5*p[1])
def B(p):return (245+2.5*p[0],130-2.5*p[1])
def C(p):return (245+2.5*p[0],253-2.5*p[1])
def G(p):return (440+4*p[0],260-4*p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 for l in g['smooth']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.22)
def hatch(s,g,fn,skip=False,label_gap=None):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for l in loops:
  p=[fn(q) for q in l];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if label_gap is not None:
  x0,y0,x1,y1=label_gap;gap=s.c.beginPath()
  # Keep the original material clip intact; independent even-odd exclusion of only the glyph clearance.
  for a,b,c,d in ((0,0,594,420),(x0,y0,x1,y1)):
   gap.moveTo(*s.p(a,b));gap.lineTo(*s.p(c,b));gap.lineTo(*s.p(c,d));gap.lineTo(*s.p(a,d));gap.close()
  s.c.clipPath(gap,stroke=0,fill=0,fillMode=0)
 if not skip:
  for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for l in loops:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0178','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,d):
 x,y=p;dx,dy=d;s.line((x+3*dy,y-3*dx),(x-3*dy,y+3*dx),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y-12*dy+2,t,7)
def rough_lead(s,tip,bend,ra):
 s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def scaled_heading(s,x,y,t,suffix):
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
 s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def center(s,p,rx=12,ry=9):
 x,y=p;s.center((x-rx,y),(x+rx,y),anchors=[p]);s.center((x,y-ry),(x,y+ry),anchors=[p])
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,c,g)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0178 - Палец эксцентричный с упором');w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);afn=(lambda p:(320+3*p[0],120-3*p[1])) if mutation=='scale3_A' else A;outline(s,a['full'],afn);hatch(s,a,afn,mutation=='omit_A_hatch');hatch(s,b,B,mutation=='omit_B_hatch',None if mutation in ('old_B_hatch','old_both_O_hatch') else (239.8,121.5,244.3,128.4));hatch(s,c,C,label_gap=None if mutation in ('old_C_hatch','old_both_O_hatch') else (238.8,244.5,243.3,251.4))
 if mutation=='B_full_view':outline(s,b['full'],B)
 if mutation=='C_full_view':outline(s,c['full'],C)
 outline(s,g,G)
 scaled_heading(s,425,48,'А-А',w('scale_label','(2,5:1)','(3:1)'));scaled_heading(s,245,82,w('wrong_B','Б-Б','В-В'),'(2,5:1)');scaled_heading(s,245,183,'В-В','(2,5:1)');scaled_heading(s,440,187,'Г','(4:1)')
 # Main: overall and two actual shoulder-to-shoulder chain lengths.
 s.hd(45,185,28,58,78,w('length_dim','70±0,2','71±0,2'))
 s.hd(45,61,42,58,58,w('head_length','8±0,1','9±0,1'))
 s.hd(61,89,42,58,74,w('square_length','14±0,1','15±0,1'))
 s.leader(F((29,7)),(132,62),(156,62),w('pin_d','⌀18±0,1','⌀19±0,1'))
 if mutation=='local_old_defect':rough_lead(s,F((14,8)),(85,57),'3,2')
 else:draw_local(s,'square','Ra '+w('square_ra','3,2','1,6'),{'local_other_surface':'other_surface','local_off_surface':'off_surface','local_float':'floating_V','local_merged':'merged_stroke','local_missing_shelf':'no_lower_shelf','local_dup_shelf':'duplicate_shelf','local_missing_arrow':'missing_arrow','local_wrong_arrow':'wrong_arrow','local_crossing':'extra_crossing','local_duplicate_leg':'extra_coincident_leg','local_wrong_method':'wrong_method'}.get(mutation))
 # Axial centerline follows the actual eccentric shaft, not the square center.
 for fn in (F,A):
  p0=fn((22,-2));p1=fn((70,-2));s.center((p0[0]-7,p0[1]),(p1[0]+5,p1[1]),anchors=[p0,p1]+([fn((58,-2))] if fn==A else []))
 s.center((81,194),(191,194),anchors=[(89,194),(161,194),(185,194)])
 # True transverse circular hole in top view and notch/hole address marks.
 p0=T((58,3));s.center((p0[0],p0[1]-11),(p0[0],p0[1]+11),anchors=[p0]);
 if mutation=='duplicate_axis':s.center((p0[0]-11,p0[1]),(p0[0]+11,p0[1]),anchors=[p0])
 s.leader(T((60.5,3)),(184,177),(198,177),w('hole_d','⌀5±0,1','⌀6±0,1'))
 s.leader(T((38,8)),(111,224),(127,224),'1')
 s.leader(T((58,5.5)),(149,218),(164,218),'2')
 # All three true section traces and independent rightward normal projection.
 for x in (35,192):cut_mark(s,(x,194),'А',w('reverse_A',(0,-1),(0,1)))
 for x,l in ((73,'Б'),(53,'В')):
  for y in (160,240):cut_mark(s,(x,y),l,(-1,0))
 s.line((205,90),(190,90),.22);s.arrow(190,90,-1,0);s.text(211,86,'Г',7)
 # Longitudinal section through actual eccentric shaft axis and cross hole.
 s.hd(415,430,86,102.5,102.5,w('notch_width','6±0,1','7±0,1'))
 s.vd(423,102.5,112.5,415,415,w('notch_depth','4±0,1','5±0,1'))
 s.leader(A((69.5,6.5)),(515,84),(550,84),w('chamfer','1±0,1×45°','2±0,1×45°'))
 draw_local(s,'pin','Ra '+w('pin_ra','1,6','3,2'))
 s.center((465,95),(465,154),anchors=[(465,125)])
 # Square removed section, only true cross-section material.
 s.hd(225,265,94,110,110,w('square_af','16±0,1','17±0,1'))
 center(s,B((0,0)),28,28);s.text(242,126,'О',3.5)
 # True polygon stop cross-section with physical clipping plane.
 s.hd(210,280,202,213,228,w('head_w','28±0,1','29±0,1'))
 s.vd(292,213,278,265,280,w('head_h','26±0,1','27±0,1'))
 s.vd(198,253,278,210,210,w('head_offset','10±0,1','11±0,1'));s.hd(210,245,290,278,253,w('head_y','14±0,1','15±0,1'))
 s.leader(C((11,13)),(291,200),(325,200),w('clip','Срез 6±0,1×45°','Срез 7±0,1×45°'))
 center(s,C((0,0)),45,48);s.text(241,249,'О',3.5)
 # Actual right end HLR: two distinct centers, not a guessed concentric circle.
 center(s,G((0,0)),16,12);center(s,G((3,-2)),11,10)
 s.text(433,255,'О',3.5);s.text(460,274,w('wrong_center','О1','О2'),3.5)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 xs=[26,113,185];ys=[272,282,292,302]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Элемент','X±0,1'),('1 Начало паза',w('notch_x','38','39')),('2 Ось отв.','58')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 xs=[26,91,138,185];ys=[320,330,340]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('О1 от О','Y±0,1','Z±0,1'),('О1',w('ecc_y','+3','+4'),w('ecc_z','-2','-3'))]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(313,'1. X от левого торца; О — центр квадрата, О1 — ось пальца.'),(321,'2. Y вправо, Z вверх на сечениях и виде Г.'),(329,'3. Паз 1 открыт сверху; глубина от наружной образующей пальца.'),(337,'4. Отв. 2 сквозное вдоль Z через ось О1; срез упора плоский.'),(345,'5. Ra 1,6 — цилиндр пальца; Ra 3,2 — четыре грани квадрата.'),(353,'6. Неуказанные ±0,2 мм, углы ±1°. Учебное задание. Не для производства.')]:
  s.text(405,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0178.step',ROOT/'SPURV-0178.pdf')
