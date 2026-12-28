"""One A1 real views/full cuts, four source-authorized separate roughness locations."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(85+2*p[0],135-2*p[1])
T=lambda p:(85+2*p[0],350-2*p[1])
A=lambda p:(480+2*p[0],135-2*p[1])
B=lambda p:(480+2*p[0],295-2*p[1])
C=lambda p:(480+2*p[0],445-2*p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(read_model(path))
def segments(data,keys):
 seen=set()
 for k in keys:
  for row in data[k]:
   for a,b in zip(row,row[1:]):
    key=tuple(sorted((tuple(round(v,5) for v in a),tuple(round(v,5) for v in b))))
    if key not in seen and math.dist(a,b)>1e-8:seen.add(key);yield a,b
def outline(s,g,fn,keys=('sharp','silhouette')):
 for a,b in segments(g,keys):s.line(fn(a),fn(b),.60)
def hatch(s,g,fn):
 path=s.c.beginPath()
 for row in closed_loops(g['section']):
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.3)
 s.c.restoreState()
def add(p,d,L):return(p[0]+L*d[0],p[1]+L*d[1])
MARKS=[((60,334),(0,-1),(-1,0),'А',(46,346)),((350,334),(0,-1),(1,0),'А',(360,346)),((255,166),(-1,0),(0,-1),'Б',(270,174)),((255,366),(-1,0),(0,1),'Б',(270,375)),((60,270),(0,-1),(-1,0),'В',(46,282)),((350,270),(0,-1),(1,0),'В',(360,282))]
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 s.line(add(tip,d,-15),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1);s.text(*anchor,lab,7)
# (source id, true surface point, lower shelf elbow/end, symbol vertex/end, exact label, method)
ROUGH=[
 ('P_top',A((31,38)),(555,42),590,(560,42),590,'Ra 1,6','removal'),
 ('Q_top',B((74,36)),(655,200),691,(660,200),691,'Rz 80','no_removal'),
 ('U_floor',C((33,10.5)),(524,403),558,(529,403),558,'Ra 3,2','removal'),
 ('V_floor',B((38,10+20/7)),(523,250),558,(528,250),558,'Rz 40','no_removal')]
def rough_geometry(t,b,right,c,end):
 h=3.5;H=8.75;k=math.sqrt(3);short=(c[0]-h/k,c[1]-h);long=(c[0]+H/k,c[1]-H)
 return {'strokes':[(b,(right,b[1])),(b,t),(short,c),(c,long),(long,(end,long[1]))],'bar':(short,(c[0]+h/k,c[1]-h)),'ring':((c[0],c[1]-2*h/3),h/3),'text':(long[0]+1,long[1]+4.2),'upper_shelf':long[1]}
def rough(s,t,b,right,c,end,label,state,mut=None):
 q=rough_geometry(t,b,right,c,end);dx,dy=t[0]-b[0],t[1]-b[1];m=math.hypot(dx,dy)
 for a,v in q['strokes']:s.line(a,v,.3)
 s.arrow(*t,dx/m,dy/m)
 if state=='removal' and mut!='missing_bar':s.line(*q['bar'],.3)
 if state=='no_removal' and mut!='missing_ring':
  cc,rad=q['ring'];s.circle(*cc,rad,.30)
 s.text(*q['text'],label,3.5,False)
COLS=(40,100,170,269,425)
ROWS=[('Элемент','X, мм','Y, мм','Z, мм / данные'),('P','10–52','4–14','35–41 (по X)'),('Q','72–108','68–80','34–38 (по Y)'),('U','18–48','20–60','8–13 (по X)'),('V','68–103','18; верх 60/53','10–16 (по Y)')]
DATA_NOTES=['X, Y от левого нижнего угла основания; Z от плоскости низа.',
'Боковые плоскости: Xmin=-Z/8; Xmax=120+Z/8.',
'V: верхняя граница Y=60-(X-68)/5; при X68 — 60, X103 — 53.',
'Дно V: Z=10+(Y-18)/7. P, Q, U: линейные наклонные плоскости.',
'Высоты P, Q, U, V в таблице относятся к собственным границам.']
NOTES=['1. * Размеры для справок.',
'2. Четыре местных требования поверхности',
'    заданы учебным источником.',
'    Остальные поверхности не нормированы.',
'3. Материал, допуски, припуски, состояние',
'    заготовки и технология не заданы.',
'4. Учебная КД. Не для производства.']
def render(step,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 f,t,aa,bb,cc=view_data or actual(str(Path(step).resolve()),sha(step))
 outline(s,f,F);outline(s,t,T)
 for (g,z),fn,tag in [(aa,A,'A'),(bb,B,'B'),(cc,C,'C')]:
  if mut!='missing_hatch':hatch(s,z,fn)
  if mut=='section_only' and tag=='B':outline(s,z,fn,('section',))
  else:outline(s,g,fn)
 s.text(600,24,'А–А' if mut!='wrong_label' else 'Б–Б',7);s.text(555,190,'Б–Б',7);s.text(600,350,'В–В',7)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 s.hd(85,325,153,135,135,'120' if mut!='wrong_length' else '121');s.vd(45,71,135,77,85,'32');s.vd(375,182,350,333,333,'84')
 # P and Q endpoint heights reference the authoritative coordinate table.
 s.vd(453,65,135,500,480,'35*');s.vd(750,53,135,584,720,'41*')
 s.vd(710,227,295,616,648,'34*');s.vd(730,219,295,640,648,'38*')
 # Actual 4 mm lateral displacement is derived from Z32 and X(z) law; reference only.
 s.hd(472,480,156,71,135,'4*',short=True)
 for tx,xy in [('P',(31,9)),('Q',(90,74)),('U',(33,40)),('V',(85,36))]:s.text(*T(xy),tx if mut!='swap_PQ_tags' else {'P':'Q','Q':'P','U':'U','V':'V'}[tx],5)
 for sid,t0,b0,right,c,end,label,state in ROUGH:
  if mut=='wrong_P_surface' and sid=='P_top':t0=A((31,32))
  if mut=='swap_surface_values' and sid in ('P_top','U_floor'):label='Ra 3,2' if sid=='P_top' else 'Ra 1,6'
  if mut=='wrong_parameter' and sid=='Q_top':label='Ra 80'
  if mut=='wrong_method' and sid=='V_floor':state='removal'
  if mut=='merged_shelf' and sid=='P_top':c=(c[0],c[1]+8.75)
  rough(s,t0,b0,right,c,end,label,state,'missing_bar' if mut=='missing_bar' and sid=='P_top' else 'missing_ring' if mut=='missing_ring' and sid=='Q_top' else None)
 s.text(40,398,'Координаты плоскостей и границ',4.2,False)
 for x in COLS:s.line((x,404),(x,454),.3)
 for i in range(6):s.line((COLS[0],404+i*10),(COLS[-1],404+i*10),.3)
 rows=list(ROWS)
 if mut=='wrong_V_table':rows[4]=('V','68–103','18; верх 60/60','10–16 (по Y)')
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((COLS[j]+COLS[j+1])/2,411.5+i*10,tx,3.5)
 for i,tx in enumerate(DATA_NOTES):s.text(40,466+8*i,tx,3.5,False)
 for i,tx in enumerate(NOTES):s.text(652,476+8*i,tx if mut!='fake_general' or i!=3 else '    Общая шероховатость Ra 6,3.',3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0363.step',ROOT/'SPURV-0363.pdf')
