"""One A2 drawing with actual opposite face HLR and two true sections."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
NAME='Пластина фасонная поворотная'
def F(p):return(139+2.5*p[0],185-2.5*p[1])
def B(p):return(425+2.5*p[0],185-2.5*p[1])
def A(p):return(139+2.5*p[0],285-2.5*p[1])
def C(p):return(425+2.5*p[0],285-2.5*p[1])
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,wrong=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for row in loops:
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if not wrong:
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
  s.c.restoreState()
 for row in loops:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):
 return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0187','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def mark(s,x,y,t,direction):
 s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4 if x<140 else x+4,y-direction*11,t,7)
def render(step,pdf,mutation=None):
 v=lambda k,a,b:b if k==mutation else a
 solid=cq.importers.importStep(str(step)).val();f,b,a,c=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0187 - '+NAME)
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,b,B);outline(s,a['full'],A);cut(s,a,A,mutation=='hatch_A');outline(s,c['full'],C);cut(s,c,C,mutation=='hatch_B')
 # Three circle centers, coordinate axes and construction chord. The profile is fully defined by equal radius & equilateral center triangle.
 for x,y in ((-30,0),(30,0),(0,30*math.sqrt(3))):
  cx,cy=F((x,y));s.center((cx-6,cy),(cx+6,cy),anchors=[(cx,cy)]);s.center((cx,cy-6),(cx,cy+6),anchors=[(cx,cy)])
 for p,q in (((-30,0),(30,0)),((30,0),(0,30*math.sqrt(3))),((0,30*math.sqrt(3)),(-30,0))):
  s.center(F(p),F(q),anchors=[F(p),F(q)])
 s.hd(64,214,220,185,185,'60*')
 # radial leader vector goes through genuine defining circle center.
 tip=F((-30+60/math.sqrt(2),60/math.sqrt(2)));s.leader(tip,(193,56),(250,56),v('radius','3 дуги R60±0,1','3 дуги R61±0,1'))
 for i,(x,y,d) in enumerate(((2,20,12),(-16,9,6),(15,34,5)),1):
  cx,cy=F((x,y));r=1.25*d;s.center((cx-r-4,cy),(cx+r+4,cy),anchors=[(cx,cy)]);s.center((cx,cy-r-4),(cx,cy+r+4),anchors=[(cx,cy)])
  bend,end=((172,116),(195,116)) if i==1 else (((68,150),(54,150)) if i==2 else ((208,82),(233,82)))
  sign=-1 if i==2 else 1;s.leader((cx+sign*r/math.sqrt(2),cy-r/math.sqrt(2)),bend,end,str(3 if mutation=='hole_address' and i==2 else i))
 for x in (53,225):
  mark(s,x,135,'А',1 if mutation=='cut_direction' else -1);mark(s,x,162.5,'Б',-1)
 # Actual back view identified by label, no projection fiction.
 s.text(425,43,'В',7);s.line((87,318),(87,289),.22);s.arrow(87,289,0,-1);s.text(78,319,'В',7)
 for x,y,d in ((-2,20,20),(16,9,6),(-15,34,5)):
  cx,cy=B((x,y));r=1.25*d;s.center((cx-r-4,cy),(cx+r+4,cy),anchors=[(cx,cy)]);s.center((cx,cy-r-4),(cx,cy+r+4),anchors=[(cx,cy)])
 # Section A-A through hole1 & its bottom counterbore. Section B-B through hole2.
 s.text(139,236,'А-А',4 if mutation=='small_label' else 7);s.text(425,253,'Б-Б',7)
 s.hd(129,159,249,255,255,v('bore','⌀12','⌀13'),dev=(v('fit','+0,1','+0,2'),''))
 s.hd(119,169,308,285,285,v('cb_d','⌀20±0,1','⌀21±0,1'))
 s.vd(38,255,285,78,78,v('thickness','12±0,1','13±0,1'))
 s.vd(53,275,285,119,119,v('cb_depth','4±0,1','5±0,1'))
 s.center((144,246),(144,310),anchors=[(144,255),(144,285)])
 # Leader touching actual bottom counterbore's flat seat.
 s.leader((164,275),(211,296),(235,296),'');s.rough(211,296,v('local_Ra','1,6','3,2'))
 s.hd(377.5,392.5,308,285,285,v('h2_d','⌀6','⌀7'),dev=('+0,1',''))
 s.center((385,246),(385,310),anchors=[(385,255),(385,285)])
 # Coordinate table for all hole positions and the one diameter not dimensioned in section.
 s.text(145,324,'Отверстия: начало координат — середина нижней хорды, мм',3.4);s.text(145,332,'На главном виде +X вправо, +Y вверх',3.4)
 cols=(30,55,96,137,180,224,255);ys=(337,349,361,373,385)
 for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
 rows=(('Поз.','X±0,1','Y±0,1','Диаметр','Тип','Глубина'),('1','2','20','—','Сквоз.','—'),('2',v('h2_x','-16','-15'),'9','—','Сквоз.','—'),('3','15','34',v('h3_d','⌀5','⌀6'),'Сквоз.','—'))
 # only table hole3 diameter is stacked
 for j,row in enumerate(rows):
  for i,t in enumerate(row):
   x=(cols[i]+cols[i+1])/2;y=ys[j]+8
   if i==3 and j==3:s.dtext(x,y,t,dev=('+0,1',''))
   else:s.text(x,y,t,3.3)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value=v('general_wrong_value','Ra 6,3','Ra 3,2'),brackets=(565,586,17),main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1)
 for yy,txt in ((320,'* Размер для справок.'),(327,'1. Центры дуг — противоположные вершины;'),(334,'    контур из трех дуг по 60°, без скругления вершин.'),(341,'2. Отв. 1: расточка со стороны вида В. Кромки'),(348,'    отверстий притупить до 0,2 мм. Учебное задание.'),(355,'    Не для производства.')):
  s.text(405,yy,txt,3.15,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2,5:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0187.step',ROOT/'SPURV-0187.pdf')
