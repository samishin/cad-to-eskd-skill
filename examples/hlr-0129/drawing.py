"""One-sheet spring drawing. Conditional spring view, real CAD section loops, geometry table."""
import math
from functools import lru_cache
from pathlib import Path
from geometry import ROOT,R,sha,section_rows
from check_model import check_model
from sheet_style import S,U,CAP
from form1_layout import form1
ROOTNAME='Пружина сжатия';SCALE=5

def mainpoint(z,y):return (70+SCALE*z,115+SCALE*y)
def sectpoint(z,y):return (70+SCALE*z,290+SCALE*y)
def endpoint(x,y):return (335+SCALE*x,115+SCALE*y)

@lru_cache(maxsize=4)
def actual(path,digest):
 _,g=check_model(path,real_section=False);assert g['source_sha256']==digest
 return g,section_rows(path)

def capsule_points(a,b,r,flat_start=False,flat_end=False):
 angle=math.atan2(b[1]-a[1],b[0]-a[0]);points=[]
 p=lambda c,q:(c[0]+r*math.cos(q),c[1]+r*math.sin(q))
 points.append(p(a,angle+math.pi/2));points.append(p(b,angle+math.pi/2))
 if not flat_end:points.extend(p(b,angle+math.pi/2-math.pi*i/16) for i in range(1,17))
 else:points.append(p(b,angle-math.pi/2))
 points.append(p(a,angle-math.pi/2))
 if not flat_start:points.extend(p(a,angle-math.pi/2-math.pi*i/16) for i in range(1,17))
 return points

def polygon_white(s,points):
 q=s.c.beginPath();q.moveTo(*s.p(*points[0]))
 for p in points[1:]:q.lineTo(*s.p(*p))
 q.close();s.c.saveState();s.c.setFillColorRGB(1,1,1);s.c.setStrokeColorRGB(0,0,0);s.c.setLineWidth(.6*U);s.c.drawPath(q,stroke=1,fill=1);s.c.restoreState()

def segments(g,mutation=None):
 if mutation=='extra_middle':groups=[[0,.25,.75,1.25,1.75,2.25,2.75,3.25,3.75,4.25,4.75,5.25,5.75,6]]
 else:groups=[[0,.25,.75,1.25,1.75],[4.25,4.75,5.25,5.75,6]]
 samples={round(c['turn'],6):c['center_mm'] for c in g['centerline_samples']};out=[]
 for group in groups:
  for a,b in zip(group,group[1:]):
   x,y,z=samples[a];p=mainpoint(z,y);x,y,z=samples[b];q=mainpoint(z,y)
   front=math.cos(2*math.pi*(a+b)/2)>0
   out.append((front,a,b,capsule_points(p,q,6.25,flat_start=a==0 or a==4.25,flat_end=b==6 or b==1.75)))
 return sorted(out,key=lambda r:r[0])

def axes(s,fn,lo,hi,groups,g,mutation=None):
 # Centre lines extend through omitted coils; no outline is fabricated there.
 for yy in (-10,0,10):
  if mutation=='missing_axis' and yy==-10:continue
  anchors=[]
  for c in g['centerline_samples']:
   t=c['turn'];x,y,z=c['center_mm']
   if abs(y-yy)<.001 and (t<1.8 or t>4.2):anchors.append(fn(z,yy))
  s.center(fn(lo,yy),fn(hi,yy),anchors=anchors)

def hatch_loop(s,points,enabled=True):
 q=s.c.beginPath();q.moveTo(*s.p(*points[0]))
 for p in points[1:]:q.lineTo(*s.p(*p))
 q.close();s.c.saveState();s.c.clipPath(q,stroke=0,fill=0)
 if enabled:
  for k in range(0,1050,3):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for a,b in zip(points,points[1:]):s.line(a,b,.6)

def sub(s,x,y,t,i):
 s.text(x,y,t,3.5,False);s.text(x+3.0,y+1.1,str(i),2.5,False)

