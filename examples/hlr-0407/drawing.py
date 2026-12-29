from geometry import ROOT,validate_authority,views
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
import math,cadquery as cq,numpy as np
F=lambda q:(100+2*q[0],245-2*q[1]);R=lambda q:(230+2*q[0],245-2*q[1]);T=lambda q:(100+2*q[0],365-2*q[1]);D=lambda q:(100+2*q[0],65-2*q[1]);A=lambda q:(380+2*q[0],245-2*q[1]);B=lambda q:(535+2*q[0],245-2*q[1]);V=lambda q:(700+2*q[0],165-2*q[1]);FNS=(F,R,T,D,A,B,V)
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
def actual_ellipse(row):
 if len(row)<12:return None
 p=np.asarray(row)
 for h,k,r in ((23,.15,16),(23,.15,20),(26,.15,16),(26,.15,20),(36,.12,17),(36,.12,20),(39,.12,17),(39,.12,20)):
  rz=r*k;z=((p[:,0]/r)**2+((p[:,1]-h)/rz)**2)
  if np.max(np.abs(z-1))>.02 or max(abs(z[0]-1),abs(z[-1]-1))>1e-6:continue
  angles=np.unwrap(np.arctan2((p[:,1]-h)/rz,p[:,0]/r));d=np.diff(angles);span=angles[-1]-angles[0]
  if abs(span)<math.radians(.4)or abs(span)>2*math.pi+1e-6 or (np.min(d)<-1e-6 and np.max(d)>1e-6):continue
  return (0,h),r,rz,math.degrees(float(angles[0])),math.degrees(float(span))
 return None
def lines(s,rr,fn,m=None):
 for row in rr:
  row=line_row(row);arc=actual_circle(row)
  if arc and m!='faceted_arcs':
   c,r,a,span=arc;cx,cy=fn(c);s.arc(cx,cy,2*r,a,span,.60);continue
  ellipse=actual_ellipse(row) if fn in (F,R) else None
  if ellipse and m!='faceted_arcs':
   c,rx,rz,a,span=ellipse;cx,cy=fn(c);s.c.setLineWidth(.60*U);s.c.arc(*s.p(cx-2*rx,cy+2*rz),*s.p(cx+2*rx,cy-2*rz),startAng=a,extent=span);continue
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
 return [
 ((48,365),(-1,0),(0,-1),'А',(43,385)),((152,365),(1,0),(0,-1),'А',(157,385)),
 ((100,313),(0,-1),(-1,0),'Б',(120,310)),((100,417),(0,1),(-1,0),'Б',(120,425)),
 ((48,196),(-1,0),(0,1),'В',(43,178)),((152,196),(1,0),(0,1),'В',(157,178))]
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
ROWS=[('Канавка','Ø дна*','Z на оси','Направление уклона'),
 ('К1','32','23; 26','+X: 0,15'),
 ('К2','34','36; 39','-Y: 0,12')]
NOTES=['1. Материал, допуски и шероховатость не заданы.','2. Рабочие свойства, технология и контроль не заданы.','3. Учебный лист. Не для производства.']
LEADS=[(A((-16,22.1)),(330,186),(310,186),'Ø32'),
 (B((-17,39.54)),(480,153),(461,153),'Ø34'),
 (D((10.5,0)),(135,43),(155,43),'Ø5')]
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();gs=views(solid)
 for g,fn in zip(gs[:4],FNS):outline(s,g,fn,m)
 for g,fn,lab in zip(gs[4:],FNS[4:],('A','B','V')):section(s,g,(lambda q:(535+q[0],245-q[1]))if m=='wrong_scale_B'and lab=='B'else fn,m,lab)
 for text,x,y in [('А-А',380,105),('Б-Б'if m!='wrong_caption'else'А-А',535,105),('В-В',700,105),('Г',230,105)]:s.text(x,y,text,7)
 for a in marks():cut_mark(s,*a,m)
 q=(151,158);d=(1,0)if m=='reverse_sight'else(-1,0);base=plus(q,d,-5.5);n=(-d[1],d[0]);w=5.5*math.tan(math.radians(8.75));s.line(plus(q,d,-13),q,.30);s.poly([q,plus(base,n,w),plus(base,n,-w)],fill=1);s.text(164,170,'Г',7)
 s.vd(33,125,245,72,72,'60'if m!='wrong_height_label'else'61')
 s.hd(72,128,118,125,125,'Ø28');s.hd(60,140,267,225,225,'Ø40')
 s.vd(171,225,245,140,128,'10');s.vd(171,125,145,128,140,'10')
 s.vd(438,188.2,194.2,412,412,'3'if m!='wrong_width_A'else'2')
 s.vd(592,171.08,177.08,569,569,'3'if m!='wrong_width_B'else'4')
 s.vd(438,235,245,401,401,'5'if m!='wrong_H_depth_label'else'6')
 s.hd(100,116,17,65,65,'8'if m!='wrong_H_offset_label'else'9',short=True)
 for i,(q,b,e,lab) in enumerate(LEADS):
  if i==0 and m=='wrong_A_address':q=(q[0]+5,q[1])
  if i==1 and m=='wrong_B_address':q=(q[0]+4,q[1])
  if i==2 and m=='wrong_H_address':q=(q[0],q[1]+4)
  s.leader(q,b,e,lab)
 if m!='missing_axis':
  for cx,cy in ((100,365),(100,65)):
   s.center((cx-45,cy),(cx+45,cy),anchors=[(cx,cy)]);s.center((cx,cy-45),(cx,cy+45),anchors=[(cx,cy)])
  s.center((116,57),(116,73),anchors=[(116,65)])
  for cx in (100,230,380,535):s.center((cx,120),(cx,250),anchors=[(cx,185)])
 s.text(300,299,'Геометрические адреса канавок, мм',3.5,False)
 table(s,(300,370,430,515,630),309,ROWS if m!='wrong_slope'else [ROWS[0],('К1','32','23; 26','-X: 0,15'),ROWS[2]])
 for y,t in [(353,'К1: z=23+0,15x и z=26+0,15x.'),(362,'К2: z=36-0,12y и z=39-0,12y.'),(371,'Осевая ширина каждой канавки 3.'),(380,'Уклоны к XY: К1 8,53°; К2 6,84° (справ.).'),(389,'Отсчёт Z от нижнего торца; X, Y от оси.'),(398,'+X вправо на А-А; +Y вправо на Б-Б.'),(407,'Отверстие Ø5: центр X8; Y0; плоское дно.'),(416,'* Размер для справок.'),(425,'Обе крайние шейки Ø28.'),(434,'Ширина по нормали: К1 2,9668; К2 2,9786 (справ.).')]:s.text(300,y,t,3.5,False)
 for i,tx in enumerate(NOTES if m!='invent_Ra'else ['1. Остальные поверхности Ra 3,2.',*NOTES[1:]]):s.text(652,504+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0407',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,t in enumerate(('Ролик учебный','с двумя разнонаклонными','кольцевыми канавками')):s.text(751,555+8*i,t,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0407.step',ROOT/'SPURV-0407.pdf')
