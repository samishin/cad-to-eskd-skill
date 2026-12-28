from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
T=lambda q:(175+2*q[0],250-2*q[1])
F=lambda q:(175+2*q[0],110-2*q[1])
A=lambda q:(435+2*q[0],185-2*q[1])
B=lambda q:(655+2*q[0],185-2*q[1])
C=lambda q:(450+5*(q[0]-37),390-5*(q[1]-13))
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def hatch(s,g,fn):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
  for q in pp[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
 s.c.restoreState()
def cut(s,g,fn,m,label):
 if m!='missing_rear_'+label:outline(s,g['full'],fn)
 if m!='missing_hatch_'+label:hatch(s,g,fn)
 lines(s,g['section'],fn)
def big(s,q,d):
 x,y=q;dx,dy=d;u=(x-5.5*dx,y-5.5*dy);s.poly([q,(u[0]-.85*dy,u[1]+.85*dx),(u[0]+.85*dy,u[1]-.85*dx)],fill=1)
def mark(s,q,d,u,label,m):
 if m=='reverse_'+label:d=(-d[0],-d[1])
 draw_tick(s,q,((-1 if q[0]==85 else 1),0) if label=='А' else (0,(1 if q[1]==338 else -1)),5,m,first=(label=='А' and q[0]==85),width=.8,first_vector=(-u[0],-u[1]))
 s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,d);s.text(q[0]-19*d[0]+4*u[0],q[1]-19*d[1]+4*u[1]+2,label,7)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path)
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();t,f,a,b=views(solid)
 outline(s,t,T);outline(s,f,F);cut(s,a,A,m,'A');cut(s,b,B,m,'B')
 s.text(435,100,'А-А',7);s.text(655,100,'Б-Б',7)
 s.center((85,250),(265,250),anchors=[T((0,0)),T((30,0))]);s.center((175,160),(175,340),anchors=[T((0,0)),T((0,19))])
 for x,y,r in [(30,0,14),(-18,-14,8),(0,19,6)]:
  c=T((x,y))
  if x!=30:s.center((c[0]-2*r-5,c[1]),(c[0]+2*r+5,c[1]),anchors=[c])
  if x!=0:s.center((c[0],c[1]-2*r-5),(c[0],c[1]+2*r+5),anchors=[c])
 s.hd(95,255,128,110,110,'⌀80' if m!='outer_text' else '⌀82')
 s.vd(275,74,110,255,255,'18' if m!='thick_text' else '19')
 s.vd(130,66,74,163,163,'4' if m!='boss_h_text' else '5')
 s.leader(T((-10/math.sqrt(2),10/math.sqrt(2))),(121,204),(90,204),'⌀20' if m!='bore_text' else '⌀22')
 for q in [T((-45,0)),T((45,0))]:mark(s,q,(0,-1),(1,0),'А',m)
 for q in [T((-18,-44)),T((-18,44))]:mark(s,q,(-1,0),(0,1),'Б',m)
 s.center((495,141),(495,188),anchors=[]);s.center((435,140),(435,193),anchors=[])
 s.vd(542,149,173,511.8,501,'12' if m!='depth1_text' else '13')
 s.center((627,139),(627,189),anchors=[])
 s.vd(750,149,165,655+2*math.sqrt(40**2-18**2),631,'8' if m!='depth2_text' else '9')
 q=T((30-14/math.sqrt(2),14/math.sqrt(2)));s.leader(q,(235,185),(275,185),'P1' if m!='swap_addresses' else 'P2')
 q=T((-18-8/math.sqrt(2),-14-8/math.sqrt(2)));s.leader(q,(108,312),(72,312),'P2' if m!='swap_addresses' else 'P1')
 q=T((-6,19));s.leader(q,(145,178),(110,178),'E1')
 ctr=A((37,13));s.circle(*ctr,19,.30);s.line((ctr[0]+19/math.sqrt(2),ctr[1]+19/math.sqrt(2)),(554,215),.30);s.line((554,215),(578,215),.30);s.text(566,212,'В',7)
 s.text(450,327,'В (5:1)',7);s.circle(450,390,47.5,.30)
 s.c.saveState();path=s.c.beginPath();path.circle(*s.p(450,390),47.5*U);s.c.clipPath(path,stroke=0,fill=0)
 if m!='detail_missing':cut(s,a,C,m,'C')
 s.c.restoreState()
 x=[60,95,145,195,245,295]; y=[379,394,409,424,439]
 for yy in y:s.line((x[0],yy),(x[-1],yy),.60 if yy in(y[0],y[-1]) else .30)
 for xx in x:s.line((xx,y[0]),(xx,y[-1]),.60 if xx in(x[0],x[-1]) else .30)
 rows=[['Поз.','X','Y','⌀1','⌀2'],['P1','30','0','28','6'],['P2','-18','-14','16','4'],['E1','0','19','12','-']]
 if m=='table_angle':rows[1][3]='29'
 if m=='table_mirror':rows[2][2]='14'
 if m=='table_swap':rows[1],rows[2]=rows[2],rows[1]
 for ii,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((x[j]+x[j+1])/2,y[ii]+10,tx,3.5)
 s.text(60,369,'Координаты и диаметры элементов, мм',3.5,False)
 notes=['1. X — вправо, Y — вверх на торцевом виде,','   начало координат — ось сквозного отверстия.','2. P1 и P2 — глухие прямые круговые конусы','   с плоским дном. Размер входа P1 относится','   к полной окружности до пересечения с краем.','3. Для P1, P2: ⌀1 — вход, ⌀2 — дно.','   Для E1: ⌀1 — наружный диаметр выступа.','4. Материал, Ra, допуски и технология не заданы.','5. Учебный лист. Не для производства.']
 for i,tx in enumerate(notes):s.text(652,444+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0311.step',ROOT/'SPURV-0311.pdf')
