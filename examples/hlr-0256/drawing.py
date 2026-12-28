from geometry import ROOT,views,SCRIPTS,closed_loops
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
from centerlines import draw_center
def F(p):return (50+2*p[0],300-2*p[1])
def T(p):return (50+2*p[0],510-2*p[1])
def D(p):return (50+2*p[0],55-2*p[1])
def A(p):return (360+2*p[0],180-2*p[1])
def C(p):return (360+2*p[0],330-2*p[1])
def B(p):return (360+2*p[0],470-2*p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,hatch=True,removed=False):
 path=s.c.beginPath()
 for line in closed_loops(g['section']):
  p=[fn(q) for q in line];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if hatch:
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 if removed:
  for l in g['section']:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def mark(s,tip,dx,dy,label):
 x,y=tip;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8);s.line((x-9*dx,y-9*dy),(x,y),s.thin);s.arrow(x,y,dx,dy)
 s.text(x-16*dx,y-16*dy+(1 if dx else 0),label,7)
def rough(s,tip,bend,value):
 s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0256 — Блок контрольный')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,d,a,b=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T);outline(s,d,D);section(s,a,A,mut!='omit_A');section(s,b,B,mut!='omit_B',removed=True);section(s,a,C)
 s.text(468,85,'А–А' if mut!='wrong_label' else 'Б–Б',7);s.text(468,246,'Схема оси канала по А–А',4.7);s.text(432,391,'Б–Б',7)
 s.hd(50,266,324,300,300,'108±0,2' if mut!='wrong_length' else '109±0,2')
 s.vd(35,236,300,50,50,'32±0,2')
 s.vd(35,366,510,50,50,'72±0,2')
 # Section traces from top view, in primary projections.
 for q in ((39,438),(277,438)):mark(s,q,0,-1,'А')
 for q in ((154,355),(154,521)):mark(s,q,-1,0,'Б')
 # True circle and bottom rectangular opening axes.
 s.center((71,438),(141,438),anchors=[(106,438)])
 s.center((106,403),(106,473),anchors=[(106,438)])
 s.leader((106+30/math.sqrt(2),438+30/math.sqrt(2)),(135,480),(170,480),'К1')
 s.leader((238,127),(277,152),(301,152),'К2')
 # Chamber diameters and depths on A-A, true cut walls.
 s.hd(386,446,100,116,116,'⌀30±0,1' if mut!='wrong_K1' else '⌀31±0,1')
 s.vd(399,116,148,386,386,'16±0,1')
 s.hd(488,548,203,180,180,'30±0,1')
 s.vd(539,152,180,548,548,'14±0,1')
 # Rectangle width on lower view; no duplicate chain.
 s.vd(254,103,151,238,238,'24±0,1')
 # True oblique axis in A-A; position at X=28 relative to top face.
 x0,y0=416,282;theta=math.radians(15);m=math.tan(theta)
 s.center((x0-6,y0-6*m),(x0+115,y0+115*m),anchors=[(x0,y0)])
 # Axial origin altitude measured to theoretical intersection at center of K1.
 s.line((x0,266),(x0,282),s.thin)
 s.vd(398,266,282,386,416,'8±0,1')
 # Oblique angle between actual direction and reference horizontal, true arc.
 s.line((416,282),(446,282),s.thin)
 s.arc(416,282,27,-15,15,s.thin)
 for angle,sgn in ((-15,-1),(0,1)):
  r=math.radians(angle);tip=(416+27*math.cos(r),282-27*math.sin(r));s.arrow(*tip,-sgn*math.sin(r),-sgn*math.cos(r))
 s.text(432,276,'15°±0,5°' if mut!='wrong_angle' else '16°±0,5°',3.5)
 # Diameter in true longitudinal channel section, opposed arrows perpendicular to its axis.
 ctr=(466,282+50*m);perp=(-math.sin(theta),math.cos(theta));u=(ctr[0]-8*perp[0],ctr[1]-8*perp[1]);v=(ctr[0]+8*perp[0],ctr[1]+8*perp[1])
 # Use a dimension line in channel space, extensions beyond the two generators and external label on its own shelf.
 s.line(u,v,s.thin);s.arrow(*u,-perp[0],-perp[1]);s.arrow(*v,perp[0],perp[1])
 ext=(v[0]+42*perp[0],v[1]+42*perp[1]);s.line(v,ext,s.thin);s.line(ext,(ext[0]+32,ext[1]),s.thin);s.text(ext[0]+16,ext[1]-1.7,'⌀8±0,1' if mut!='wrong_channel' else '⌀9±0,1',3.5)
 # Actual section B ellipse: center is z(52), y=36.
 z=24-(52-28)*m;cx,cy=B((36,z));s.center((cx-13,cy),(cx+13,cy),anchors=[(cx,cy)]);s.center((cx,cy-13),(cx,cy+13),anchors=[(cx,cy)])
 # True chamber walls and channel wall addresses; common scopes in TT.
 rough(s,(386,140),(375,207),'3,2')
 rough(s,(cx+8,cy),(cx+18,493),'1,6')
 cols=(650,680,718,756,794,833);yy=280;s.text(741,272,'Координаты камер, мм',4.2)
 rows=[('Поз.','X','Y','Вход','Отсчет'),('К1','28±0,1','36±0,1','Верх','Ось'),('К2','64±0,1','24±0,1','Низ','Лев. пер.')]
 if mut=='wrong_center':rows[-1]=('К2','65±0,1','24±0,1','Низ','Лев. пер.')
 for x in cols:s.line((x,yy),(x,yy+27),s.thin)
 for i in range(4):s.line((cols[0],yy+i*9),(cols[-1],yy+i*9),s.thin)
 for i,row in enumerate(rows):
  for j,v in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+6.5+9*i,v,3.5)
 notes=['1. Координаты X от левого торца,',
 '    Y от передней грани.',
 '2. К1 — круглая глухая камера сверху.',
 '    К2 — камера снизу, левый передний угол.',
 '3. Наклонный канал соединяет К1 и К2.',
 '    Ось лежит в плоскости А–А,',
 '    положение задано на оси К1.',
 '4. Ra 1,6 — поверхность канала.',
 '    Ra 3,2 — стенки и дно К1,',
 '    стенки и верхняя плоскость К2.',
 '5. Б–Б соответствует X=52*.',
 '6. * Размер для справок. Не для производства.']
 if mut=='wrong_scope':notes[4]='3. Наклонный канал не соединяет К1 и К2.'
 for i,q in enumerate(notes):s.text(652,432+8.5*i,q,3.5,False)
 if mut!='missing_ra':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
 form1(s,designation='СПУРВ.0256',name='Блок контрольный',material='',scale='2:1',page_format='А1',revision='02',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0256.step',ROOT/'SPURV-0256.pdf')
