from geometry import ROOT,validate_authority,views
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
import math,cadquery as cq,numpy as np
F=lambda q:(100+2*q[0],145-2*q[1]);R=lambda q:(190+2*q[0],145-2*q[1]);T=lambda q:(100+2*q[0],380-2*q[1]);A=lambda q:(440+2*q[0],145-2*q[1]);B=lambda q:(600+2*q[0],145-2*q[1]);V=lambda q:(760+2*q[0],145-2*q[1]);FNS=(F,R,T,A,B,V)
def line_row(row):
 a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
 if len(row)>2 and l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2)and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):return[a,b]
 return row
def actual_circle(row):
 if len(row)<12:return None
 p=np.asarray(row);dx=p-p[0]
 if np.linalg.matrix_rank(dx,tol=1e-6)<2:return None
 a=np.column_stack((2*dx,np.ones(len(p))));rhs=np.sum(dx*dx,axis=1);x=np.linalg.lstsq(a,rhs,rcond=None)[0];c=p[0]+x[:2];rr=np.linalg.norm(p-c,axis=1);r=float(np.mean(rr))
 if not .1<r<100 or np.max(np.abs(rr-r))>1e-6:return None
 angles=np.unwrap(np.arctan2(p[:,1]-c[1],p[:,0]-c[0]));diff=np.diff(angles);span=angles[-1]-angles[0]
 if abs(span)<math.radians(.4)or abs(span)>2*math.pi+1e-6 or (np.min(diff)<-1e-6 and np.max(diff)>1e-6):return None
 return tuple(c),r,math.degrees(float(angles[0])),math.degrees(float(span))
def lines(s,rr,fn,m=None):
 for row in rr:
  row=line_row(row);arc=actual_circle(row)
  if arc and m!='faceted_arcs':
   c,r,a,span=arc;cx,cy=fn(c);s.arc(cx,cy,2*r,a,span,.60);continue
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn,m=None):lines(s,g['sharp']+g['silhouette'],fn,m)
def section(s,g,fn,m,label):
 if m!='missing_rear_'+label:outline(s,g['full'],fn,m)
 if m!='missing_hatch_'+label:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p)for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 lines(s,g['section'],fn,m)
def plus(q,d,t):return(q[0]+d[0]*t,q[1]+d[1]*t)
def cut_mark(s,q,out,d,lab,anchor,m):
 if m=='reverse_'+lab:d=(-d[0],-d[1])
 oa,ia=(4,4.2)if m=='wrong_offset'else(2.5,3.5)if m=='short_stroke'else(2.5,5.7)
 s.line(plus(q,out,oa),plus(q,out,-ia),.8);s.line(plus(q,d,-13),q,.30)
 b=plus(q,d,-5.5);n=(-d[1],d[0]);w=5.5*math.tan(math.radians(8.75));s.poly([q,plus(b,n,w),plus(b,n,-w)],fill=1);s.text(*anchor,lab,7)
def marks():
 out=[]
 for yy,lab in ((360,'А'),(316,'Б'),(260,'В')):
  for x,sign in ((40,-1),(160,1)):
   q=(x,yy);o=(sign,0);d=(0,-1);anchor=(x+sign*5,yy+22);out.append((q,o,d,lab,anchor))
 return out
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
def point(fn,cx,cz,r,ang):
 a=math.radians(ang);return fn((cx+r*math.cos(a),cz+r*math.sin(a)))
ROWS1=[('Участок','X начало; конец','Z срединный'),('Полоса 1','0; 12','0'),('Полоса 2','-10; 12','20'),('Полоса 3','-10; 4','44')]
ROWS2=[('Переход','X; Z центра','R внутр.; наруж.','Угол'),('1-й','12; 10','9; 11','180°'),('2-й','-10; 32','11; 13','180°')]
ROWS3=[('Элемент','Угол нач.; кон.','Y начало; конец'),('Окно W','-40°; -10°','20; 45'),('Вырез N','130°; 170°','0; 14')]
LEADS=[
 (point(A,-10,32,12,130),(385,48),(365,48),'N'),
 (point(B,12,10,10,-40),(657,159),(680,159),'W'),
 (point(V,12,10,9,0),(790,117),(770,117),'R9'),
 (point(V,12,10,11,-60),(810,159),(830,159),'R11'),
 (point(V,-10,32,11,180),(732,95),(750,95),'R11'),
 (point(V,-10,32,13,135),(700,47),(686,47),'R13'),
 (V((0,0)),(741,158),(710,158),'O')]
