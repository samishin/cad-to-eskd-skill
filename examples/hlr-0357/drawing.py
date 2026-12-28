"""One A1 assembly: true principal lower projection, directed end view, two removed sections."""
import math,csv,hashlib
from functools import lru_cache
from pathlib import Path
from geometry import ROOT,R,views,read_occurrences,closed_loops,radial
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(540+2*p[0],110-2*p[1])
T=lambda p:(80+2*p[0],76-2*p[1])
A=lambda p:(90+5*p[0],320-5*p[1])
B=lambda p:(480+5*p[0],320-5*p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(*read_occurrences(path))
def segments(data,keys):
 seen=set()
 for k in keys:
  for line in data[k]:
   for a,b in zip(line,line[1:]):
    key=tuple(sorted((tuple(round(v,5) for v in a),tuple(round(v,5) for v in b))))
    if key not in seen and math.dist(a,b)>1e-8:seen.add(key);yield a,b
def outline(s,g,fn,keys=('sharp','silhouette')):
 for a,b in segments(g,keys):s.line(fn(a),fn(b),.6)
def hatching(s,g,fn,sg):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in (range(0,1450,4) if sg>0 else range(-594,842,4)):s.line((k,0),(k+(-594 if sg>0 else 594),594),.3)
 s.c.restoreState()
def mark(s,tip,d,t,label,section=True,mut=None):
 x,y=tip;dx,dy=d
 if section:
  out=-1 if y==55 else 1;outer,inner=(3,3) if mut=='old_terminal_tick' else (5.7,2.5) if mut=='wrong_outside_tick' else (2.5,3.5) if mut=='short_terminal_tick' else (2.5,5.7);s.line((x,y+out*outer),(x,y-out*inner),.8)
 length=9 if mut=='old_terminal_tick' or (not section and mut=='short_sight_shaft') else 10.5
 s.line((x-length*dx,y-length*dy),(x,y),.6)
 base=(x-5.2*dx,y-5.2*dy);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*dy,base[1]+w*dx),(base[0]+w*dy,base[1]-w*dx)],fill=1)
 s.text(*label,t,7)
MARKS=[((100,55),(-1,0),'А',(115,52),True),((100,195),(-1,0),'А',(115,192),True),((230,55),(-1,0),'Б',(245,52),True),((230,195),(-1,0),'Б',(245,192),True),((399,125),(-1,0),'В',(413,121),False)]
def pos(s,anchor,elbow,end,n):
 s.line(anchor,elbow,.3);s.line(elbow,end,.3);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
def pol(c,r,t):return radial(c,r,t)
C1=R['shell']['main_curve'][0]['center_yz'];C2=R['shell']['main_curve'][1]['center_yz']
# Actual outer/inner contour radius refs, not a normative independent part drawing.
def radnote(fn,C,r,t,label,d=30,side=1,inward=False):
 anchor=fn(pol(C,r,t));theta=math.radians(t);sg=-1 if inward else 1
 elbow=(anchor[0]+sg*d*math.cos(theta),anchor[1]-sg*d*math.sin(theta));end=(elbow[0]+side*24,elbow[1])
 return anchor,elbow,end,label
