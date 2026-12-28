import math,json
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read,sha,closed_loops,cut_projection
from sheet_style import S,U
from form1_layout import form1
T=lambda q:(185+2*q[0],250-2*q[1])
G=lambda q:(185+2*q[0],452-2*q[1])
F=lambda q:(185+2*q[0],145-2*q[1])
A=lambda q:(580+2*q[0],142-2*q[1])
B=lambda q:(580+2*q[0],338-2*q[1])
RA=lambda q:(165+2*q[0],145-2*q[1])
RB=lambda q:(165+2*q[0],265-2*q[1])
FA=lambda q:(435+2*q[0],145-2*q[1])
FB=lambda q:(435+2*q[0],265-2*q[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)<1e-8:continue
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen:s.line(p,q,.6);seen.add(k)
def section_hatch(s,g,fn,sg=1,pitch=4):
 p=s.c.beginPath()
 for l in closed_loops(g['section']):
  pp=[fn(q) for q in l];p.moveTo(*s.p(*pp[0]))
  for q in pp[1:]:p.lineTo(*s.p(*q))
  p.close()
 s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
 if sg==1:
  for k in range(0,1440,pitch):s.line((k,0),(k-s.h,s.h),.3)
 else:
  for k in range(-600,900,pitch):s.line((k,0),(k+s.h,s.h),.3)
 s.c.restoreState()
def section(s,g,fn,mut,name):
 if mut!='no_'+name+'_hatch':section_hatch(s,g,fn)
 if mut=='void_hatch' and name=='A':
  p=s.c.beginPath();p.rect(*s.p(555,125),40*U,50*U);s.c.saveState();s.c.clipPath(p,stroke=0,fill=0)
  for k in range(0,1440,4):s.line((k,0),(k-594,594),.3)
  s.c.restoreState()
 if mut==name+'_section_only':
  for l in closed_loops(g['section']):
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def direction_arrow(s,tip,d,length=16,head=5.2):
 x,y=tip;dx,dy=d;half=math.tan(math.radians(9))*head
 s.line((x-length*dx,y-length*dy),tip,.3)
 s.poly([tip,(x-head*dx-half*dy,y-head*dy+half*dx),(x-head*dx+half*dy,y-head*dy-half*dx)],fill=1)
def mark(s,tip,d,out,lab,pos,mut=None):
 x,y=tip;u,v=out;a=(x+2.5*u,y+2.5*v);b=(x-5.5*u,y-5.5*v)
 if mut=='short_trace':a=(x+3*u,y+3*v);b=(x-3*u,y-3*v)
 s.line(a,b,.8);direction_arrow(s,tip,d,12);s.text(*pos,lab,7)
def rough(s,tip,val,mut=None):
 x,y=tip;h=3.5;H=7.
 if mut=='old_ra':h,H=4.,7.8
 a=(x-h/math.sqrt(3),y-h);b=(x+H/math.sqrt(3),y-H)
 s.line(a,tip,.3);s.line(tip,b,.3);s.line(b,(x+24,y-H),.3);s.text(x+5,y-2.7,'Ra '+val,3.5,False)
def flatness(s,mut=None):
 x,y=710,180;h=3.5;w1=11.2;w2=14
 s.rect(x,y,x+w1+w2,y+2*h,.3);s.line((x+w1,y),(x+w1,y+2*h),.3)
 a=1.6*h;d=h/math.sqrt(3);h2=h
 if mut=='old_flatness':a=3.3;d=1.5;h2=3
 x0=x+(w1-a-d)/2;yb=y+h+h2/2;yt=y+h-h2/2
 s.poly([(x0,yb),(x0+a,yb),(x0+a+d,yt),(x0+d,yt)],.3)
 s.text(x+w1+w2/2,y+5.25,'0,1' if mut!='bad_flatness_value' else '0,2',3.5)
 tip=(683,142) if mut!='bad_flatness_address' else (666,54)
 bend=(683,183.5);s.line((x,y+3.5),bend,.3);s.line(bend,tip,.3);s.arrow(*tip,0,-1)
def direct_dim(s,a,b,label,vertical=False):
 s.line(a,b,.3);dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);dx/=m;dy/=m
 s.arrow(*a,-dx,-dy);s.arrow(*b,dx,dy);mid=((a[0]+b[0])/2,(a[1]+b[1])/2)
 s.dtext(mid[0]-1.8 if vertical else mid[0],mid[1] if vertical else mid[1]-1.6,label,vertical)
