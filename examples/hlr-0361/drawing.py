"""One A1 real projections and full cuts, front-view local breakout via complementary clipping."""
import math,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read_model,closed_loops,full_cut,f
from sheet_style import S,U,CAP
from paper_form1_layout import form1
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(85+2*p[0],140-2*p[1])
T=lambda p:(85+2*p[0],340-2*p[1])
B=lambda p:(480+2*p[0],50-2*p[1])
A=lambda p:(480+2*p[0],340-2*p[1])
K=lambda p:(480+2*p[0],475-2*p[1])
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
def wave(x):
 t=(x-97)/15
 return f(97)*(1-t)+f(112)*t-9.5*math.sin(math.pi*t)+1.1*math.sin(6*math.pi*t)*math.sin(math.pi*t)
WAVE=[(97+15*i/80,wave(97+15*i/80)) for i in range(81)]
def inside_patch(p,margin=0):
 x,z=p
 return 97-margin<=x<=112+margin and z>=wave(max(97,min(112,x)))-margin and z<60+margin
def patch_path(s,outer=False):
 p=s.c.beginPath()
 if outer:
  p.rect(0,0,s.w*U,s.h*U)
 w=[F(q) for q in WAVE]+[F((112,60)),F((97,60))]
 p.moveTo(*s.p(*w[0]))
 for q in w[1:]:p.lineTo(*s.p(*q))
 p.close();return p
def local_front(s,front,lc,mut):
 if mut=='no_local':outline(s,front,F);return
 if mut=='whole_cut':
  hatch(s,lc[1],F);outline(s,lc[0],F);return
 s.c.saveState();s.c.clipPath(patch_path(s,True),stroke=0,fill=0,fillMode=0);outline(s,front,F);s.c.restoreState()
 s.c.saveState();s.c.clipPath(patch_path(s),stroke=0,fill=0,fillMode=0)
 hatch(s,lc[1],F);outline(s,lc[0],F);s.c.restoreState()
 if mut=='hatch_leak':hatch(s,lc[1],F)
 for p,q in zip(WAVE,WAVE[1:]):
  if mut=='dashed_wave' and WAVE.index(p)%3==0:continue
  s.line(F(p),F(q),.60 if mut=='thick_wave' else .30)
def add(p,d,L):return(p[0]+L*d[0],p[1]+L*d[1])
# A-A y26 observer -Y -> arrow up in plan. B-B x72 observer +X -> arrow left.
MARKS=[((65,288),(0,-1),(-1,0),'А',(50,300)),((345,288),(0,-1),(1,0),'А',(354,302)),((229,164),(-1,0),(0,-1),'Б',(244,159)),((229,356),(-1,0),(0,1),'Б',(244,364))]
VIEW_MARK=((205,155),(0,-1),'В',(218,160))
def mark(s,tip,d,o,lab,anchor,mut=None):
 s.line(add(tip,o,2.5),add(tip,o,-(3 if mut=='short_cut' else 5.5)),.8)
 arrow(s,tip,d,15)
 s.text(*anchor,lab,7)
def arrow(s,tip,d,L):
 s.line(add(tip,d,-L),tip,.30);base=add(tip,d,-5.2);w=5.2*math.tan(math.radians(9));s.poly([tip,(base[0]-w*d[1],base[1]+w*d[0]),(base[0]+w*d[1],base[1]-w*d[0])],fill=1)
def center(s,p,L):
 x,y=p;s.center((x-L,y),(x+L,y),anchors=[p]);s.center((x,y-L),(x,y+L),anchors=[p])
