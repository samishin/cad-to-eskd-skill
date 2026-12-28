from pathlib import Path
import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from roughness_symbol import general_finish,draw_symbol
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(145+2*p[0],97-2*p[1])
def G(p):return(441+2*p[0],96-2*p[1])
def A(p):return(145+2*p[0],231-2*p[1])
def B(p):return(441+2*p[0],231-2*p[1])
def C(p):return(145+2*p[0],312-2*p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 for l in g['smooth']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.22)
def hatch(s,g,fn,skip=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for l in loops:
  p=[fn(q) for q in l];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if not skip:
  for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for l in loops:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0139','volume_ref':'STEP, мм³','density_ref':'Учебное значение 2770 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'2770','display_unit':'кг','decimal_places':3}
def mark(s,x,y,t,direction):
 s.line((x-3,y),(x+3,y),.65);s.line((x,y-direction*8),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*11,t,7)
def hmark(s,x,y,t,direction):
 s.line((x,y-3),(x,y+3),.65);s.line((x-direction*8,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*12,y+2,t,7)
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,"rb").read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,g,a,b,c)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0139 - Фланец эллиптический')
 w=lambda key,v,m:m if mutation==key else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,g,G);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');outline(s,c['full'],C);hatch(s,c,C)
 # True external ellipse axes; boss axes located by table and dimensioned independently.
 s.hd(45,245,21,97,97,w('outer_a','100±0,2','101±0,2'))
 s.vd(30,31,163,145,145,w('outer_b','66±0,2','67±0,2'))
 s.hd(75,223,176,99,99,w('boss_a','74±0,2','75±0,2'))
 s.vd(267,53,145,149,149,w('boss_b','46±0,2','47±0,2'))
 s.center((37,97),(253,97),anchors=[(61,97),(145,97)]);s.center((145,25),(145,169),anchors=[(145,41),(145,97)])
 s.center((333,96),(549,96),anchors=[(357,96),(441,96)]);s.center((441,24),(441,168),anchors=[(441,96),(441,152)])
 s.text(140,90,'О',3.5);s.line((145,97),(158,97),.22);s.arrow(158,97,1,0);s.text(162,94,'X',3.5)
 s.line((145,97),(145,84),.22);s.arrow(145,84,0,-1);s.text(141,80,'Y',3.5)
 # Main section marks, per actual observers.
 for x in (37,253):
  mark(s,x,97,'А',-1);mark(s,x,115,'В',-1)
 for y in (27,166):hmark(s,145,y,'Б',-1)
 # Boss and hole ID marks: table refers to centre O on main view.
 for tip,bend,end,t in [(F((-42,0)),(56,76),(45,76),'1'),(F((43,-9)),(235,132),(248,132),'2'),(F((0,28)),(158,38),(174,38),'3'),(F((-18,-27)),(90,147),(78,147),'4'),(F((20,24)),(203,40),(216,40),'5')]:
  s.leader(tip,bend,end,t if mutation!='swap_holes' or t not in ('1','2') else ('2' if t=='1' else '1'))
 for x,y,*_ in R['nominal']['holes']:
  for fn,sign in ((F,1),(G,-1)):
   px,py=fn((x,sign*y))
   # hole axis cross local to actual bore, do not overwrite long centerline at shared axis.
   if abs(y)>1e-6:s.center((px-8,py),(px+8,py),anchors=[(px,py)])
   if abs(x)>1e-6:s.center((px,py-8),(px,py+8),anchors=[(px,py)])
 # window ID and explicit corner coding from coordinate signs, no guessed fillets.
 s.leader(F((22,3)),(177,88),(156,88),'Окно 1')
 s.leader(G((25,-3)),(508,112),(538,112),'Окно 2')
 s.leader(F((2+37/math.sqrt(2),-1+23/math.sqrt(2))),(218,60),(246,60),'Э2')
 s.leader(F((-50/math.sqrt(2),33/math.sqrt(2))),(61,48),(48,48),'Э1')
 s.text(441,17,'Г',7);s.line((290,228),(290,217),.22);s.arrow(290,217,0,-1);s.text(299,226,'Г',7)
 s.text(435,90,'О',3.5);s.line((441,96),(455,96),.22);s.arrow(455,96,1,0);s.text(459,94,'X',3.5)
 s.line((441,96),(441,109),.22);s.arrow(441,109,0,1);s.text(437,114,'Y',3.5)
 # actual A/B/C sections: independent thickness and step depths.
 s.text(145,186,'А-А',w('small_label',7,4));s.text(441,186,'Б-Б',7);s.text(145,264,'В-В',7)
 s.vd(34,207,231,45,45,w('base_h','12±0,1','13±0,1'))
 s.vd(255,191,231,223,245,w('total_h','20±0,1','21±0,1'))
 s.leader(A((23.5,4)),(180,242),(145,242),w('window_depth','Гл. 4±0,1','Гл. 5±0,1'))
 s.leader(A((-37,9)),(59,190),(28,190),w('cb1','Гл. 3±0,1','Гл. 4±0,1'))
 s.leader(B((32,2)),(523,238),(560,238),w('cb3','Гл. 2±0,1','Гл. 3±0,1'))
 s.leader(C((38.5,8)),(253,274),(286,274),w('cb2','Гл. 4±0,1','Гл. 5±0,1'))
 # Floor roughness on lower step addressed by true B-B, text upright.
 s.line(B((16,4)),(492,245),.22);s.arrow(*B((16,4)),-19/math.hypot(19,22),-22/math.hypot(19,22));s.rough(492,245,w('step_ra','3,2','6,3'))
 # Ellipse centre and window dimensions in author coordinate table.
 xs=[24,56,86,116,146,176,206,236,266,298];ys=[325,334,343,352]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Окно','X-','X+','Y-','Y+','R--','R+-','R++','R-+'),('1','-14','22','-10','14','4','6','3','5'),('2','-17','25','-13','17','7','9','6','8')]
 for j,row in enumerate(rows):
  for i,t in enumerate(row):
   if mutation=='win_r_table' and j==1 and i==5:t='5'
   s.text((xs[i]+xs[i+1])/2,ys[j+1]-2,t,3.3)
 xs2=[318,350,380,410,440,470,505,545,589];ys2=[257,266,275,284,293,302,311]
 for x in xs2:s.line((x,ys2[0]),(x,ys2[-1]),.22)
 for y in ys2:s.line((xs2[0],y),(xs2[-1],y),.22)
 rows2=[('Отв.','X','Y','d','D','Сторона','Разрез','Допуск d'),('1','-42','0','6','10','верх','А-А','±0,05'),('2','43','-9','5','9','верх','В-В','±0,05'),('3','0','28','5','8','низ','Б-Б','±0,05'),('4','-18','-27','4','-','-','-','±0,05'),('5','20','24','4','-','-','-','±0,05')]
 for j,row in enumerate(rows2):
  for i,t in enumerate(row):
   if mutation=='hole_address' and j==2 and i==1:t='42'
   if mutation=='hole_side' and j==3 and i==5:t='верх'
   s.text((xs2[i]+xs2[i+1])/2,ys2[j+1]-2,t,3.3)
 xs3=[24,70,120,170];ys3=[363,372,381,390]
 for x in xs3:s.line((x,ys3[0]),(x,ys3[-1]),.22)
 for y in ys3:s.line((xs3[0],y),(xs3[-1],y),.22)
 for j,row in enumerate([('Эллипс','Xц','Yц'),('Э1','0','0'),('Э2','2','-1')]):
  for i,t in enumerate(row):s.text((xs3[i]+xs3[i+1])/2,ys3[j+1]-2,w('boss_center_table','2','3') if j==2 and i==1 else t,3.3)
 # Physical x1.5 upper roughness sign (general).
 s.line((520.25,16),(524,22),.33);s.line((524,22),(530.75,10.3),.33);s.line((530.75,10.3),(560,10.3),.33);s.text(531.5,17.95,'Ra 6,3',3.5,False);s.text(565,17,'(',4);s.text(586,17,')',4);draw_symbol(s,(574,20))
 for y,t in [(317,'1. Координаты от О. X, Y, R и D: ±0,1 мм.'),(322.5,'2. R-- — угол X-, Y-; другие знаки аналогично.'),(328,'3. d и D — диаметры; d — сквозные отверстия.'),(333.5,'4. Ra 1,6 — стенки обоих контуров окна.'),(339,'5. Неуказанные ±0,2 мм, углы ±1°.'),(344.5,'6. Полуоси эллипсов параллельны X, Y.'),(350,'7. Учебная геометрия. Посадки не подтверждены.'),(355.5,'8. Не для производства.')]:s.text(405,y,t,3.1,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display'])
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0139.step',ROOT/'SPURV-0139.pdf')