def angular(s,center,r,bend,end,mut=None):
 cx,cy=center
 if mut=='wrong_angle_arc':r+=1
 def pt(deg):
  a=math.radians(deg);return cx+r*math.cos(a),cy+r*math.sin(a)
 # Draft is 5 degrees inward from vertical, external arrows for small arc.
 for i in range(25):s.line(pt(-101+17*i/25),pt(-101+17*(i+1)/25),.3)
 for deg,sgn in [(-95,1),(-90,-1)]:
  a=math.radians(deg);s.arrow(*pt(deg),-math.sin(a)*sgn,math.cos(a)*sgn)
 contact=pt(-92.5);s.line(contact,bend,.3);s.line(bend,end,.3)
 s.text((bend[0]+end[0])/2,bend[1]-1.5,'4°' if mut=='wrong_draft_angle' else '5°',3.5)
 s.line(center,(cx,cy-r-6),.3)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']+' - FIN-01')
 s.rect(20,5,836,589,.6)
 t,b,f,a,c=actual(str(Path(step).resolve()),sha(step))
 outline(s,f,F);outline(s,t,T);outline(s,b,G);section(s,a,A,mut,'A');section(s,c,B,mut,'B')
 s.text(130,165,'В',7);s.text(185,365,'Г',7);s.text(580,35,'А–А' if mut!='bad_cut_label' else 'Б–Б',7);s.text(580,219,'Б–Б',7)
 for tip,d,lab,pos in [((185,51),(0,1),'В',(198,45)),((240,157),(0,-1),'Г',(253,169))]:
  direction_arrow(s,tip,d if mut!='reverse_end' else (-d[0],-d[1]));s.text(*pos,lab,7)
 # True section trace ends from top view.
 for tip,out,pos in [((66,250),(-1,0),(60,266)),((304,250),(1,0),(310,266))]:
  mark(s,tip,(0,-1) if mut!='reverse_A' else (0,1),out,'А',pos,mut)
 for tip,out,pos in [((185,159),(0,-1),(170,169)),((185,341),(0,1),(200,339))]:
  mark(s,tip,(-1,0) if mut!='reverse_B' else (1,0),out,'Б',pos,mut)
 # Orthogonal envelopes and separate end flange dimensions.
 s.vd(313,57,145,279,289,'44' if mut!='bad_height' else '45')
 s.hd(91,279,350,324,324,'94' if mut!='bad_top_width' else '95')
 s.vd(320,176,324,279,279,'74' if mut!='bad_top_length' else '75')
 s.hd(81,289,550,528,528,'104' if mut!='bad_bottom_width' else '105')
 s.vd(320,376,528,289,289,'76' if mut!='bad_bottom_length' else '77')
 s.hd(492,668,155,130,130,'88' if mut!='bad_body_width' else '89')
 s.hd(516,644,351,326,326,'64' if mut!='bad_body_length' else '65')
 s.hd(484,676,170,146,146,'96' if mut!='bad_bottom_pitch' else '94')
 s.hd(514,646,234,246,246,'66' if mut!='bad_top_pitch' else '64')
 s.vd(725,54,66,674,674,'6' if mut!='bad_upper_thickness' else '7')
 s.vd(725,130,142,684,684,'6' if mut!='bad_lower_thickness' else '5')
 # Common through cavity independently visible in end views.
 direct_dim(s,(135,250),(235,250),'50' if mut!='bad_cavity_width' else '51')
 direct_dim(s,(185,418),(185,486),'34' if mut!='bad_cavity_length' else '35',True)
 q=1/math.sqrt(2);tip=T((21+4*q,13+4*q));bend=(tip[0]-15*q,tip[1]+15*q);end=(bend[0]-20,bend[1])
 s.leader(tip,bend,end,'R4' if mut!='bad_cavity_R' else 'R3')
 # Physical hole group arrows on actual distinct end surfaces.
 s.leader((190,184),(213,185),(253,185),'Н2: 2 отв. Ø5' if mut!='bad_upper_holes' else 'Н2: 2 отв. Ø6')
 s.leader((281,447),(276,429),(246,429),'Н1: 2 отв. Ø5' if mut!='bad_lower_holes' else 'Н1: 2 отв. Ø6')
 # Explicit centerlines in orthogonal end views with only necessary breaks for sizes.
 s.center((75,250),(135,250));s.center((235,250),(295,250))
 s.center((185,168),(185,216),anchors=((185,184),));s.center((185,284),(185,332),anchors=((185,316),))
 s.center((75,452),(135,452),anchors=((89,452),));s.center((235,452),(295,452),anchors=((281,452),))
 s.center((185,368),(185,418));s.center((185,486),(185,536))
 for y in (184,316):s.center((177,y),(193,y),anchors=((185,y),),solid=True)
 for x in (89,281):s.center((x,444),(x,460),anchors=((x,452),),solid=True)
 for x in (484,676):s.center((x,122),(x,146),solid=True if mut=='bad_centerline' else False)
 for x in (514,646):s.center((x,246),(x,266))
 # True draft angle at two different orthogonal faces, TT applies to mirrored faces.
 angular(s,(668,130),45,(690,100),(706,100),mut)
 angular(s,(644,326),45,(667,296),(683,296),mut)
 # Authorial finished-side local surface requirements only.
 if mut!='no_Ra':
  rough(s,(650,54),'1,6' if mut=='swap_Ra' else '3,2',mut)
  tip=(650,338) if mut!='bad_Ra_address' else (650,250)
  bend=(680,355);s.line(tip,bend,.3);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
  s.line(bend,(720,355),.3);rough(s,(695,355),'3,2' if mut=='swap_Ra' else '1,6',mut)
 flatness(s,mut)
 # Distinct machining land addresses by actual end faces.
 s.leader((640,54),(620,40),(606,40),'П2' if mut!='swap_land_labels' else 'П1')
 s.leader((647,338),(664,371),(680,371),'П1' if mut!='swap_land_labels' else 'П2')
 notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,1 мм, углов ±0,5°.','2. Уклон 5° на четырех наружных гранях','    корпуса, сужение к верхнему фланцу.','3. Н1 и Н2 — сквозные отверстия','    соответствующих фланцев.','    Полость, фланцы и пары отверстий','    симметричны средним плоскостям.','4. Ra и плоскостность — учебные.','    Шероховатость прочих поверхностей','    не нормирована.','5. Материал, назначение и технология','    не заданы.','6. Учебная геометрия. Не для производства.']
 if mut=='bad_TT':notes[3]='    корпуса, расширение к верхнему фланцу.'
 for i,line in enumerate(notes):s.text(470 if mut=='old_TT_position' else 718,438+i*6.5,line,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut);s.finish()
