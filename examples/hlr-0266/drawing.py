"""One A1 assembly sheet, genuine HLR full cuts, source-specific symbolic welds; separate A4 form2."""
import math,csv,hashlib
from functools import lru_cache
from pathlib import Path
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
F=lambda p:(95+2*p[0],150-2*p[1])
T=lambda p:(95+2*p[0],420-2*p[1])
A=lambda p:(455+2*p[0],150-2*p[1])
B=lambda p:(525+2*p[0],300-2*p[1])
D=lambda p:(295+5*p[0],560-5*p[1])
M=lambda p:(465+p[0],430-p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(*read_occurrences(path))
def outline(s,g,fn):
 seen=set()
 for line in g['sharp']+g['silhouette']:
  for a,b in zip(line,line[1:]):
   if math.dist(a,b)<1e-8:continue
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen:s.line(p,q,.6);seen.add(k)
def hatch(s,g,fn,sg,pitch=5):
 p=s.c.beginPath()
 for row in closed_loops(g['section']):
  pts=[fn(q) for q in row];p.moveTo(*s.p(*pts[0]))
  for q in pts[1:]:p.lineTo(*s.p(*q))
  p.close()
 s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
 if sg>0:
  for k in range(0,1440,pitch):s.line((k,0),(k-594,594),.3)
 else:
  for k in range(-594,842,pitch):s.line((k,0),(k+594,594),.3)
 s.c.restoreState()
def cut(s,g,sec,fn,mut=None):
 for n,z in sec.items():
  if mut=='missing_hatch' and n=='P2_BOTTOM':continue
  hatch(s,z,fn,-1 if n.startswith('P2') else 1,4 if n.startswith('P3') else 5)
 if mut=='removed_only':
  for z in sec.values():
   for l in closed_loops(z['section']):
    for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g,fn)
def mark(s,tip,d,label,lab):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(*lab,label,7)
def pos(s,anchor,bend,end,n):
 s.line(anchor,bend,.3);s.line(bend,end,.3);s.c.circle(*s.p(*anchor),.55*U,stroke=0,fill=1);s.text((bend[0]+end[0])/2,bend[1]-1.5,str(n),5)
def half_arrow(s,tip,bend,double=False):
 dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);dx/=m;dy/=m
 base=(tip[0]-3.4*dx,tip[1]-3.4*dy)
 s.poly([tip,base,(base[0]-.9*dy,base[1]+.9*dx)],fill=1)
 if double:s.poly([tip,base,(base[0]+.9*dy,base[1]-.9*dx)],fill=1)
def weld(s,tip,bend,end,number,*,full=False,closed=False,num_pos=None,mut=None):
 s.line(tip,bend,.3);s.line(bend,end,.3);half_arrow(s,tip,bend,mut=='double_arrow')
 if not full:s.text((bend[0]+end[0])/2,bend[1]-1.5,'№'+str(number),3.5);return
 if closed:
  if mut=='mount_instead_closed':
   s.line(bend,(bend[0],bend[1]-4),.3);s.line((bend[0],bend[1]-4),(bend[0]+4,bend[1]-4),.3)
  elif mut!='missing_closed_sign':s.circle(*bend,1.75 if mut!='wrong_circle_d' else 3,.3)
 dx,dy=bend[0]-tip[0],bend[1]-tip[1];m=math.hypot(dx,dy);dx/=m;dy/=m
 x0=(tip[0]+bend[0])/2+2.2*dy;y0=(tip[1]+bend[1])/2-2.2*dx
 s.c.saveState();s.c.translate(*s.p(x0,y0));s.c.rotate(math.degrees(math.atan2(-dy,dx)))
 s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,'№'+str(number));s.c.restoreState()
 y=bend[1]+6.5 if mut=='wrong_side' else bend[1]-1.5
 tag='ГОСТ 5264-80-Т1-' if mut!='wrong_type' else 'ГОСТ 5264-80-Т3-'
 x=bend[0]+4;s.text(x,y,tag,3.5,False);x+=pdfmetrics.stringWidth(tag,'Drawing',3.5*U/CAP)/U+1
 s.line((x,y),(x,y-3.5),.3);s.line((x,y-3.5),(x+3.5,y),.3);s.line((x+3.5,y),(x,y),.3)
 x+=4.5;size='4' if mut!='wrong_leg' else '5';s.text(x,y,size,3.5,False)
 if not closed and mut!='missing_open_sign':
  x+=pdfmetrics.stringWidth(size,'Drawing',3.5*U/CAP)/U+2
  if mut=='wrong_open_sign':s.circle(x+3.5,y-1.75,1.75,.3)
  else:
   s.line((x,y),(x+7,y),.3);s.line((x+7,y),(x+7,y-3.5),.3);s.line((x+7,y-3.5),(x,y-3.5),.3)
