"""One A1, real projections and full sections; authored educational requirements."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
NAME=R['name']
def front(p):return (70+2*p[0],180-2*p[1])
def top(p):return (70+2*p[0],410-2*p[1])
def G(p):return (360+2*p[0],180-2*p[1])
def A(p):return (550+2*p[0],180-2*p[1])
def B(p):return (360+2*p[0],410-2*p[1])
def C(p):return (570+2*p[0],410-2*p[1])
def outline(s,g,fn):
 for line in g['sharp']+g['silhouette']:
  for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,wrong=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for row in loops:
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if wrong:path.rect(*s.p(685,163),10*U,6*U)
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
 s.c.restoreState();outline(s,g['full'],fn)
def mark(s,x,y,t,direction,label_offset=20):
 s.line((x-2.5,y),(x+2.5,y),.8);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*label_offset,t,7)
def mark_side(s,x,y,t,direction):
 s.line((x,y-2.5),(x,y+2.5),.8);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y+3,t,7)
def rough(s,tip,bend,value):
 s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
def axis_arc(s,wrong=False):
 # 90-degree centerline, actual tangent circular path, physical dash-dot rhythm.
 center=A((50,30));rr=36;length=rr*math.pi/2
 at=0.;k=0
 while at<length-1e-8:
  size=(9,2,1.3,2)[k%4];end=min(length,at+size)
  if k%4 in (0,2):s.arc(*center,rr if not wrong else 34,180+math.degrees(at/rr),math.degrees((end-at)/rr),.22)
  at=end;k+=1
 s.center((614,78),(614,120));s.center((650,156),(790,156))
ROWS=[('P1','32±0,1','34±0,1','—','Верхний вход'),
      ('P2','—','см. P1','12±0,1','Боковой вход'),
      ('М1','12±0,1','10±0,1','—','Крепёжное отв.'),
      ('М2','94±0,1','62±0,1','—','Крепёжное отв.')]
NOTES=['1. Координаты X, Y от левого и переднего торцов плана;',
       '    Z — от нижнего торца. Ось канала в плоскости Y=34 мм.',
       '2. Изогнутая часть канала касательна прямым участкам,',
       '    радиус задан по оси; размер Ø10 по всему каналу.',
       '3. Входные фаски крепёжных отверстий сверху (2 шт.).',
       '4. Материал указан для учебного задания; посадки и',
       '    нагрузка, герметичность и технология не подтверждены.',
       '5. Учебный лист. Не для производства.']
def render(step,pdf,mutation=None):
 s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+NAME)
 solid=cq.importers.importStep(str(step)).val();f,t,g,a,b,c=views(solid)
 s.rect(20,5,836,589,.6);outline(s,f,front);outline(s,t,top);outline(s,g,G);section(s,a,A,wrong=mutation=='wrong_hatch');section(s,b,B);section(s,c,C)
 s.text(432,64,'Г',7);s.text(666,31,'А–А' if mutation!='wrong_section_ref' else 'Б–Б',7 if mutation!='small_label' else 3.5);s.text(432,291,'Б–Б',7);s.text(642,291,'В–В',7)
 # True section trace marks on plan, and independent side-view arrow.
 for xx in (59,313):mark(s,xx,342,'А',-1 if mutation!='reverse_cut' else 1,13 if mutation=='old_section_A_label' else 20)
 for yy in (251,423):mark_side(s,134,yy,'Б',-1)
 for yy in (251,423):mark_side(s,250,yy,'В',-1)
 s.line((320,126),(309,126),.22);s.arrow(309,126,-1,0);s.text(326,118,'Г',7)
 # Principal body, pad, open step (actual extents).
 s.hd(70,286,206,180,180,'108±0,2' if mutation!='wrong_length' else '107±0,2')
 s.hd(286,302,206,174,174,'8±0,1',short=True)
 s.vd(38,100,180,70,70,'40±0,2');s.vd(51,84,100,94,94,'8±0,1')
 s.hd(70,94,49,100,84,'12±0,1')
 s.hd(94,178,63,84,84,'42±0,1')
 s.vd(35,266,410,70,70,'72±0,2')
 s.vd(50,306,378,94,94,'36±0,1');s.vd(50,378,410,94,70,'16±0,1')
 s.hd(70,206,435,410,410,'68±0,2')
 s.vd(315,370,410,286,286,'20±0,2')
 s.vd(194,136,180,206,206,'22±0,2')
 # Side pad y and z dimensions, independent orthogonal plane.
 s.hd(360,392,205,180,174,'16±0,1')
 s.hd(392,464,205,174,174,'36±0,1')
 s.vd(516,126,174,464,464,'24±0,1')
 s.line((464,174),(518,174),.22);s.line((504,180),(518,180),.22);s.line((516,168),(516,188),.22);s.arrow(516,174,0,1);s.arrow(516,180,0,-1);s.line((516,188),(542,188),.22);s.text(529,186.5,'3±0,1',3.5)
 # Actual top/side counterbore diameter and depth.
 s.hd(594,634,47,85.6,85.6,'⌀20±0,05' if mutation!='wrong_seat' else '⌀16±0,05')
 s.line((634,84),(677,84),.22);s.line((634,94),(677,94),.22);s.line((675,77),(675,101),.22);s.arrow(675,84,0,1);s.arrow(675,94,0,-1);s.line((675,77),(717,77),.22);s.text(696,75.5,'5±0,1',3.5)
 if mutation=='old_short_dim_text':s.hd(774,782,207,140,140,'4±0,1',short=True)
 else:
  # Narrow external-arrow dimension: extend the same dimension line to a clear text location.
  for x in (774,782):s.line((x,140),(x,209),.22)
  s.line((769,207),(787,207),.22);s.arrow(774,207,1,0);s.arrow(782,207,-1,0)
  s.line((787,207),(816,207),.22);s.dtext(801.5,205,'4±0,1')
 s.vd(796,140,172,778,778,'⌀16±0,05' if mutation!='wrong_seat' else '⌀20±0,05')
 s.leader(A((42.4,47.6)),(660,69),(715,69),'0,8±0,1×45°±1°',3.5)
 s.leader(A((115.75,20.25)),(754,55),(827,55),'0,5±0,1×45°±1°',3.5)
 # Centerline and true radius from center of the swept elbow.
 axis_arc(s,mutation=='wrong_axis_arc')
 mid=A((50-18/math.sqrt(2),30-18/math.sqrt(2)))
 s.line(A((50,30)),mid,.22);s.line(mid,(575,195),.22);s.arrow(*mid,-.70710678,.70710678);s.line((575,195),(630,195),.22);s.text(602.5,193.5,'R18±0,1' if mutation!='wrong_radius' else 'R19±0,1',3.5)
 # Cross-section C-C shows actual circular channel.
 tip=C((34+5/math.sqrt(2),12+5/math.sqrt(2)))
 s.leader(tip,(730,350),(790,350),'⌀10±0,1',3.5)
 s.center((428,308),(428,350));s.center((623,386),(653,386),anchors=[(638,386)]);s.center((638,371),(638,401),anchors=[(638,386)])
 # Mounting diameters and edge chamfers; distinct coordinates in table.
 for i,(x,y) in enumerate(((12,10),(94,62))):
  cx,cy=top((x,y));s.center((cx-13,cy),(cx+13,cy),anchors=[(cx,cy)]);s.center((cx,cy-13),(cx,cy+13),anchors=[(cx,cy)])
  tip=(cx+7/math.sqrt(2),cy-7/math.sqrt(2))
  if i==0:s.leader(tip,(114,389),(148,389),'М1',3.5)
  else:s.leader(tip,(275,267),(307,267),'М2',3.5)
 s.leader((94-7/math.sqrt(2),390+7/math.sqrt(2)),(112,417),(181,417),'2 отв. ⌀7±0,1 сквозн.',3.5)
 s.leader((258+8/math.sqrt(2),286-8/math.sqrt(2)),(282,239),(348,239),'2 фаски 0,5±0,1×45°±1°',3.5)
 # Address references P1 P2 at actual visible counterbore.
 for fn,xy,lab,el,end in ((top,(32,34),'P1',(164,317),(185,317)),(G,(34,12),'P2',(459,145),(482,145))):
  cx,cy=fn(xy);rr=28 if lab=='P1' else 22
  s.center((cx-rr,cy),(cx+rr,cy),anchors=[(cx,cy)]);s.center((cx,cy-rr),(cx,cy+rr),anchors=[(cx,cy)])
  radius=21.6 if lab=='P1' else 17
  s.leader((cx+radius/math.sqrt(2),cy-radius/math.sqrt(2)),el,end,lab,3.5)
 # Local surface requirements anchored to their actual surfaces.
 rough(s,front((47,48)),(205,78),'1,6')
 rough(s,A((42,45)),(648,56),'0,8' if mutation!='wrong_ra' else '1,6')
 rough(s,A((114,20)),(738,98),'1,6')
 rough(s,A((77,7)),(714,226),'3,2')
 rough(s,G((45,25)),(481,111),'1,6')
 general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24),main_scale=1 if mutation=='small_general' else 1.5)
 # The top seating plane as datum А; perpendicularity of second planar seat.
 # ГОСТ Р 2.308-2023 п.6.4 рис.24а: основание на поверхности,
 # вершина направлена наружу к соединительной линии рамки.
 dx,dy=front((30,48));bx=dx+5 if mutation=='datum_displaced' else dx
 h=3.1 if mutation=='datum_old_scale' else 3.5;half=1.7 if mutation=='datum_old_scale' else h/math.sqrt(3)
 tri=[(bx-half,dy),(bx+half,dy),(bx,dy-h)]
 if mutation=='datum_tip':tri=[(dx,dy),(dx-half,dy-h),(dx+half,dy-h)]
 s.poly(tri,fill=1)
 s.line((dx,dy-h-(1 if mutation=='datum_stem_gap' else 0)),(dx,dy-8),.22)
 fw=4 if mutation=='datum_old_frame' else 3.5
 s.rect(dx-fw,dy-15,dx+fw,dy-8,.24);s.text(dx,dy-9.5,'Б' if mutation=='datum_label' else 'А',3.5)
 s.frame(795,101,'0,1' if mutation!='wrong_gdt' else '0,2',A((116,24)),(789,110),kind='perp',old_symbol=mutation=='gdt_old_symbol',old_font=mutation=='gdt_old_font')
 # Address table, no inferred functional fit.
 cols=(45,75,120,165,210,310);rows_y=[450,462,474,486,498,510]
 s.text(178,445,'Координаты осей, мм',5)
 for x in cols:s.line((x,450),(x,510),.22)
 for y in rows_y:s.line((45,y),(310,y),.22)
 for i,tx in enumerate(('Адрес','X','Y','Z','Назначение')):s.text((cols[i]+cols[i+1])/2,458,tx,3.5)
 for k,row in enumerate(ROWS):
  for i,tx in enumerate(row):
   if mutation=='wrong_address' and k==3 and i==1:tx='93±0,1'
   s.text((cols[i]+cols[i+1])/2,470+12*k,tx,3.5)
 for i,tx in enumerate(NOTES):s.text(590,448+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0173.step',ROOT/'SPURV-0173.pdf')