LEADS=[(F((20-20/math.sqrt(2),30+20/math.sqrt(2))),F((20,30)),(155,80),'R20'),(F((72+5/math.sqrt(2),25+5/math.sqrt(2))),(256,63),(278,63),'П2 Ø10'),(T((38-3/math.sqrt(2),29+3/math.sqrt(2))),(130,251),(100,251),'П1 R3 (4 угла)'),(T((104,60)),(276,194),(250,194),'П3')]
COLS=(40,100,184,272,425)
ROWS=[('Элемент','X, мм','Y, мм','Z, мм / данные'),('П1','35–55','20–32','Сквозное, R3 (4 угла)'),('П2','72 (центр)','0–4','25 (центр), Ø10'),('П3','100–108','48–60','46 (дно)'),('Полость','4–116','4–76','Открыта снизу')]
DATA_NOTES=['X, Y от левого нижнего угла плана; Z от плоскости низа.',
'Наружный профиль крыши Z=f(X), мм:',
'X=0–20: дуга R20, центр (20; 30); X=20–90: Z=50.',
'X=90–120: Z=50-(X-90)²/90, квадратичная кривая.',
'Контрольные точки Безье (X; Z): (90; 50), (105; 50), (120; 40).',
'Верх полости Z=f(X)-4; смещение по вертикали.',
'Местный разрез на главном виде: Y=54.']
NOTES=['1. Смещение крыши 4 мм по вертикали,',
'    не постоянная нормальная толщина.',
'2. П3 — глухая выборка, дно Z=46.',
'3. Материал, допуски, шероховатость',
'    и технологические данные не заданы.',
'4. Учебная КД. Не для производства.']
def render(step,pdf,mut=None,*,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' — '+R['name']);s.rect(20,5,836,589,.6)
 front,top,bottom,aa,kk,lc=view_data or actual(str(Path(step).resolve()),sha(step))
 if mut=='wrong_local_plane':lc=full_cut(read_model(step),1,45,-1,(1,0,0))
 local_front(s,front,lc,mut)
 outline(s,top,T);outline(s,bottom,B)
 for g,sec,fn,tag in [(aa[0],aa[1],A,'A'),(kk[0],kk[1],K,'B')]:
  if mut!='missing_hatch':hatch(s,sec,fn)
  if mut=='section_only' and tag=='B':outline(s,sec,fn,('section',))
  else:outline(s,g,fn)
 s.text(600,37,'В',7);s.text(600,228,'А–А' if mut!='wrong_label' else 'Б–Б',7);s.text(560,365,'Б–Б',7)
 for tip,d,o,lab,anchor in MARKS:mark(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,o,lab,anchor,mut)
 tip,d0,lab,anchor=VIEW_MARK;arrow(s,tip,d0,12);s.text(*anchor,lab,7)
 center(s,F((72,25)),12)
 for anchor,el,end,t in LEADS:s.leader(anchor,el,end,'R19' if mut=='wrong_R' and t=='R20' else t)
 s.vd(45,40,140,125,85,'50')
 s.vd(355,48,140,301,325,'46' if mut!='wrong_floor_dim' else '45')
 s.hd(85,325,380,340,340,'120' if mut!='wrong_length' else '121');s.vd(365,180,340,325,325,'80')
 # True measured vertical offset at flat roof in A-A; arrows external, number outside hatch.
 x= A((65,50))[0];y0=A((65,50))[1];y1=A((65,46))[1]
 s.line((x,y0-7),(x,y1+12),.3);s.arrow(x,y0,0,1);s.arrow(x,y1,0,-1);s.dtext(x-1.8,y1+7,'4',True)
 s.text(40,398,'Координаты элементов',4.2,False)
 for x in COLS:s.line((x,404),(x,454),.3)
 for i in range(6):s.line((COLS[0],404+i*10),(COLS[-1],404+i*10),.3)
 rows=list(ROWS)
 if mut=='wrong_P3_table':rows[3]=('П3','100–108','48–60','45 (дно)')
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((COLS[j]+COLS[j+1])/2,411.5+i*10,t,3.5)
 for i,t in enumerate(DATA_NOTES):s.text(40,466+8*i,t,3.5,False)
 for i,t in enumerate(NOTES):s.text(652,476+9*i,t if mut!='false_normal' or i!=1 else '    постоянная нормальная толщина.',3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',name_size=3.5,paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0361.step',ROOT/'SPURV-0361.pdf')
