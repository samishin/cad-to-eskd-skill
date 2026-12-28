"""One-sheet A1 civilian insert; two true removed sections and two real full cuts."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from reportlab.pdfbase import pdfmetrics
F=lambda p:(90+2*p[0],125-2*p[1])
T=lambda p:(90+2*p[0],345-2*p[1])
A=lambda p:(430+2*p[0],125-2*p[1])
B=lambda p:(820+2*p[0],125-2*p[1])
C=lambda p:(694+2*p[0],260-2*p[1])
D=lambda p:(598+2*p[0],390-2*p[1])
def unit(a):m=math.hypot(*a);return tuple(x/m for x in a)
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,hatch=True,full=False):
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
 n=(-d[1],d[0]);s.line(add(t,n,nearend*2.5),add(t,n,-nearend*8.5),.8);dd=tuple(-x for x in d) if mut=='reverse_cut' else d
 h=2.7 if mut=='old_cut_arrow' else 5.5;b=add(t,dd,-h);w=.55 if mut=='old_cut_arrow' else h*math.tan(math.radians(9));s.line(add(t,dd,-12),t,.3);s.poly([t,add(b,n,w),add(b,n,-w)],fill=1);s.text(*text,label,7)
MARKS=[((146,168.5),(-1,0),-1,'А',(162,171)),((146,353.5),(-1,0),1,'А',(162,356)),((306,168.5),(1,0),1,'Б',(290,171)),((306,353.5),(1,0),-1,'Б',(290,356)),((258,168.5),(1,0),1,'Г',(242,171)),((258,353.5),(1,0),-1,'Г',(228,356)),((79.5,289),(0,1),-1,'В',(70.5,272)),((364.5,289),(0,1),1,'В',(374.5,272))]
ROUGH=[('A.left_merged',(486,77),(486,38),520,(490,38),518,'Ra 1,6'),('A.right',(752,77),(752,38),786,(756,38),784,'Ra 1,6'),('B.floor',(525,232),(512,198),540,(516,198),539.5,'Ra 3,2'),('REF_LOW',(560,390),(620,410),654,(624,410),652,'Ra 0,8'),('REF_HIGH',(455,378),(437,407),471,(441,407),469,'Ra 3,2')]
def rough(s,t,b,right,c,end,label,m=None):
 h=3.5;H=8.75;k=math.sqrt(3);u=unit(sub(t,b));s.line(b,(right,b[1]),.30);s.line(b,t,.30);s.arrow(*t,*u)
 short=(c[0]-h/k,c[1]-h);long=(c[0]+H/k,c[1]-H);s.line(short,c,.3);s.line(c,long,.3);s.line(long,(end,long[1]),.3)
 if m=='invent_process':s.line(short,(c[0]+h/k,c[1]-h),.3)
 s.text(long[0]+1,long[1]+4.2,label,3.5,False)
def render(step,pdf,m=None):
 s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 shape=cq.importers.importStep(str(step)).val();f,t,a,b,c,d=views(shape);outline(s,f,F);outline(s,t,T);section(s,b if m=='swap_sections' else a,A,m!='missing_hatch',m=='false_full_A');section(s,a if m=='swap_sections' else b,B,m!='missing_hatch',False);section(s,c,C,m!='missing_hatch',m!='removed_V');section(s,d,(lambda p:(598+4*p[0],390-4*p[1])) if m=='wrong_G_geometry_scale' else D,m!='missing_hatch',m!='removed_G')
 s.text(514,19,'А-А',7);s.text(736,19,'Б-Б',7);s.text(562,160,'В-В',7);s.text(514,293,'Г-Г' if m!='wrong_caption' else 'Д-Д',7)
 for z in MARKS:mark(s,*z,m)
 # All authorized nominal dimensions, complete local individual tolerances only.
 s.hd(90,354,25,45,45,'132±0,2' if m!='wrong_L' else '131±0,2');s.vd(67,45,125,90,90,'40±0,1' if m!='wrong_H' else '40±0,2');s.vd(44,177,345,90,90,'84±0,2' if m!='wrong_W' else '85±0,2')
 s.vd(61,301,345,90,90,'22±0,1' if m!='wrong_A_near' else '21±0,1');s.vd(155,277,301,146,146,'12±0,05' if m!='wrong_A_narrow_tol' else '12±0,1');s.vd(322,253,301,306,306,'24±0,1' if m!='wrong_A_wide' else '23±0,1')
 s.hd(90,198,372,345,277,'54±0,1' if m!='wrong_A_step' else '55±0,1');s.hd(90,242,391,345,345,'76±0,1' if m!='wrong_B_station' else '77±0,1');s.hd(242,274,391,345,345,'16±0,05' if m!='wrong_B_width_tol' else '16±0,1')
 s.vd(615,45,77,598,498,'16±0,1' if m!='wrong_A_depth_tol' else '16±0,05');s.vd(269,45,97,274,274,'26±0,1' if m!='wrong_B_depth' else '25±0,1')
 s.hd(482,598,412,378,390,'58±0,1' if m!='wrong_lower_station' else '57±0,1');s.vd(415,378,390,430,482,'6±0,05' if m!='wrong_lower_height' else '6±0,1');s.vd(415,362,378,430,430,'8*')
 for i,(sid,t0,b0,right,c0,end,label) in enumerate(ROUGH):
  if m=='swap_ref_Ra' and i>=3:label='Ra 3,2' if i==3 else 'Ra 0,8'
  if m=='wrong_A_right_address' and i==1:t0=(726,77)
  rough(s,t0,b0,right,c0,end,label,'invent_process' if m=='invent_process' and i==0 else None)
 if m=='duplicate_left_Ra':rough(s,(489,77),(489,42),523,(493,42),521,'Ra 1,6')
 notes=['1. * Размер для справок.', '2. Остальные допуски и требования', '   к шероховатости не заданы.', '3. Материал, контроль и технология', '   не заданы.', '4. Учебная геометрия; не для производства.']
 for i,v in enumerate(notes):s.text(652,478+8*i,v,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.45)
 old(751,558,'Вставка с перекрёстными',3.5);old(751,565,'ступенчатыми пазами',3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0343.step',ROOT/'SPURV-0343.pdf')