def appendix(fin,raw,pdf,mut=None):
 # Pure diagnostic document, not a released Form1 or manufacturing process sheet.
 s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle(R['designation']+' - диагностическое сопоставление FIN RAW')
 s.rect(20,5,589,415,.6);s.text(300,17,'Диагностическое приложение: СПУРВ.0288',7)
 s.text(165,32,'RAW-01 — условная заготовка' if mut!='swap_state_labels' else 'FIN-01 — обработанная деталь',5)
 s.text(435,32,'FIN-01 — обработанная деталь' if mut!='swap_state_labels' else 'RAW-01 — условная заготовка',5)
 r=read(raw);f=read(fin);rg=actual(str(Path(raw).resolve()),sha(raw));fg=actual(str(Path(fin).resolve()),sha(fin))
 if mut=='duplicate_finish_view':rg=fg
 for geom,fn in [(rg[3],RA),(rg[4],RB),(fg[3],FA),(fg[4],FB)]:outline(s,geom['full'],fn)
 s.text(165,42,'Сопоставление А–А (2:1)',3.5);s.text(435,42,'Сопоставление А–А (2:1)',3.5)
 s.text(165,163,'Сопоставление Б–Б (2:1)',3.5);s.text(435,163,'Сопоставление Б–Б (2:1)',3.5)
 # Actual boolean excess components, their own physical cut sections and hatch.
 diff=r.cut(f).clean();sol=diff.Solids()
 if mut!='omit_stock_hatch':
  for ss in sol:
   for axis,observer,xdir,fn in [(1,-1,(1,0,0),RA),(0,1,(0,1,0),RB)]:
    section_hatch(s,cut_projection(ss,axis,0,observer,xdir),fn,-1,3)
 if mut=='false_extra_hatch':
  p=s.c.beginPath();p.rect(*s.p(95,130),15*U,40*U);s.c.saveState();s.c.clipPath(p,stroke=0,fill=0)
  for k in range(-600,900,3):s.line((k,0),(k+s.h,s.h),.3)
  s.c.restoreState()
 s.leader((225,147) if mut!='wrong_stock_address' else (225,86),(260,155),(275,155),'П1')
 s.leader((235,53.5),(260,45),(275,45),'П2')
 # Explicit independent state boundaries (not overlaid fabrication markings).
 for x,ya,yb,xa,xb,label in [(292,145,149,269,269,'2,0'),(292,50,57,259,259,'3,5')]:
  s.line((xa,ya),(x+2,ya),.3);s.line((xb,yb),(x+2,yb),.3);s.line((x,ya-5),(x,yb+5),.3)
  s.arrow(x,ya,0,1);s.arrow(x,yb,0,-1)
  text='3,5' if mut=='swap_stock_values' and label=='2,0' else '2,0' if mut=='swap_stock_values' else label
  if label=='2,0':
   mid=(x,(ya+yb)/2);s.line(mid,(300,153),.3);s.line((300,153),(314,153),.3);s.text(307,151.5,text,3.5)
  else:s.dtext(x-1.8,(ya+yb)/2,text,True)
 xs=[40,90,175,260,355,490,560];ys=[294,306,321,336]
 s.text(300,286,'Проверяемая геометрическая разность RAW - FIN',5)
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.3)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.3)
 rows=[('Зона','Z FIN, мм','Z RAW, мм','Δ норм., мм','Δ объем, мм³','Адрес'),('П1','0','-2','2,0','12356,929','Низ'),('П2','44','47,5','3,5','18306,626','Верх')]
 if mut=='swap_stock_table':rows[1],rows[2]=('П1','0','-3,5','3,5','18306,626','Низ'),('П2','44','46','2,0','12356,929','Верх')
 for y,row in zip((303,317,332),rows):
  for i,q in enumerate(row):s.text((xs[i]+xs[i+1])/2,y,q,3.5)
 s.text(40,348,'Штриховка — только действительная разность объемов двух STEP.',3.5,False)
 s.text(40,355,'FIN SHA-256: '+(sha(raw) if mut=='swap_state_hash' else sha(fin)),2.8,False)
 s.text(40,362,'RAW SHA-256: '+(sha(fin) if mut=='swap_state_hash' else sha(raw)),2.8,False)
 s.text(40,373,'Общие уклон, полость и отверстия сохранены; припуски учебные.',3.5,False)
 s.text(40,381,'Не карта эскизов, не технологический маршрут, не выпуск КД или ТД.',3.5,False)
 s.finish()
if __name__=='__main__':
 render(ROOT/'SPURV-0288.step',ROOT/'SPURV-0288.pdf');appendix(ROOT/'SPURV-0288.step',ROOT/'RAW-0288.step',ROOT/'comparison.pdf')
