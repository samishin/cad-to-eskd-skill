"""A1, true removed sections and longitudinal full cut, authorial support coordinates."""
from geometry import ROOT,views,SCRIPTS,closed_loops,R
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
def F(p):return (80+2*p[0],110-2*p[1])
def T(p):return (80+2*p[0],300-2*p[1])
def A(p):return (450+2*p[0],130-2*p[1])
def B(p):return (650+2*p[0],130-2*p[1])
def C(p):return (450+2*p[0],270-2*p[1])
def D(p):return (80+2*p[0],470-2*p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for aa,bb in zip(l,l[1:]):
   if math.dist(aa,bb)>1e-8:s.line(fn(aa),fn(bb),.6)
def hatching(s,lines,fn):
 p=s.c.beginPath()
 for line in closed_loops(lines):
  pts=[fn(q) for q in line];p.moveTo(*s.p(*pts[0]))
  for q in pts[1:]:p.lineTo(*s.p(*q))
  p.close()
 s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.3)
 s.c.restoreState()
def removed(s,g,fn,mut=None):
 if mut!='no_hatch':hatching(s,g['section'],fn)
 # Section = actual planar intersection only, never full rear contours.
 for line in g['section']:
  for aa,bb in zip(line,line[1:]):
   if math.dist(aa,bb)>1e-8:s.line(fn(aa),fn(bb),.6)
 if mut=='wrong_full_section':outline(s,g['full'],fn)
def mark(s,tip,d,t):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(x-16*dx,y-16*dy+1,t,7)
def table(s,cols,y,rows,title,sz=3.5):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+9*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,t,sz)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0327 — Профиль фасонный')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,a,b,c,d=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6)
 outline(s,f,F);outline(s,t,T)
 for g,fn in ((c if mut=='wrong_station' else a,A),(b,B),(c,C)):removed(s,g,fn,mut)
 if mut!='no_hatch':hatching(s,d['section'],D)
 outline(s,d['full'],D)
 s.text(492,45,'А–А' if mut!='wrong_label' else 'Б–Б',7);s.text(695,45,'Б–Б',7);s.text(503,185,'В–В',7);s.text(180,342,'Г–Г',7)
 for xx,lab in ((120,'А'),(170,'Б'),(240,'В')):
  for yy in (175,312):mark(s,(xx,yy),(1 if mut=='reverse_A' and lab=='А' else -1,0),lab)
 for xx in (65,295):mark(s,(xx,90),(0,1),'Г')
 s.hd(80,280,130,110,110,'100' if mut!='wrong_length' else '101')
 if mut=='old_step_address':s.hd(80,180,490,470,470,'50*')
 else:s.hd(80,180,152,220,200,'50*')
 for x0,x1,y,t0 in ((450,534.8,150,'42,4*'),(650,740.8,150,'45,4*'),(450,557.2,290,'53,6*')):
  s.hd(x0,x1,y,y-20,y-20,t0)
 rows=[('X, мм','W, мм','H, мм','S, мм'),('0','40','28','60'),('50 (до)','46','31','68'),('50 (после)','50' if mut!='wrong_step_table' else '49','31','68'),('100','56','34','76')]
 table(s,(620,669,722,772,827),200,rows,'Координаты плоскостей по станциям',3.3)
 s.text(620,256,'Y=0; Z=0; Y=W; Z=H; Y+Z=S.',3.5,False)
 s.text(620,265,'Между станциями W, H, S линейны.',3.5,False)
 s.text(620,274,'До и после ступени X=50.',3.5,False)
 s.text(450,312,'А-А: X=20; Б-Б: X=45; В-В: X=80.',3.5,False)
 s.text(450,321,'Г-Г: Z=10. Вынесенные сечения А–В.',3.5,False)
 notes=['1. X вдоль профиля, Y вправо в', '    сечениях, Z вверх.', '2. Начало X=Y=Z=0 в левом торце.', '3. * Размеры для справок.', '4. Материал, допуски и Ra не заданы.', '5. Учебный лист. Не для производства.']
 for i,z in enumerate(notes):s.text(652,470+8.5*i,z,3.5,False)
 form1(s,designation='СПУРВ.0327',name='Профиль фасонный',material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0327.step',ROOT/'SPURV-0327.pdf')
