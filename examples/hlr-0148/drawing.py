import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,ANGLE,YSEC
from sheet_style import S,U,CAP
from reportlab.pdfbase import pdfmetrics
from form1_layout import form1
from form1_mass import check_mass
from centerlines import center_segments
from roughness_symbol import general_finish
def F(p):return(145+2*p[0],115-2*p[1])
def G(p):return(450+p[0],85-p[1])
def A(p):return(145+2*p[0],269-2*p[1])
def B(p):return(450+2*p[0],269-2*p[1])
def C(p):return(145+p[0],315-p[1])
def law(x):return .01*(x+10)**2-16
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
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0148','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,along,direction):
 x,y=p;u,v=along;dx,dy=direction
 s.line((x-3*u,y-3*v),(x+3*u,y+3*v),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y-12*dy+2,t,7)
def arc_length(x):
 def ant(q):z=.02*(q+10);return (z*math.sqrt(1+z*z)+math.asinh(z))/.04
 return 2*(ant(x)-ant(-50))
def inverse(t):
 lo,hi=-50,32
 for i in range(52):
  q=(lo+hi)/2
  if arc_length(q)<t:lo=q
  else:hi=q
 return (lo+hi)/2
def curved_center(s,mutation=None):
 length=arc_length(32)
 for (a,_),(b,_) in center_segments((0,0),(length,0)):
  nn=max(1,int((b-a)/.45));pts=[F((x,law(x))) for x in [inverse(a+(b-a)*i/nn) for i in range(nn+1)]]
  for p,q in zip(pts,pts[1:]):s.line(p,q,.2 if mutation!='track_center' else .6)