RADS=[radnote(A,C1,51,100,'R51*',39,-1),radnote(A,C2,81,75,'R81*',39,1),radnote(A,R['shell']['left_outward_curve_traversed_reverse_from_main_start'][0]['center_yz'],6,155,'R6*',25,-1),radnote(A,R['shell']['right_outward_curve'][0]['center_yz'],7,30,'R7*',23,1),radnote(A,R['shell']['right_outward_curve'][2]['center_yz'],4,-45,'R4*',32,1),radnote(B,C2,75,74.5,'R75*',45,-1,True)]
# Radius notes use a short radial arrow on the actual curve with no inferred center datum.
POS=[(T((55,-52.1)),(160,204),(140,204),1),(B(pol(C2,77,74.5)),(674,359),(696,359),2)]
NOTES=['1. * Размеры для справок.',
'2. Сечение А–А: X=10; Б–Б: X=75.',
'    X от левого торца поз. 1.',
'3. Поз. 2 — сектор 7°, R75 / R79,',
'    контакт по R79; способ крепления',
'    и посадка не заданы.',
'4. Материал, допуски, контроль,',
'    свойства и развёртка не заданы.',
'5. Учебная КД. Не для производства.']
def render(step,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' — '+R['name'])
 f,t,a,b=view_data or actual(str(Path(step).resolve()),sha(step));s.rect(20,5,836,589,.6)
 outline(s,t,T);outline(s,f,F)
 for data,fn,label in ((a,A,'А–А'),(b,B,'Б–Б')):
  for n,g in data.items():
   if n=='O2_RAIL' and mut=='missing_rail_hatch':pass
   else:hatching(s,g,fn,1 if n=='O1_PANEL' else -1)
   outline(s,g,fn,('section',))
  s.text(225 if label=='А–А' else 615,244,label if mut!='wrong_label' else 'Б–Б',7)
  s.text(225 if label=='А–А' else 615,254,'(5:1)',5)
 s.text(592,69,'В',7)
 for tip,d,t0,lab,section in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and t0=='А' else d,t0,lab,section,mut)
 s.hd(80,380,230,T((0,-52.760086))[1],T((150,-52.760086))[1],'150*' if mut!='wrong_length' else '151*')
 s.hd(80,120,216,T((0,-52.760086))[1],T((20,-40.206219))[1],'20')
 s.hd(120,340,216,T((20,-40.206219))[1],T((130,-40.206219))[1],'110*')
 for anchor,elbow,end,k in POS:pos(s,anchor,elbow,end,1 if mut=='wrong_position' and k==2 else k)
 for i,(anchor,elbow,end,label) in enumerate(RADS):
  if i==0 and mut=='wrong_radius':label='R52*'
  s.leader(anchor,elbow,end,label)
 # True normal thickness in straight left free return of A–A, dimension points on exact parallel faces
 y=A((-3.289899283371657,-9))[1];a1=A((-4.289899283371657,-9))[0];a2=A((-2.289899283371657,-9))[0]
 s.hd(a1,a2,398,y,y,'2*',short=True)
 # Independent source-confirmed straight lengths, reference on assembly drawing only.
 l0,l1=A((-4.289899283371657,-4.698463103929542)),A((-4.289899283371657,-12.69846310392954))
 r0,r1=A((52.76008625266545,-9.803695741335684)),A((52.76008625266545,-21.803695741335684))
 h0,h1=A((42.76008625266545,-25.803695741335684)),A((48.76008625266545,-25.803695741335684))
 s.vd(53,l0[1],l1[1],l0[0],l1[0],'8*' if mut!='wrong_return' else '9*')
 s.vd(406,r0[1],r1[1],r0[0],r1[0],'12*')
 s.hd(h0[0],h1[0],477,h0[1],h1[1],'6*')
 s.text(40,510,'Справочные углы дуг поз. 1:',4.2,False)
 s.text(40,519,'R51 — 25°; R81 — 20°; R6 — 70°; R7 — 65°; R4 — 90°.',3.5,False)
 for i,q in enumerate(NOTES):s.text(652,457+8*i,q,3.5,False)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True)
 s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mut=None):
 s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' — Спецификация');s.rect(20,5,205,292,.5)
 for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
 for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
 for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
 def heading(y,t):
  s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.25),(112+w,y+1.25),.24)
 heading(33.6,'Документация')
 s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'] if mut!='wrong_document' else 'СПУРВ.0347 СБ',3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
 heading(57.6,'Детали')
 for i,row in enumerate(R['parts']):
  y=65.6+8*i;s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False);s.text(178,y,str(2 if mut=='wrong_quantity' and i==1 else 1),3.4)
  s.text(184,y,'Не выпущ.' if mut!='fake_release' else 'Выпущен',2.4,False)
 if mut=='fake_weld_part':s.text(36,89.6,'4',3.4);s.text(112,89.6,'Сварной шов',3.3,False);s.text(178,89.6,'2',3.4)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in [p['occurrence_id']])
if __name__=='__main__':
 render(ROOT/'SPURV-0357.step',ROOT/'SPURV-0357.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
