"""One-sheet authored educational shell drawing; no process inference."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
F=lambda p:(200+2*p[0],110-2*p[1])
T=lambda p:(200+2*p[0],270-2*p[1])
A=lambda p:(565+2*p[0],92-2*p[1])
B=lambda p:(565+2*p[0],181-2*p[1])
C=lambda p:(565+2*p[0],270-2*p[1])
D=lambda p:(565+2*p[0],359-2*p[1])
E=lambda p:(565+2*p[0],448-2*p[1])
FNS=(F,T,A,B,C,D,E)
K=math.tan(math.radians(2));OFF=3/math.cos(math.radians(2))
def half(ax,z,inner=False):return (60 if ax=='x' else 40)+K*z-(OFF if inner else 0)
def unit(a):m=math.hypot(*a);return tuple(x/m for x in a)
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def triangle(r):
 ax=r['wall'][0];sg=-1 if r['wall'][1]=='-' else 1;z=r['wall_top_z'];xyz=[(sg*half(ax,3,True),3),(r['floor_tip'],3),(sg*half(ax,z,True),z)]
 return [(-x,z) for x,z in xyz] if ax=='y' else xyz
TRIS=[triangle(r) for r in R['ribs']]
def section(s,q,fn,exclude=None,hatch=True,full=True):
 if hatch:
  path=s.c.beginPath()
  loops=closed_loops(q['section'])
  if exclude is not None:loops=loops+[exclude+[exclude[0]]]
  for row in loops:
   pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
   for p in pp[1:]:path.lineTo(*s.p(*p))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 if full:outline(s,q['full'],fn)
 else:
  for row in q['section']:
   for a,b in zip(row,row[1:]):
    if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
 # Normative unhatched longitudinal rib is bounded by the floor and wall trace; explicit convention, not fake BRep contour.
 if exclude:
  for i,j in [(0,1),(0,2)]:s.line(fn(exclude[i]),fn(exclude[j]),.30)
def mark(s,t,d,nearend,label,text,mut):
 n=(-d[1],d[0]);outer,inner=(8.5,2.5) if mut=='old_terminal_tick' else (5.7,2.5) if mut=='wrong_outside_tick' else (2.5,3.5) if mut=='short_terminal_tick' else (2.5,5.7);s.line(add(t,n,nearend*outer),add(t,n,-nearend*inner),.8);dd=tuple(-x for x in d) if mut=='reverse_cut' else d
 h=2.7 if mut=='old_cut_arrow' else 5.5;b=add(t,dd,-h);w=.55 if mut=='old_cut_arrow' else h*math.tan(math.radians(8.75));s.line(add(t,dd,-12),t,.3);s.poly([t,add(b,n,w),add(b,n,-w)],fill=1);s.text(*text,label,7)
# Outside plan contour. Observer -Y -> paper up, observer -X -> paper right.
MARKS=[]
for label,yy,l,r in [('А',300,66,334),('Б',238,66,334),('В',274,66,334),('Г',306,47,353)]:
 MARKS.extend([((l,yy),(0,-1),-1,label,(l-5,yy+18)),((r,yy),(0,-1),1,label,(r+5,yy+18))])
MARKS.extend([((160,176),(1,0),-1,'Д',(140,172)),((160,364),(1,0),1,'Д',(151,373))])
def rough(s,t,b,right,c,end,label,m=None):
 h=3.5;H=8.75;k=math.sqrt(3);u=unit(sub(t,b));s.line(b,(right,b[1]),.3);s.line(b,t,.3);s.arrow(*t,*u)
 short=(c[0]-h/k,c[1]-h);long=(c[0]+H/k,c[1]-H);s.line(short,c,.3);s.line(c,long,.3);s.line(long,(end,long[1]),.3)
 if m!='missing_bar':s.line(short,(c[0]+h/k,c[1]-h),.3)
 s.text(long[0]+1,long[1]+4.2,label,3.5,False)
ROUGH=((556,56),(585,35),620,(590,35),620,'Ra 3,2')
# S1 annular top actual x center -30: x505; outer x490/520; bore x497/513; choose right ring 516 (not 556).
ROUGH=((516,56),(539,31),574,(544,31),574,'Ra 3,2')
# source nominal normal thickness; offset true external/inner wall parallel to slope.
def normal_dimension(s):
 c=math.cos(math.radians(2));k=math.sin(math.radians(2));q=(-half('x',18),18);r=add(q,(c,k),3);tan=(-k,c)
 a=A(add(q,tan,11));b=A(add(r,tan,11));aa=A(q);bb=A(r);v=unit(sub(b,a))
 s.line(aa,add(a,(-k,-c),2),.3);s.line(bb,add(b,(-k,-c),2),.3);s.line(add(a,v,-6),add(b,v,6),.3);s.arrow(*a,*v);s.arrow(*b,*tuple(-x for x in v));s.text(a[0]-10,a[1]-1.5,'3',3.5)
 return aa,bb,a,b
def small_v(s,x,a,b,q,label,tx):
 for y in (a,b):s.line((q,y),(x+(-2 if x<q else 2),y),.3)
 s.line((x,a-7),(x,b+7),.3);s.arrow(x,a,0,1);s.arrow(x,b,0,-1);s.dtext(x-1.8,tx,label,True)
def small_h(s,a,b,y,q,label,tx):
 for x in (a,b):s.line((x,q),(x,y+2),.3)
 s.line((a-7,y),(b+7,y),.3);s.arrow(a,y,1,0);s.arrow(b,y,-1,0);s.dtext(tx,y-1.6,label)
def render(step,pdf,m=None):
 s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.6)
 shape=cq.importers.importStep(str(step)).val();f,t,*cuts=views(shape);outline(s,f,F);outline(s,t,T)
 for i,(q,fn) in enumerate(zip(cuts,FNS[2:])):
  ex=TRIS[i-2] if i>=2 and m!='hatch_rib_longitudinal' else None
  if m=='swap_cut' and i==0:q=cuts[1]
  section(s,q,fn,ex,m!='missing_hatch',not(m=='removed_A' and i==0))
 for y,label in ((14,'А-А'),(122,'Б-Б'),(200,'В-В'),(301,'Г-Г'),(390,'Д-Д')):s.text(565,y,'Е-Е' if m=='wrong_caption' and label=='А-А' else label,7)
 for v in MARKS:mark(s,*v,m)
 # Actual principal dimensions, body and plan source axes.
 s.hd(80,320,125,110,110,'120' if m!='wrong_length' else '121');s.vd(53,62,110,F((-half('x',24),24))[0],80,'24')
 # Axis segments for source geometric reference center and boss center crosses.
 for x,y,r in [(140,300,17),(250,238,15)]:
  draw_center(s,(x-r-3,y),(x+r+3,y),anchors=[(x,y)],width=.3);draw_center(s,(x,y-r-3),(x,y+r+3),anchors=[(x,y)],width=.3)
 draw_center(s,(200,181),(200,360),anchors=[(200,270)],width=.3);draw_center(s,(72,270),(328,270),anchors=[(200,270)],width=.3)
 # Plan dimensions for boss center station (relative to geometric axes, not a normative datum).
 # Shared geometric x-axis continuation drawn once; no repeated extension strokes.
 s.line((140,320),(140,384),.3);s.line((200,360),(200,400),.3);s.line((250,256),(250,400),.3)
 for l,r,y,txt in ((140,200,382,'30'),(200,250,398,'25')):
  s.line((l,y),(r,y),.3);s.arrow(l,y,-1,0);s.arrow(r,y,1,0);s.dtext((l+r)/2,y-1.6,txt)
 # Existing horizontal centerline is an extension witness, never a dimension line.
 s.line((120,300),(103,300),.3);s.line((268,238),(292,238),.3)
 for x,a,b,txt in ((105,270,300,'15'),(290,238,270,'16')):
  s.line((x,a),(x,b),.3);s.arrow(x,a,0,-1);s.arrow(x,b,0,1);s.dtext(x-1.8,(a+b)/2,txt,True)
 # R1/R2/R3 widths and positions. True section stations are marked A...D.
 small_v(s,189,271.6,276.4,180,'2,4',259);small_v(s,226,303.2,308.8,240,'2,8',291);small_h(s,158,162,258,242,'2',147)
 # Rib center position from central axis; short 2 mm nominal, use distant label on shelf via note below.
 # Station marks select y=-2/-18 and x=-20; exact coordinates specified directly in TT and nominal plan dimensions.
 # Boss A and B axial cross-sections. Bore Ø attached by actual leader to actual cylindrical boundary.
 s.hd(490,520,42,56,56,'⌀15');s.hd(488,522,103,86,86,'⌀17')
 s.vd(432,56,92,490,445,'18±0,1' if m!='wrong_height_tolerance' else '18±0,2')
 s.vd(530,56,78,513,513,'11');s.leader((513,67),(551,72),(579,72),'⌀8' if m!='wrong_bore' else '⌀9')
 s.hd(602,628,131,151,151,'⌀13');s.hd(600,630,192,175,175,'⌀15')
 s.vd(644,151,181,628,644,'15');s.vd(590,151,163,609,609,'6');s.leader((621,157),(651,133),(677,133),'⌀6')
 normal_dimension(s)
 # Floor thickness actual normal to floor, inside clear left zone B.
 small_v(s,432,175,181,450,'3',166)
 # Rib sections: three respective unhatched longitudinal profiles. Actual dimensions to wall-top and floor tip.
 for i,(fn,tri,r,cy,x0) in enumerate(zip((C,D,E),TRIS,R['ribs'],(270,359,448),(465,665,478))):
  top=fn(tri[2]);tip=fn(tri[1]);axis=fn((0,0));s.vd(x0,top[1],cy,top[0],x0,str(r['wall_top_z']))
  a,b=sorted((tip[0],axis[0]));s.hd(a,b,cy+13,tip[1] if a==tip[0] else cy+4,tip[1] if b==tip[0] else cy+4,str(abs(r['floor_tip'])))
  draw_center(s,(axis[0],cy-49),(axis[0],cy+4),anchors=[(axis[0],cy)],width=.3)
 # 80 external nominal bottom width is direct actual transverse E.
 s.hd(485,645,475,448,448,'80')
 t0,b0,right,c0,end,label=ROUGH
 if m=='wrong_ra_address':t0=(624,151)
 rough(s,t0,b0,right,c0,end,'Ra 6,3' if m=='wrong_ra_value' else label,m)
 # True nominal inclination from vertical, explicit TT applied to all 4 paired planes, no guessed process.
 notes=['1. Уклон наружных и внутренних','   стенок 2° к вертикали.', '2. Толщина стенок по нормали.', '3. Координаты средних плоскостей','   ребер от геометрических осей:','   В: Y=-2; Г: Y=-18; Д: X=-20.', '4. Материал, общие допуски,','   метод и контроль не заданы.', '5. ГОСТ 25349-88: 20 °C, 50 %.', '   Факт измерения не подтвержден.', '6. Учебная геометрия; не для производства.']
 if m=='wrong_scope':notes[6]='4. Общие допуски H7.'
 if m=='wrong_context':notes[8]='5. ГОСТ 25349-88: 23 °C, 50 %.'
 # 9 lines may not fit above stamp; notes start at 473, bottom 529.
 for i,v in enumerate(notes):s.text(652,459+7*i,v,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision=R['revision'],blank_organization=True,paper_mode=True,name_size=3.45)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0355.step',ROOT/'SPURV-0355.pdf')
