from geometry import ROOT,validate_authority,views
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
import math,cadquery as cq,numpy as np
F=lambda q:(220+2*q[0],300-2*q[1]);T=lambda q:(220+2*q[0],490-2*q[1]);R=lambda q:(42+2*q[0],300-2*q[1]);A=lambda q:(345+2*q[0],125-2*q[1]);B=lambda q:(510+2*q[0],125-2*q[1]);V=lambda q:(675+2*q[0],125-2*q[1]);G=lambda q:(435+2*q[0],325-2*q[1]);E=lambda q:(655+2*q[0],325-2*q[1]);FNS=(F,T,R,A,B,V,G,E)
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
 for theta,lab,rad in ((15,'А',8),(31,'Б',18),(70,'В',20)):
  a=math.radians(theta);u=(math.cos(a),-math.sin(a));d=(-math.sin(a),-math.cos(a))
  for r,sign in ((rad,-1),(58,1)):
   q=plus((220,490),u,2*r);way=(u[0]*sign,u[1]*sign);anchor=(264,496)if lab=='Б'and sign==-1 else plus(plus(q,d,-18),way,5);out.append((q,way,d,lab,anchor))
 for q,o,lab,anchor in [((168,290),(-1,0),'Г',(165,271)),((334,290),(1,0),'Г',(345,271)),((28,276),(-1,0),'Д',(35,257)),((153,276),(1,0),'Д',(160,257))]:out.append((q,o,(0,1),lab,anchor))
 return out
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
def angular(s,c,r,start,sweep,lab):
 a0=math.radians(start);a1=math.radians(start+sweep);a=(c[0]+r*math.cos(a0),c[1]-r*math.sin(a0));b=(c[0]+r*math.cos(a1),c[1]-r*math.sin(a1));s.arc(*c,r,start,sweep,.30);s.arrow(*a,math.sin(a0),math.cos(a0));s.arrow(*b,-math.sin(a1),-math.cos(a1));aa=(a0+a1)/2;s.text(c[0]+(r+9)*math.cos(aa),c[1]-(r+9)*math.sin(aa),lab,3.5)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();gs=views(solid)
 for g,fn in zip(gs[:3],FNS):outline(s,g,fn,m)
 for g,fn,lab in zip(gs[3:],FNS[3:],('A','B','V','G','D')):section(s,g,(lambda q:(510+q[0],125-q[1]))if m=='wrong_scale_B'and lab=='B'else fn,m,lab)
 for text,x,y in [('А-А',410,43),('Б-Б'if m!='wrong_caption'else'А-А',575,43),('В-В',740,43),('Г-Г',470,188),('Д-Д',690,188)]:s.text(x,y,text,7)
 for a in marks():cut_mark(s,*a,m)
 # Actual horizontal angle from source radial limits; external dimension.
 c=(220,490)
 for angle in (0,110):
  a=math.radians(angle);u=(math.cos(a),-math.sin(a));s.line(plus(c,u,98),plus(c,u,152),.30)
 angular(s,c,150,0,110,'110°'if m!='wrong_sector_label'else'111°')
 # Actual overall axial height 31, from bottom z=-1 and top z30.
 s.vd(366,240,302,318,300,'31*'if m!='wrong_height_label'else'32*')
 # Coordinates and exact true normal thickness independent of external projected size.
 s.text(35,25,'Меридиональное сечение',3.5,False)
 table(s,(35,106,168,240,310),35,[('Участок','R внутр.','R наруж.','Z'),('Плоский','25','40','-1; 1'),('Тор (r)','7','9','центр Z8'),('Цилиндр','47','49','8–30')],11)
 s.text(35,90,'Центр образующей тора: R40; Z8.',3.5,False)
 s.text(35,99,'Тор: r7 и r9 — радиусы образующей.',3.5,False)
 s.text(35,108,'Нормальная толщина 2 по всей форме.',3.5,False)
 s.text(35,117,'Плоская и цилиндрическая части касательны',3.5,False)
 s.text(35,126,'к тороидальному участку.',3.5,False)
 s.text(35,143,'Угловые адреса вырезов, град; мм',3.5,False)
 table(s,(35,102,171,240,310),153,[('Элемент','Угол нач.','Угол кон.','Границы'),('Окно W','25','37','Z3–16'if m!='wrong_window_range'else'Z4–16'),('Вырез N','65','76','R25–31')],11)
 s.text(35,197,'Окно W — сквозь стенку на переходе.',3.5,False)
 s.text(35,206,'Вырез N — открыт к внутренней кромке.',3.5,False)
 s.text(35,215,'Начало углов — луч +X.',3.5,False)
 s.text(35,224,'* Размер для справок.',3.5,False)
 # Physical leaders identify each actual feature in top/horizontal views.
 # Top notch at r31 midpoint theta70.5, side window in horizontal section z12 theta31.
 u=(math.cos(math.radians(70.5)),-math.sin(math.radians(70.5)));q=plus(c,u,60 if m=='wrong_N_address'else 62);b=plus(q,(.7,.7),17);s.leader(q,b,(265,b[1]),'N')
 cu=(655,325);a=math.radians(27 if m=='wrong_W_address'else 25);q=plus(cu,(math.cos(a),-math.sin(a)),96);b=(755,253);s.leader(q,b,(790,b[1]),'W')
 # Visible center datum for angular coordinates; no geometric tolerance assigned.
 if m!='missing_axis':s.center((210,490),(231,490),anchors=[c]);s.center((220,479),(220,501),anchors=[c])
 notes=['1. Материал, допуски и шероховатость не заданы.','2. Развёртка, технология и контроль не заданы.','3. Учебный лист. Не для производства.']
 if m=='invent_Ra':notes[0]='1. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,504+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0399',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,t in enumerate(('Панель учебная','секторная с тороидальным','переходом')):s.text(751,555+8*i,t,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0399.step',ROOT/'SPURV-0399.pdf')