def fmt(x):return f'{x:.2f}'.rstrip('0').rstrip('.').replace('.',',')
def scaled_heading(s,x,y,label,suffix):
 a=pdfmetrics.stringWidth(label,"Drawing",7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,"Drawing",3.5*U/CAP)/U;left=x-(a+2+b)/2
 s.text(left,y,label,7,False);s.text(left+a+2,y,suffix,3.5,False)
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,g,a,b,c)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0148 - Плита с криволинейным пазом')
 w=lambda key,v,m:m if mutation==key else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,g,G);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');outline(s,c['full'],C);hatch(s,c,C)
 # True outline and profile location. Width measured vertically, not normal.
 s.leader(F((50/math.sqrt(2),50/math.sqrt(2))),(240,29),(278,29),w('outer','⌀100±0,1','⌀101±0,1'))
 s.vd(171,97,133,145,145,w('bore','⌀18','⌀19'),dev=('+0,018' if mutation!='bore_dev' else '+0,021',''))
 s.hd(145,209,226,115,115,w('end','32±0,1','33±0,1'))
 curved_center(s,mutation)
 # Axes and coordinate orientation.
 s.center((38,115),(252,115),anchors=[(145,115)]);s.center((145,8),(145,222),anchors=[(145,115)])
 s.center((395,85),(505,85),anchors=[(450,85)]);s.center((450,30),(450,140),anchors=[(450,85)])
 s.text(139,109,'О',3.5);s.line((145,115),(158,115),.22);s.arrow(158,115,1,0);s.text(157,108,'X',3.5)
 s.line((145,115),(145,102),.22);s.arrow(145,102,0,-1);s.text(151,104,'Y',3.5)
 # Actual section traces for x=0,30 and the offset diagonal through holes 1/3.
 for x,yt,yb,t in [(145,11,220,'А'),(205,30,211,'Б')]:
  for y in (yt,yb):cut_mark(s,(x,y),t,(0,1),(-1,0))
 theta=math.radians(ANGLE);ux,uy=math.cos(theta),math.sin(theta);u=(ux,-uy);dr=(-uy,-ux)
 for sg in (-1,1):
  xx=sg*55*ux-YSEC*uy;yy=sg*55*uy+YSEC*ux
  cut_mark(s,F((xx,yy)),'В',u,dr)
 # Hole ID labels tied to exact centres. Coordinates table controls positions.
 for x,y,*_ in R['nominal']['holes']:
  px,py=F((x,y));s.center((px-10,py),(px+10,py),anchors=[(px,py)]);s.center((px,py-10),(px,py+10),anchors=[(px,py)])
  px,py=G((x,-y));s.center((px-7,py),(px+7,py),anchors=[(px,py)]);s.center((px,py-7),(px,py+7),anchors=[(px,py)])
 for tip,bend,end,t in [(F((-24,22)),(82,59),(66,59),'1'),(F((30,26)),(219,51),(237,51),'2'),(F((26,-29)),(215,187),(232,187),'3'),(F((-28,-28)),(74,188),(58,188),'4')]:
  s.leader(tip,bend,end,t if mutation!='swap_holes' or t not in ('1','3') else ('3' if t=='1' else '1'))
 s.leader(G((13/math.sqrt(2),13/math.sqrt(2))),(489,60),(527,60),w('cb','⌀26±0,1','⌀27±0,1'))
 scaled_heading(s,450,25,'Г','(1:1)');s.line((280,269),(280,258),.22);s.arrow(280,258,0,-1);s.text(289,267,'Г',7)
 # Law and nominal stations. All derived table coordinates are marked reference; controlling law in TT.
 s.text(445,143,w('law','Yц = 0,01(X+10)×(X+10)-16','Yц = 0,02(X+10)×(X+10)-16'),3.5)
 xs=[330,390,450,510,585];ys=[151+7*j for j in range(12)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 stations=[-45,-40,-30,-20,-10,0,10,20,30,32]
 rows=[('X*','Yц*','Y-*','Y+*')]+[(fmt(x),fmt(law(x)),fmt(law(x)-3),fmt(law(x)+3)) for x in stations]
 for j,row in enumerate(rows):
  for i,t in enumerate(row):
   if mutation=='station' and j==4 and i==2:t='-17'
   s.text((xs[i]+xs[i+1])/2,ys[j+1]-1.6,t,3.3)
 # True A/B sections: groove width by Y, depth and central counterbore depth.
 s.text(145,237,'А-А',w('small_label',7,4));s.text(450,237,'Б-Б',7)
 s.vd(34,241,269,45,45,w('height','14±0,1','15±0,1'))
 s.hd(109,121,231,241,241,w('width','6±0,1','7±0,1'),short=True)
 s.leader(A((-15,9)),(98,280),(66,280),w('depth','Гл. 5±0,1','Гл. 6±0,1'))
 s.leader(A((11,3)),(190,282),(228,282),w('cb_depth','Гл. 3±0,1','Гл. 4±0,1'))
 s.line(B((0,9)),(475,281),.22);v=(B((0,9))[0]-475,B((0,9))[1]-281);m=math.hypot(*v);s.arrow(*B((0,9)),v[0]/m,v[1]/m);s.rough(475,281,w('groove_ra','3,2','6,3'))
 # C-C diagonal true section at 1:1 through both different counterbores.
 scaled_heading(s,145,293,'В-В','(1:1)')
 t1=-24*ux+22*uy;t3=26*ux-29*uy
 s.leader(C((t1+5,11)),(96,291),(59,291),w('h1_depth','Гл. 3±0,1','Гл. 4±0,1'))
 s.leader(C((t3-6,4)),(189,325),(226,325),w('h3_depth','Гл. 4±0,1','Гл. 5±0,1'))
 # Centre axes in sections on real central bore.
 s.center((145,238),(145,276),anchors=[(145,255)])
 # Hole coordinate table from O in main view; D only actual counterbores.
 xx=[24,56,94,132,170,208,248,283,318];yy=[334+9*j for j in range(6)]
 for x in xx:s.line((x,yy[0]),(x,yy[-1]),.22)
 for y in yy:s.line((xx[0],y),(xx[-1],y),.22)
 rows=[('Отв.','X','Y','d','D','Сторона','Разрез','Допуск d'),('1','-24','22','6','10','верх','В-В','±0,05'),('2','30','26','5','-','-','Б-Б','±0,05'),('3','26','-29','7','12','низ','В-В','±0,05'),('4','-28','-28','5','-','-','-','±0,05')]
 for j,row in enumerate(rows):
  for i,t in enumerate(row):
   if mutation=='hole_address' and j==3 and i==1:t='25'
   s.text((xx[i]+xx[i+1])/2,yy[j+1]-2,t,3.3)
 s.text(25,389,'* Размеры для справок.',3.5,False)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 for y,t in [(314,'1. Парабола Yц по формуле; откл. Yц ±0,1 мм.'),(320,'2. Ширина паза 6 по Y, не по нормали; края Yц±3.'),(326,'3. Паз открыт слева до наружного контура.'),(332,'4. Координаты отверстий от О; X, Y, D: ±0,1 мм.'),(338,'5. Ra 1,6 — стенка центрального отверстия.'),(344,'6. Ra 3,2 — стенки и дно паза; неуказанные ±0,2 мм.'),(350,'7. Неуказанные углы ±1°. Посадки не подтверждены.'),(356,'8. Учебная геометрия. Не для производства.')]:s.text(405,y,t,3.1,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display'])
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0148.step',ROOT/'SPURV-0148.pdf')