def table(s,mutation=None):
 cols=(405,503,532,580);y0=35;h=10;rows=[
 ('Диаметр проволоки','d','2,5*'),('Диаметр наружный','D1','22,5±0,1'),('Диаметр внутренний','D2','17,5*'),('Диаметр средний','D','20*'),('Длина свободная','l0','37,50*'),('Число витков полное','n1','6'),('Число рабочих витков','n','Не задано'),('Шаг краёв','t','3,5*'),('Шаг средней зоны','t','7,5*'),('Зоны перехода','—','по 0,5 витка'),('Направление навивки','—','Правая')]
 s.text((cols[0]+cols[-1])/2,28,'Геометрические параметры',5)
 for x in cols:s.line((x,y0),(x,y0+h*(len(rows)+1)),.24)
 for i in range(len(rows)+2):s.line((cols[0],y0+h*i),(cols[-1],y0+h*i),.24)
 s.text(454,42,'Параметр',3.5);s.text(517.5,42,'Обозн.',3.5);s.text(556,42,'Значение',3.5)
 for i,(name,sym,value) in enumerate(rows):
  y=y0+h*(i+1)+7;s.text(407,y,name,3.5,False)
  if sym in ('D1','D2','l0','n1'):sub(s,514.5,y,sym[0],sym[1])
  else:s.text(517.5,y,sym,3.5)
  if mutation=='wrong_count' and i==5:value='5'
  if mutation=='wrong_pitch' and i==8:value='7,0*'
  if mutation=='wrong_wire' and i==0:value='2,7*'
  if mutation=='wrong_direction' and i==10:value='Левая'
  s.text(556,y,value,3.5)
 if mutation=='invent_force':s.text(410,y0+h*(len(rows)+1)+10,'Сила F = 100 Н',3.5,False)

def render(step,pdf,mutation=None):
 path=Path(step).resolve();g,rows=actual(str(path),sha(path));s=S(pdf);s.c.setTitle('СПУРВ.0129 - Пружина сжатия');s.rect(20,5,589,415,.6)
 axes(s,mainpoint,-1.7,36.7,(),g,mutation)
 for _,a,b,p in segments(g,mutation):polygon_white(s,p)
 s.text(157,186,'Условный вид',3.5)
 lo,hi=g['bbox_mm'][-2:];s.hd(mainpoint(lo,0)[0],mainpoint(hi,0)[0],29,115,115,'37,49*' if mutation=='wrong_length' else '37,50*')
 s.vd(266,58.75,171.25,240.625,231.875,'⌀22,6±0,1' if mutation=='wrong_od' else '⌀22,5±0,1')
 # Small end projection is explicitly conditional, not a purported HLR result.
 s.circle(335,115,56.25,.6);s.circle(335,115,43.75,.6)
 s.center((274,115),(396,115),anchors=[(335,115)]);s.center((335,54),(335,176),anchors=[(335,115)])
 for yy in (48,182):
  s.line((335,yy-2.5),(335,yy+2.5),.65);s.line((344,yy),(335,yy),.22);s.arrow(335,yy,1 if mutation=='reverse_cut' else -1,0);s.text(347,yy-4 if yy==48 else yy+4,'А',7)
 s.text(335,194,'Торцевое условное изображение',3.3)
 s.text(157,218,'А-А' if mutation!='wrong_section_ref' else 'Б-Б',3.5 if mutation=='small_section_label' else 7)
 axes(s,sectpoint,-1.7,36.7,(),g)
 shown=[0,1,2,3,8,9,10,11]
 for i in shown:
  r=rows[i];points=[sectpoint(*p) for p in r['points']];hatch_loop(s,points,not(mutation=='missing_hatch' and i==2))
 s.text(157,357,'Средние витки условно не показаны',3.3)
 table(s,mutation)
 notes=['1. * Размеры и параметры для справок.', '2. Навивка правая. Крайние витки имеют', '    меньший шаг; концы открытые, нешлифованные.', '3. Переход шага плавный, по 0,5 витка;', '    крайние зоны по 1 витку.', '4. Допуск наружного диаметра учебный.', '5. Материал, силовые параметры, жёсткость,', '    ресурс и термообработка не назначены.', '6. Учебная геометрия. Не для производства.']
 for i,t in enumerate(notes):s.text(405,237+6.6*i,t,3.3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=ROOTNAME,material='Сталь' if mutation=='fake_material' else '',scale='5:1',page_format='А2',revision='01',mass_display='')
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0129.step',ROOT/'SPURV-0129.pdf')
