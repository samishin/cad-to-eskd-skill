"""One-sheet A1 paper-aware civil drawing, actual full cuts; separate cut arrow role."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
F=lambda p:(90+2*p[0],144-2*p[1])
T=lambda p:(90+2*p[0],382-2*p[1])
A=lambda p:(435+2*p[0],145-2*p[1])
B=lambda p:(820+4*p[0],340-4*p[1])
C=lambda p:(435+2*p[0],465-2*p[1])
def unit(a):m=math.hypot(*a);return tuple(x/m for x in a)
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,hatch=True,full=True):
 if hatch:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 if full:outline(s,g['full'],fn)
 else:lines(s,g['section'],fn)
def mark(s,t,d,nearend,label,text,mut):
 # §6.5 tick near end distance 2.5; Fig14 geometry adopted for cut role separately.
 n=(-d[1],d[0]);s.line(add(t,n,nearend*2.5),add(t,n,-nearend*8.5),.8);dd=tuple(-x for x in d) if mut=='reverse_cut' else d
 h=2.7 if mut=='old_cut_arrow' else 5.5;b=add(t,dd,-h);w=.55 if mut=='old_cut_arrow' else h*math.tan(math.radians(9));s.line(add(t,dd,-12),t,.3);s.poly([t,add(b,n,w),add(b,n,-w)],fill=1);s.text(*text,label,7)
MARKS=[((152,184.5),(-1,0),-1,'А',(168,187)),((152,389.5),(-1,0),1,'А',(168,392)),((284,184.5),(1,0),1,'Б',(268,187)),((284,389.5),(1,0),-1,'Б',(268,392)),((79.5,246),(0,-1),1,'В',(70.5,263)),((392.5,246),(0,-1),-1,'В',(401.5,263))]
def heading(s,x,y,t,suffix=None):
 if suffix is None:s.text(x,y,t,7);return
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
ROUGH=[((542,87),(542,37),577,(546,37),575,'Ra 3,2'),((520,340-4*(20+(75-68)*math.tan(math.radians(15)))),(520,158),555,(524,158),553,'Ra 1,6')]
def rough(s,t,b,right,c,end,label,m=None):
 h=3.5;H=8.75;k=math.sqrt(3);u=unit(sub(t,b));s.line(b,(right,b[1]),.30);s.line(b,t,.30);s.arrow(*t,*u)
 short=(c[0]-h/k,c[1]-h);long=(c[0]+H/k,c[1]-H)
 if m=='merged_ra':long=(long[0],b[1])
 s.line(short,c,.3);s.line(c,long,.3);s.line(long,(end,long[1]),.3);s.text(long[0]+1,long[1]+4.2,label,3.5,False)
def angular(s,center,r,start,stop,label,text):
 # Arc is sampled visible vector geometry; angle is fixed by independent rays.
 t=lambda a:(center[0]+r*math.cos(math.radians(a)),center[1]-r*math.sin(math.radians(a)))
 pts=[t(start+(stop-start)*i/80) for i in range(81)]
 for a,b in zip(pts,pts[1:]):s.line(a,b,.30)
 for theta,d in ((start,-1),(stop,1)):
  a=math.radians(theta);s.arrow(*t(theta),d*(-math.sin(a)),d*(-math.cos(a)))
 s.text(*text,label,3.5)
def render(step,pdf,m=None):
 s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 shape=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(shape);outline(s,f,F);outline(s,t,T);section(s,b if m=='swap_cut' else a,A,m!='missing_hatch',m!='removed_A');section(s,a if m=='swap_cut' else b,(lambda p:(820+2*p[0],340-2*p[1])) if m=='wrong_B_scale_geometry' else B,m!='missing_hatch');section(s,c,C,m!='missing_hatch')
 heading(s,531,24,'А-А');heading(s,628,156,'Б-Б' if m!='wrong_caption' else 'Г-Г','(4:1)' if m!='wrong_B_scale' else '(2:1)');heading(s,581,365,'В-В')
 for z in MARKS:mark(s,*z,m)
 # Main: envelope.
 s.hd(90,382,24,60,60,'146' if m!='wrong_length' else '145');s.vd(67,60,144,90,90,'42' if m!='wrong_height' else '41');s.vd(39,190,382,90,90,'96' if m!='wrong_width' else '95')
 # Coordinate origins independently dimensioned from the uncut outer edges.
 s.hd(90,152,408,382,312,'31±0,1' if m!='wrong_P1_x' else '32±0,1');s.vd(58,312,382,152,90,'35±0,1' if m!='wrong_P1_y' else '34±0,1')
 s.hd(90,248,430,382,246,'79±0,1' if m!='wrong_D_left' else '80±0,1');s.hd(90,308,448,382,246,'109±0,1' if m!='wrong_D_center' else '108±0,1');s.vd(412,246,382,308,382,'68±0,1' if m!='wrong_D_y' else '67±0,1');s.hd(90,274,466,382,382,'92±0,1' if m!='wrong_notch_x' else '91±0,1');s.hd(274,306,466,382,382,'16' if m!='wrong_notch_width' else '17');s.vd(330,348,382,306,306,'17' if m!='wrong_notch_depth' else '18')
 # True center crosses and radial leaders. No axes as dimension lines.
 for xx,yy in ((152,312),(308,246)):
  draw_center(s,(xx-9,yy),(xx+9,yy),anchors=[(xx,yy)],width=.3);draw_center(s,(xx,yy-9),(xx,yy+9),anchors=[(xx,yy)],width=.3)
 tip=T((31+12*math.cos(math.radians(30)),35+12*math.sin(math.radians(30))));el=add(tip,(-math.cos(math.radians(30)),math.sin(math.radians(30))),48);end=(el[0]-27,el[1]);s.leader(tip,el,end,'R12±0,1' if m!='swap_radii' else 'R25±0,1')
 theta=math.radians(105);tip=T((31+25*math.cos(theta),35+25*math.sin(theta)));el=add(tip,(math.cos(theta),-math.sin(theta)),23);end=(el[0]-26,el[1]);s.leader(tip,el,end,'R25±0,1' if m!='swap_radii' else 'R12±0,1')
 theta=math.radians(40);tip=T((109+13*math.cos(theta),68+13*math.sin(theta)));el=add(tip,(math.cos(theta),-math.sin(theta)),29);end=(el[0]+25,el[1]);s.leader(tip,el,end,'R13±0,1' if m!='wrong_D_radius' else 'R14±0,1')
 center=(152,312);r=65
 for ang in (0,120):u=(math.cos(math.radians(ang)),-math.sin(math.radians(ang)));s.line(add(center,u,50),add(center,u,r+2),.30)
 angular(s,center,r,0,120,"120°±30'" if m!='wrong_sector_angle' else "119°±30'",(189,249))
 # Floor elevations from bottom ensure explicitly authorized reference height tolerance, not tolerance stackup.
 s.vd(643,87,145,542,627,'29±0,1' if m!='wrong_P1_floor' else '28±0,1');s.vd(749,425,465,635,727,'20±0,1' if m!='wrong_P2_floor' else '21±0,1')
 s.vd(827,216,340,603,820,'31±0,1' if m!='wrong_P3_floor' else '30±0,1')
 # P2 inclined floor: actual high corner and angular dimension inside void above floor.
 high=(496,340-4*(20+13*math.tan(math.radians(15))));r=65;s.line(high,add(high,(1,0),r+3),.30);angular(s,high,r,-15,0,"15°±30'" if m!='wrong_slope_angle' else "14°±30'",(555,high[1]-3))
 for i,(t,b0,right,anchor,end,label) in enumerate(ROUGH):
  if m=='wrong_ra_address' and i==1:t=(603,216)
  rough(s,t,b0,right,anchor,end,ROUGH[1-i][-1] if m=='swap_ra' else label,'merged_ra' if m=='merged_ra' and i==0 else None)
 notes=['1. Неуказанные линейные отклонения ±0,2.', '2. Остальные поверхности по шероховатости', '   не нормированы в учебном задании.', '3. Материал, плотность, допуски формы,', '   контроль и технология не заданы.', '4. Начальный луч сектора параллелен', '   длинной стороне плиты, вправо.', '5. Учебная геометрия; не для производства.']
 for i,v in enumerate(notes):s.text(652,470+7*i,v,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.45)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0352.step',ROOT/'SPURV-0352.pdf')