def table(s,cols,y,rows,title,sz=3.5):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+9*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,t,sz)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' - '+R['name'])
 f,t,aa,bb=actual(str(Path(step).resolve()),sha(step));s.rect(20,5,836,589,.6)
 outline(s,f,F);outline(s,t,T);cut(s,*aa,A,mut);cut(s,*bb,B,mut)
 s.text(575,46,'А–А',7);s.text(615,197,'Б–Б',7)
 for tip,lab in [((39,336),(40,352)),((423,336),(424,352))]:mark(s,tip,(0,-1),'А',lab)
 for tip,lab in [((215,234),(229,235)),((215,432),(229,433))]:mark(s,tip,(-1,0) if mut!='reverse_B' else (1,0),'Б',lab)
 # Reference gabarits and explicit assembly installation dimensions.
 s.hd(51,379,25,108,108,'164*' if mut!='wrong_gabarit' else '165*')
 s.vd(32,58,150,95,95,'46*')
 s.vd(28,240,420,95,95,'90*')
 for p in (T((-11,42)),T((131,42))):
  x,y=p;s.center((x-12,y),(x+12,y),anchors=[p]);s.center((x,y-12),(x,y+12),anchors=[p])
 s.hd(73,357,455,336,336,'142±0,2' if mut!='wrong_mount' else '141±0,2')
 s.leader((357-8/math.sqrt(2),336+8/math.sqrt(2)),(300,392),(240,392),'2 отв. ⌀8±0,1')
 s.vd(405,336,420,357,335,'42±0,1' if mut!='wrong_mount_y' else '41±0,1')
 # Distinct position identifiers.
 pos(s,(200,80),(210,46),(240,46),1)
 pos(s,(64,113),(63,165),(40,165),3 if mut!='wrong_position' else 1)
 pos(s,(555,135),(555,172),(590,172),2)
 # Front-facing welds, visible top outlines coincide with actual material edges.
 weld(s,(103,274) if mut!='wrong_weld_address' else (95,274),(150,262),(238,262),1,full=True,closed=True,num_pos=(124,266),mut=mut)
 weld(s,(95,320),(43,285),(27,285),2 if mut!='merge_group' else 1,mut=mut)
 weld(s,(335,315),(390,190),(480,190),2 if mut!='merge_group' else 1,full=True,num_pos=(367,239),mut=mut)
 # Detail from actual cut geometry, not an invented bead. Explicit crop and thin break lines.
 c=(463,130);s.circle(*c,13,.3)
 p=(c[0]+13/math.sqrt(2),c[1]+13/math.sqrt(2));s.line(p,(493,165),.3);s.line((493,165),(514,165),.3);s.text(503,163,'В',5)
 s.text(330,453,'В (5:1)',5)
 s.c.saveState();path=s.c.beginPath();path.rect(*s.p(295,560),70*U,100*U);s.c.clipPath(path,stroke=0,fill=0)
 cut(s,*aa,D,mut);s.c.restoreState()
 # Trim only on cropped extension sides, break lines thin.
 s.line((295,460),(301,462),.3);s.line((301,462),(306,458),.3);s.line((306,458),(315,460),.3)
 s.line((365,510),(363,516),.3);s.line((363,516),(367,522),.3);s.line((367,522),(365,535),.3)
 # Independent seam-address map, not a CAD view, explicitly scaled. Actual closed loop and two open segments.
 s.text(525,334,'Схема адресов швов (1:1)',4.2)
 q=R['author_training_weld_conditions']['groups']
 for i,(p,z) in enumerate(zip(q[0]['polyline'],q[0]['polyline'][1:])):
  if mut=='break_closed_loop' and i==3:continue
  if mut=='hidden_visible_seam' and i==2:
   a,b=M(p),M(z);s.c.setDash(4*U,2*U);s.line(a,b,.3);s.c.setDash();continue
  s.line(M(p),M(z),.6)
 for i,(p,z) in enumerate(q[1]['segments']):
  if mut=='missing_ear_seam' and i==1:continue
  s.line(M(p),M(z),.6)
 s.text(525,385,'№1',5)
 s.text(453,391,'№2',3.5);s.text(597,391,'№2',3.5)
 table(s,(630,646,681,725,778,830),350,[('№','Поз.','Вид','Длина, мм','Кол.'),('1','1/2','Замкн.','388','1'),('2','1/3','Открыт.','24','2')],'Условные швы')
 notes=['1. * Размеры для справок.','2. №1 — учебный замкнутый непрерывный','    шов по верхнему контуру дна, Z=10.','3. №2 — два отдельных открытых шва','    по верхним кромкам ушек, Z=21.','4. Прочие кромки по заданию не сваривают.','5. Швы в STEP условно не смоделированы.','6. Материал, режимы, контроль не утверждены.','7. Деталировка не входит в комплект.','8. Учебная сборка. Не для производства.']
 if mut=='wrong_tt_group':notes[2]='    шов по нижнему контуру дна, Z=5.'
 for i,q0 in enumerate(notes):s.text(388 if mut=='old_tt' else 718,449+i*6.5,q0,3.5,False)
 form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True,audit_mutation=mut)
 s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mut=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация')
    s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.25),(112+w,y+1.25),.24)
    heading(33.6,'Документация')
    s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали')
    for i,row in enumerate(R['parts']):
        y=65.6+8*i
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False)
        s.text(178,y,str(4 if mut=='wrong_quantity' and row['position']==3 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    if mut=='fake_weld_part':s.text(36,89.6,'4',3.4);s.text(112,89.6,'Сварной шов',3.3,False);s.text(178,89.6,'2',3.4)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
    render(ROOT/'SPURV-0266.step',ROOT/'SPURV-0266.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
