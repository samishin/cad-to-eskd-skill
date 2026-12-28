"""One-sheet finished educational shell; local references only, no raw-casting inference."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
F=lambda p:(90+2*p[0],130-2*p[1])
T=lambda p:(90+2*p[0],407-2*p[1])
D=lambda p:(455+p[0],342-p[1])
A=lambda p:(450+2*p[0],145-2*p[1])
B=lambda p:(680+2*p[0],280-2*p[1])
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
 n=(-d[1],d[0]);outer,inner=(8.5,2.5) if mut=='old_terminal_tick' else (5.7,2.5) if mut=='wrong_outside_tick' else (2.5,3.5) if mut=='short_terminal_tick' else (2.5,5.7);s.line(add(t,n,nearend*outer),add(t,n,-nearend*inner),.8);dd=tuple(-x for x in d) if mut=='reverse_cut' else d
 h=2.7 if mut=='old_cut_arrow' else 5.5;b=add(t,dd,-h);w=.55 if mut=='old_cut_arrow' else h*math.tan(math.radians(9));s.line(add(t,dd,-12),t,.3);s.poly([t,add(b,n,w),add(b,n,-w)],fill=1);s.text(*text,label,7)
# Cut marks beyond whole local contours, not inside material.
MARKS=[((134,198.5),(-1,0),1,'А',(150,201)),((134,454.5),(-1,0),-1,'А',(150,457)),((324,166.5),(1,0),-1,'Б',(308,169)),((324,439.5),(1,0),1,'Б',(308,442))]
def heading(s,x,y,t,suffix=None):
 if suffix is None:s.text(x,y,t,7);return
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
ROUGH=[('P.minusX',(120,94),(93,88),118,(96,88),117,'Ra 3,2','machined'),('P.plusX',(200,94),(205,88),237,(209,88),235,'Ra 3,2','machined'),('R.minusX',(262,94),(228,68),260,(232,68),258,'Ra 3,2','machined'),('R.plusX',(342,94),(343,89),375,(347,89),373,'Ra 12,5','unmachined_cast'),('Q.minusX',(246,191),(208,195),242,(212,195),240,'Ra 12,5','unmachined_cast'),('Q.plusX',(326,191),(332,195),366,(336,195),364,'Ra 12,5','unmachined_cast'),('F1.bottom',(489,157),(490,174),524,(494,174),522,'Ra 1,6','machined'),('F2.bottom',(548,292),(555,315),589,(559,315),587,'Ra 1,6','machined')]
def rough(s,t,b,right,c,end,label,state,m=None):
 h=3.5;H=8.75;k=math.sqrt(3);u=unit(sub(t,b));s.line(b,(right,b[1]),.30);s.line(b,t,.30);s.arrow(*t,*u)
 short=(c[0]-h/k,c[1]-h);long=(c[0]+H/k,c[1]-H);s.line(short,c,.3);s.line(c,long,.3);s.line(long,(end,long[1]),.3)
 if state=='machined' and m!='missing_bar':s.line(short,(c[0]+h/k,c[1]-h),.3)
 if state=='unmachined_cast' and m!='missing_ring':s.c.setLineWidth(.3*U);s.c.circle(*s.p(c[0],c[1]-2*h/3),h/3*U,stroke=1,fill=0)
 s.text(long[0]+1,long[1]+4.2,label,3.5,False)
def render(step,pdf,m=None):
 s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 shape=cq.importers.importStep(str(step)).val();f,t,d,a,b=views(shape);outline(s,f,F);outline(s,t,T);outline(s,d,(lambda p:(455+2*p[0],342-2*p[1])) if m=='wrong_D_geometry_scale' else D);section(s,b if m=='swap_cut' else a,A,m!='missing_hatch',m!='removed_A');section(s,a if m=='swap_cut' else b,B,m!='missing_hatch')
 heading(s,530,27,'А-А');heading(s,576,170,'Б-Б' if m!='wrong_caption' else 'Г-Г');heading(s,527,309,'В','(1:1)' if m!='wrong_D_scale' else '(2:1)')
 for z in MARKS:mark(s,*z,m)
 # Actual viewing arrow from below front projection, separate role; bottom view outside projection connection.
 tip=(365,139);dd=(0,-1);base=add(tip,dd,-5.5);n=(1,0);s.line(add(tip,dd,-12),tip,.3);w=5.5*math.tan(math.radians(9));s.poly([tip,add(base,n,w),add(base,n,-w)],fill=1);s.text(385,150,'В',7)
 # Main and top dimensions, three entirely separate width addresses.
 s.hd(90,378,23,34,34,'144' if m!='wrong_body_length' else '145');s.vd(67,34,130,90,90,'48' if m!='wrong_body_height' else '47');s.vd(43,207,407,90,90,'100' if m!='wrong_body_width' else '101')
 s.hd(120,200,466,447,447,'40' if m!='wrong_P40' else '41');s.hd(246,326,160,175,175,'40' if m!='wrong_Q40' else '41');s.hd(262,342,455,431,431,'40' if m!='wrong_R40' else '41')
 s.text(160,441,'P',4);s.text(286,187,'Q' if m!='swap_QR_tags' else 'R',4);s.text(302,425,'R' if m!='swap_QR_tags' else 'Q',4)
 s.hd(90,120,489,407,447,'15' if m!='wrong_P_station' else '16');s.hd(90,246,149,207,175,'78' if m!='wrong_Q_station' else '79');s.hd(90,262,501,407,431,'86' if m!='wrong_R_station' else '87')
 s.vd(221,407,447,200,200,'20' if m!='wrong_P_depth' else '21');s.vd(397,175,207,326,378,'16' if m!='wrong_Q_depth' else '17');s.vd(357,407,431,342,342,'12' if m!='wrong_R_depth' else '13')
 # Cavity 124×80 and two independent 10mm offsets; no closed chain.
 s.hd(110,358,242,227,227,'124' if m!='wrong_cavity_width' else '125');s.hd(90,110,243,207,227,'10');s.vd(369,227,387,358,358,'80');s.vd(102,387,407,110,90,'10')
 # Cut heights and floor/foot thicknesses. Q/R separately addressed.
 s.vd(399,85,133,410,410,'24' if m!='wrong_P_height' else '25');s.vd(399,133,145,410,450,'6');s.vd(665,129,145,620,650,'8' if m!='wrong_floor' else '9');s.vd(529,145,157,516,516,'6')
 s.vd(435,212,264,448,448,'26' if m!='wrong_Q_height' else '25');s.vd(435,264,280,448,480,'8');s.vd(716,212,264,704,704,'26' if m!='wrong_R_height' else '25');s.vd(716,264,280,704,680,'8');s.vd(566,280,292,556,556,'6')
 # Bottom view: both independent pad extents and their actual hole centers.
 s.hd(463,491,385,375,375,'28');s.vd(497,357,375,491,491,'18');s.hd(557,587,397,404,404,'30');s.vd(548,404,430,557,557,'26');s.hd(455,463,350,342,357,'8');s.hd(455,557,476,442,430,'102');s.vd(444,342,357,455,463,'15');s.vd(613,342,404,599,587,'62')
 for cx,cy,r0 in ((477,366,4),(572,417,5)):
  draw_center(s,(cx-r0-2,cy),(cx+r0+2,cy),anchors=[(cx,cy)],width=.3);draw_center(s,(cx,cy-r0-2),(cx,cy+r0+2),anchors=[(cx,cy)],width=.3)
 tip=(477+4/math.sqrt(2),366-4/math.sqrt(2));el=(515,328);s.leader(tip,el,(541,328),'⌀8' if m!='wrong_F1_d' else '⌀9');tip=(572+5/math.sqrt(2),417-5/math.sqrt(2));el=(604,388);s.leader(tip,el,(633,388),'⌀10' if m!='wrong_F2_d' else '⌀11')
 # Each source surface state is independent of geometry; the rendering never infers it.
 for i,(sid,t0,b0,right,c,end,label,state) in enumerate(ROUGH):
  if m=='wrong_R_state' and sid=='R.plusX':state='machined'
  if m=='swap_R_ra' and sid in ('R.minusX','R.plusX'):label='Ra 12,5' if sid=='R.minusX' else 'Ra 3,2'
  if m=='wrong_Q_surface' and sid=='Q.plusX':t0=(326,207)
  rough(s,t0,b0,right,c,end,label,state,'missing_bar' if m=='missing_bar' and sid=='P.minusX' else 'missing_ring' if m=='missing_ring' and sid=='Q.plusX' else None)
 notes=['1. Размеры 40 площадок P и R:', '   ГОСТ 30893.1-2002, класс m.', '2. Размеры 40 площадок Q и R:', '   ГОСТ Р 53464-2009, класс 8, симметрично.', '3. Только местные размеры готовой детали.', '4. Отверстия в центрах нижних площадок.', '5. Остальные допуски, материал, контроль', '   и технология не заданы.', '6. Учебная геометрия; не для производства.']
 if m=='wrong_M_scope':notes[0]='1. Размеры 40 площадок P и Q:'
 if m=='wrong_C_scope':notes[2]='2. Размеры 40 площадок P и R:'
 if m=='wrong_C_class':notes[3]='   ГОСТ Р 53464-2009, класс 9, симметрично.'
 if m=='wrong_stage':notes[4]='3. Размеры необработанной отливки.'
 if m=='wrong_width_field':notes[3]='   ГОСТ Р 53464-2009, класс 8, ±1,10.'
 for i,v in enumerate(notes):s.text(652,465+7*i,v,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.45)
 old(751,558,'Корпус измерительной оснастки',3.5);old(751,565,'с раздельными площадками',3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0354.step',ROOT/'SPURV-0354.pdf')
