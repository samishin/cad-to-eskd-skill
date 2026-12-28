"""One A2: front/plan and two actual cuts through distinct ribs and blind holes."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import general_finish
NAME='Опора ребристая с уклонами'
def F(p):return(48+2*p[0],148-2*p[1])
def T(p):return(48+2*p[0],310-2*p[1])
def A(p):return(340+2*p[0],148-2*p[1])
def B(p):return(340+2*p[0],280-2*p[1])
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,rib,wrong=False,wrong_rib=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for row in loops:
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 # Longitudinal rib is actual material; exclude only its triangular region from hatch.
 if not wrong_rib:
  r=[fn(q) for q in rib];path.moveTo(*s.p(*r[0]))
  for q in r[1:]:path.lineTo(*s.p(*q))
  path.close()
 if not wrong:
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
  s.c.restoreState()
 for row in loops:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
 for a,b in zip(rib,rib[1:]):s.line(fn(a),fn(b),.6)
def mark(s,x,y,t,direction):
 s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-5 if x<140 else x+5,y-direction*11,t,7)
def table(s,co,ys,rows):
 for x in co:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((co[0],y),(co[-1],y),.22)
 for j,row in enumerate(rows):
  for i,t in enumerate(row):
   x=(co[i]+co[i+1])/2;y=ys[j]+8
   if isinstance(t,tuple):s.dtext(x,y,t[0],dev=(t[1],''))
   else:s.text(x,y,t,3.3)
def render(step,pdf,mutation=None):
 v=lambda k,a,b:b if k==mutation else a
 solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0192 - '+NAME)
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);cut(s,a,A,[(6,8),(32,8),(32+20*math.tan(math.pi/45),28)],mutation=='hatch_A',mutation=='hatch_rib_A');outline(s,b['full'],B);cut(s,b,B,[(94,8),(74,8),(74-16*math.tan(math.pi/45),24)],mutation=='hatch_B',mutation=='hatch_rib_B')
 # Nominal dimensions on the front and top.
 s.hd(48,248,166,148,148,v('base_x','100±0,1','101±0,1'))
 s.vd(31,72,148,128,48,v('height','38*','39*'))
 s.vd(37,132,148,48+16*math.tan(math.pi/60),48,v('base_h','8±0,1','9±0,1'))
 s.vd(31,190,310,48,48,v('base_y','60±0,1','61±0,1'))
 # Distinct geometry surfaces, not claimed foundry processes. Four sides each.
 s.leader(F((100-4*math.tan(math.pi/60),4)),(266,139),(293,139),v('base_id','К1','К2'))
 s.leader(F((74-13*math.tan(math.pi/45),21)),(231,91),(256,91),'К2')
 # Reference pad on true top edge.
 s.leader(F((53,38)),(170,55),(196,55),'П')
 # Holes and rib IDs on actual footprint. 
 for i,(x,y,d) in enumerate(((47,29,6),(61,41,8)),1):
  cx,cy=T((x,y));r=d;s.center((cx-r-4,cy),(cx+r+4,cy),anchors=[(cx,cy)]);s.center((cx,cy-r-4),(cx,cy+r+4),anchors=[(cx,cy)])
  bend,end=((108,235),(86,235)) if i==1 else ((196,208),(221,208))
  sign=-1 if i==1 else 1;s.leader((cx+sign*r/math.sqrt(2),cy-r/math.sqrt(2)),bend,end,str(2 if mutation=='hole_address' and i==1 else i))
 for i,x,y,bend,end in ((1,17,32,(70,236),(56,236)),(2,85,39,(235,246),(250,246))):
  s.leader(T((x,y)),bend,end,v('rib_id','Р1','Р2') if i==1 else 'Р2')
 for x in (43,254):
  mark(s,x,252,'А',1 if mutation=='cut_direction' else -1);mark(s,x,228,'Б',-1)
 # Actual cuts, both through addressed blind holes and rib in longitudinal plane.
 s.text(440,54,'А-А',4 if mutation=='small_label' else 7);s.text(440,186,'Б-Б',7)
 s.hd(428,440,64,72,72,v('h1_d','⌀6','⌀7'),dev=(v('fit','+0,1','+0,2'),''))
 s.hd(454,470,196,204,204,v('h2_d','⌀8','⌀9'),dev=('+0,1',''))
 s.vd(560,72,100,440,440,v('h1_depth','14±0,1','15±0,1'))
 s.vd(560,204,238,470,470,v('h2_depth','17±0,1','18±0,1'))
 s.center((434,61),(434,107),anchors=[(434,72),(434,100)])
 s.center((462,193),(462,245),anchors=[(462,204),(462,238)])
 # True pad surface Ra, local on A, not guessed elsewhere.
 s.leader(A((63,38)),(487,62),(513,62),'');s.rough(513,62,v('pad_Ra','1,6','3,2'))
 # All independent level/size/origin parameters explicitly tabled. 
 s.text(164,325,'К2, П: X, Y от левого и переднего торцов К1; H от низа зоны',3.3)
 co=(28,54,94,134,174,214,254,296);ys=(330,342,354,366)
 table(s,co,ys,(('Зона','X','Y','Lx','Ly','H','4 уклона'),('К2',v('body_x','32','33'),'20','42','34','26',v('body_angle','4°','5°')),('П','40','25','28','24','4','—')))
 s.text(162,374,'Рёбра: X носка, Y начала, ширина по Y, H от К1',3.3)
 co=(28,65,112,159,206,254);ys=(378,390,402,414)
 table(s,co,ys,(('Ребро','X носка','Y начала','Ширина','H'),('Р1','6','24','8','20'),('Р2','94',v('rib2_y','39','40'),'10','16')))
 s.text(431,286,'Отверстия — X, Y от левого и переднего торцов К1, мм',3.3)
 co=(330,370,416,462,508);ys=(290,302,314,326)
 table(s,co,ys,(('Поз.','X','Y','Тип'),('1','47','29','Глух.'),('2','61','41','Глух.')))
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value=v('general_wrong_value','Ra 6,3','Ra 3,2'),brackets=(565,586,17),main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1)
 # TT above stamp; no invented material, allowance, foundry or machining method.
 for yy,txt in ((331,'* Размер для справок.'),(336,v('base_angle','1. К1: 4 уклона внутрь 3°±0,5° от вертикали.','1. К1: 4 уклона внутрь 4°±0,5° от вертикали.')),(341,'   К2: уклоны внутрь от вертикали. Линейные размеры'),(346,'   таблиц ±0,1 мм; угловые ±0,5°. Дно отв. плоское.'),(351,'2. Кромки отверстий притупить до 0,2 мм.'),(356,'3. Учебное задание: материал и способ не заданы. Не для производства.')):
  s.text(405,yy,txt,3.0,False)
 # Explicit manufacturing block in separate left empty zone above tables.

 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=NAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0192.step',ROOT/'SPURV-0192.pdf')
