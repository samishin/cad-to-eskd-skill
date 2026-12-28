from pathlib import Path
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from roughness_symbol import general_finish
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(48+2*p[0],36-2*p[1])
def G(p):return(331+2*p[0],180-2*p[1])
def A(p):return(48+2*p[0],280-2*p[1])
def B(p):return(331+2*p[0],280-2*p[1])
def C(p):return(47+p[0],410-p[1])
def D(p):return(294+p[0],410-p[1])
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
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0136','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7100 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7100','display_unit':'кг','decimal_places':3}
def mark(s,x,y,t,direction):
 s.line((x-3,y),(x+3,y),.65);s.line((x,y-direction*8),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*11,t,7)
def hmark(s,x,y,t,direction):
 s.line((x,y-3),(x,y+3),.65);s.line((x-direction*8,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*12,y+2,t,7)
def angled_dim(s,a,b,n,offset,txt):
 aa=(a[0]+n[0]*offset,a[1]+n[1]*offset);bb=(b[0]+n[0]*offset,b[1]+n[1]*offset)
 for p,q in [(a,aa),(b,bb)]:s.line(p,(q[0]+n[0]*2,q[1]+n[1]*2),.22)
 s.line(aa,bb,.22);v=(bb[0]-aa[0],bb[1]-aa[1]);m=math.hypot(*v);s.arrow(*aa,-v[0]/m,-v[1]/m);s.arrow(*bb,v[0]/m,v[1]/m);s.text((aa[0]+bb[0])/2,(aa[1]+bb[1])/2-2,txt,3.5)
def render(step,pdf,mutation=None):
 so=cq.importers.importStep(str(step)).val();f,g,a,b,c,d=views(so);s=S(pdf);s.c.setTitle('СПУРВ.0136 - Крышка двухкамерная')
 w=lambda key,v,m:m if mutation==key else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,g,G);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');hatch(s,c,C);hatch(s,d,D)
 # Main underside: dimensions and coordinate-table origin.
 s.hd(48,272,21,36,36,w('length','112±0,2','113±0,2'))
 s.vd(28,36,180,48,48,w('width','72±0,2','73±0,2'))
 s.text(53,32,'О',3.5);s.line((48,36),(62,36),.22);s.arrow(62,36,1,0);s.text(66,34,'X',3.5)
 s.line((48,36),(48,50),.22);s.arrow(48,50,0,1);s.text(53,51,'Y',3.5)
 # true section marks A, C, D on each side, B above/below.
 for x in (40,280):
  mark(s,x,108,'А',1)
  mark(s,x,52,'В',1)
  mark(s,x,164,'Г',-1)
 for y in (28,187):hmark(s,126,y,'Б',-1)
 # Address each pocket/elevation with a shelf reaching real edge.
 for tip,bend,end,label in [(F((10,-30)),(77,77),(88,77),'1'),(F((32,-23)),(125,68),(137,68),'2'),(F((102,-42)),(251,132),(263,132),'3'),(F((84,-46)),(216,143),(229,143),'4'),(F((59,-33)),(175,89),(187,89),'5')]:
  s.leader(tip,bend,end,label if mutation!='swap_labels' or label not in ('1','3') else ('3' if label=='1' else '1'))
 # centre crosses on actual bores viewed from bottom and top.
 for xy in ((15,8),(95,64)):
  for fn,sign in ((F,-1),(G,1)):
   x,y=fn((xy[0],sign*xy[1]));s.center((x-11,y),(x+11,y),anchors=[(x,y)]);s.center((x,y-11),(x,y+11),anchors=[(x,y)])
 # Opposite view Д; directed from section A looking down.
 s.text(443,24,'Д',7);s.line((307,194),(307,205),.22);s.arrow(307,205,0,1);s.text(313,196,'Д',7)
 # Real exterior boss and bore sizes on top view.
 for tip,bend,end,t in [(G((15,15.5)),(350,131),(322,131),w('boss1','⌀15±0,1','⌀16±0,1')),(G((15,11)),(380,151),(415,151),w('hole1','⌀6±0,05','⌀7±0,05')),(G((15,13)),(378,137),(417,137),w('cb1','⌀10±0,1','⌀11±0,1')),(G((95,56)),(537,83),(570,83),w('boss2','⌀16±0,1','⌀17±0,1')),(G((95,60)),(547,60),(579,60),w('hole2','⌀8±0,05','⌀9±0,05')),(G((95,58)),(545,72),(579,72),w('cb2','⌀12±0,1','⌀13±0,1'))]:
  s.leader(tip,bend,end,t)
 # Coordinate table addresses for boss centres and rib centre.
 for tip,bend,end,t in [(G((15,8)),(380,175),(398,175),'6'),(G((95,64)),(540,36),(552,36),'7'),(G((39,49)),(412,92),(428,92),'8')]:s.leader(tip,bend,end,t)
 # Rib dimensions true from rotated rectangle, angular construction as actual arc.
 rt=math.radians(25);u=(math.cos(rt),-math.sin(rt));n=(-u[1],u[0]);o=G((39,49))
 P=lambda a,b:(o[0]+u[0]*a+n[0]*b,o[1]+u[1]*a+n[1]*b)
 angled_dim(s,P(-34,-6),P(34,-6),(-n[0],-n[1]),9,w('rib_length','34±0,2','35±0,2'))
 angled_dim(s,P(34,-6),P(34,6),u,10,w('rib_width','6±0,1','7±0,1'))
 s.center(P(-8,0),P(8,0),anchors=[o]);s.center(P(0,-8),P(0,8),anchors=[o]);s.line(o,(o[0]+32,o[1]),.22);s.arc(*o,24,0,w('rib_angle',25,27),.22);s.arrow(o[0]+24,o[1],0,1);s.arrow(o[0]+24*math.cos(rt),o[1]-24*math.sin(rt),-math.sin(rt),-math.cos(rt));s.text(o[0]+30,o[1]+13,w('rib_angle','25°±1°','27°±1°'),3.5)
 # A-A: depths of each pocket floor from bottom, link, outer step lengths/heights.
 s.text(160,198,'А-А',w('small_label',7,4));s.text(403,198,'Б-Б',7)
 s.hd(331,455,190,180,180,w('step','62±0,1','63±0,1'))
 s.vd(39,228,280,48,48,w('left_h','26±0,1','27±0,1'))
 s.vd(283,210,280,272,272,w('right_h','35±0,1','36±0,1'))
 s.line((68,280),(252,280),.22)
 for x,z,label,key in [(74,14,'14±0,1','depth1'),(110,19,'19±0,1','inner1'),(164,8,'8±0,1','link_depth'),(192,21,'21±0,1','depth2'),(214,26,'26±0,1','inner2')]:
  s.vd(x,280-2*z,280,x,x,w(key,label,str(z+1)+'±0,1'))
 
 # B-B: true rib height from upper plateau, repeat cavity depth not dimensioned.
 # Section includes a rib at x39; height 9 measured z26 to z35.
 s.vd(467,210,228,435,435,w('rib_h','9±0,1','10±0,1'))
 s.line((468,280),(487,290),.22);s.arrow(468,280,-.8849,-.4657);s.rough(487,290,w('base_ra','3,2','6,3'))
 # pocket and coordinate table. X/Y coordinates on underside from marked origin.
 xs=[24,48,88,128,168,208,248,303];ys=[294,300,306,312,318,324,330,336,342,348]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Эл.','X1','X2','Y1','Y2','Тип','Размеры'),('1','10','52','18','54','Карман','см. А-А'),('2','16','46','23','48','Уступ','см. А-А'),('3','66','102','20','55','Карман','см. А-А'),('4','74','94','26','46','Уступ','см. А-А'),('5','52','66','33','39','Канал','см. А-А'),('6','15','-','8','-','Бобышка','см. В-В'),('7','95','-','64','-','Бобышка','см. Г-Г'),('8','39','-','49','-','Ребро','см. Б-Б')]
 for j,row in enumerate(rows):
  for i,t in enumerate(row):
   if mutation=='table_address' and j==2 and i==1:t='17'
   s.text((xs[i]+xs[i+1])/2,ys[j+1]-1.6,t,3.3)
 # C/D sections 1:1; hole floors and boss heights addressed by dimensions.
 s.text(103,358,'В-В (1:1)',7);s.text(238,358,'Г-Г (1:1)',7)
 # C x=34+x, boss1 top (49,370). D x=282-x, boss2 top (187,363).
 s.vd(35,374,384,54.5,54.5,w('boss1_h','10±0,1','11±0,1'))
 s.leader(C((20,33)),(82,367),(120,367),w('cb1_depth','Гл. 3±0,1','Гл. 4±0,1'))
 s.vd(185,367,375,191,191,w('boss2_h','8±0,1','9±0,1'))
 s.leader(D((-89,39)),(225,365),(267,365),w('cb2_depth','Гл. 4±0,1','Гл. 5±0,1'))
 # General roughness and technical requirements above stamp.
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_stroke_override=w('rough_scale',.33,.22))
 s.c.setLineWidth(w('rough_scale',.33,.22)*U) # restore original TT text graphic state
 for y,t in [(322,'1. Координаты от О; глубины от нижней плоскости.'),(329,'2. Пред. откл. координат ±0,1 мм.'),(336,'3. Ra 1,6 — стенки сквозных отверстий.'),(343,'4. Ra 3,2 — донья карманов, уступов и канала.'),(350,'5. Неуказанные ±0,2 мм, углы ±1°.'),(357,'6. Учебная геометрия. Не для производства.')]:s.text(405,y,t,3.1,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display'])
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0136.step',ROOT/'SPURV-0136.pdf')