NOTES=['1. Материал, допуски и шероховатость не заданы.','2. Развёртка, технология и контроль не заданы.','3. Учебный лист. Не для производства.']
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();gs=views(solid)
 for g,fn in zip(gs[:3],FNS):outline(s,g,fn,m)
 for g,fn,lab in zip(gs[3:],FNS[3:],('A','B','V')):section(s,g,(lambda q:(600+q[0],145-q[1]))if m=='wrong_scale_B'and lab=='B'else fn,m,lab)
 for text,x,y in [('А-А',440,42),('Б-Б'if m!='wrong_caption'else'А-А',600,42),('В-В',760,42),('Г',270,42)]:s.text(x,y,text,7)
 for a in marks():cut_mark(s,*a,m)
 # Actual displaced sight Г: observer +X, arrow in XZ projection looking toward −X.
 q=(162,91);d=(1,0)if m=='reverse_sight'else(-1,0);base=plus(q,d,-5.5);n=(-d[1],d[0]);w=5.5*math.tan(math.radians(8.75))
 s.line(plus(q,d,-13),q,.30);s.poly([q,plus(base,n,w),plus(base,n,-w)],fill=1);s.text(174,83,'Г',7)
 # Actual overall envelope dimensions: X width and Z height reference, Y length independent.
 s.hd(54,146,199,220,220,'46*'if m!='wrong_width_label'else'45*')
 s.vd(35,55,147,80,100,'46*'if m!='wrong_height_label'else'45*')
 s.hd(190,350,172,147,147,'80'if m!='wrong_length_label'else'81')
 s.text(190,221,'Три прямолинейных участка, мм',3.5,False)
 table(s,(190,285,410,510),231,ROWS1)
 s.text(190,291,'Два полуцилиндрических перехода, мм',3.5,False)
 table(s,(190,285,385,490,560),301,ROWS2)
 s.text(190,351,'Угловые адреса вырезов, град; мм',3.5,False)
 table(s,(190,285,410,560),361,ROWS3 if m!='wrong_window_range'else ROWS3[:1]+[('Окно W','-40°; -10°','20; 44'),ROWS3[2]])
 for y,t in [(410,'Углы в плоскости XZ: от +X против часовой.'),(419,'Нормальная толщина 2 по всей форме.'),(428,'Окно W замкнуто, вырез N открыт к торцу Y0.'),(437,'Четыре касательных стыка без разрывов.'),(446,'* Размер для справок.'),(455,'O — середина торца нижней полосы на В-В.'),(464,'От O: +X вправо, +Z вверх на В-В.'),(473,'Начало Y — передний торец; +Y вправо на виде Г.')]:s.text(190,y,t,3.5,False)
 for i,(q,b,e,lab) in enumerate(LEADS):
  if i==0 and m=='wrong_N_address':q=(q[0]+5,q[1])
  if i==1 and m=='wrong_W_address':q=(q[0],q[1]-5)
  if i==2 and m=='wrong_radius_address':q=(q[0]+4,q[1])
  s.leader(q,b,e,lab)
 # Center crosses for the exact cylinder-axis XZ locations in intact section В-В.
 if m!='missing_axis':
  for cx,cz in [(12,10),(-10,32)]:
   x,y=V((cx,cz));s.center((x-5,y),(x+5,y),anchors=[(x,y)]);s.center((x,y-5),(x,y+5),anchors=[(x,y)])
 for i,tx in enumerate(NOTES if m!='invent_Ra'else ['1. Остальные поверхности Ra 3,2.',*NOTES[1:]]):s.text(652,504+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0406',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,t in enumerate(('Панель учебная','с двумя встречными','полуцилиндрическими переходами')):s.text(751,555+8*i,t,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0406.step',ROOT/'SPURV-0406.pdf')
