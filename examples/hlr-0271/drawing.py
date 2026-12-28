"""A1 with actual full section and three true circular-arc enlarged meridional details."""
from geometry import ROOT,views,SCRIPTS,closed_loops,geometry
import math,cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
from centerlines import draw_center
def A(p):return (210+2*p[0],140-2*p[1])
def E(p):return (100+2*p[0],140-2*p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,hatch=True,show_tangent=False):
 path=s.c.beginPath()
 for line in closed_loops(g['section']):
  p=[fn(q) for q in line];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if hatch:
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 # HLR may classify circular G1 junctions as visible hard edges; suppress only verified tangent junctions, preserve real ramp corners.
 gg,_,_,_,_=geometry();smooth_x=[q['start'][0] for a in gg for q in a['inner']]+[a['inner'][-1]['end'][0] for a in gg]
 full={k:[l for l in v if show_tangent or not (max(x for x,y in l)-min(x for x,y in l)<1e-5 and max(y for x,y in l)-min(y for x,y in l)>5 and any(abs(l[0][0]-x)<.0001 for x in smooth_x))] for k,v in g['full'].items()}
 outline(s,full,fn)
def mark(s,tip):
 x,y=tip;s.line((x,y-3),(x,y+3),.8);s.line((x+9,y),(x,y),s.thin);s.arrow(x,y,-1,0);s.text(x+16,y+1,'А',7)
def rough(s,tip,bend,value):
 s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def detmap(g,cx,p):
 return (cx+5*(p[0]-g['x']),370-5*(p[1]-30))
def samples(seg):
 n=60
 return [(seg['c'][0]+seg['r']*math.cos(seg['a']+(seg['b']-seg['a'])*i/n),seg['c'][1]+seg['r']*math.sin(seg['a']+(seg['b']-seg['a'])*i/n)) for i in range(n+1)]
def detail(s,g,cx,idx,mut=None):
 fn=lambda p:detmap(g,cx,p);x0=g['start']-2;x1=g['end']+2;t=g['t'];outer=g['outer'];inner=g['inner']
 poly=[(x0,30)]+[p for a in outer for p in samples(a)]+[(x1,30),(x1,30-t)]+[p for a in reversed(inner) for p in reversed(samples(a))]+[(x0,30-t)]
 pts=[fn(p) for p in poly];path=s.c.beginPath();path.moveTo(*s.p(*pts[0]))
 for p in pts[1:]:path.lineTo(*s.p(*p))
 path.close();s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,3):s.line((k,0),(k-594,594),s.thin)
 s.c.restoreState()
 for seq in (outer,inner):
  for a in seq:
   c=fn(a['c']);rr=5*a['r']
   if mut=='wrong_detail_arc' and idx==1 and seq is inner and a is seq[1]:rr+=.8
   s.arc(*c,rr,math.degrees(a['a']),math.degrees(a['b']-a['a']),.6)
  s.line(fn((x0,seq[0]['start'][1])),fn(seq[0]['start']),.6)
  s.line(fn(seq[-1]['end']),fn((x1,seq[-1]['end'][1])),.6)
 # Delimit enlarged partial element with thin broken line, not a false edge.
 for xx in (x0,x1):
  a,b=fn((xx,30)),fn((xx,30-t));x,y=a;dy=b[1]-y
  s.line((x,y),(x-1.2,y+dy/3),s.thin);s.line((x-1.2,y+dy/3),(x+1.2,y+2*dy/3),s.thin);s.line((x+1.2,y+2*dy/3),(x,b[1]),s.thin)
 # Radii: true circular centers, radial arrows, value only once.
 for j,label in ((0,'2×R'+str(g['r']).replace('.',',').removesuffix(',0')+'±0,1'),(1,'R'+str(g['q']).replace('.',',').removesuffix(',0')+'±0,1')):
  a=outer[j];center=fn(a['c']);tip=fn(a['mid']);dx,dy=tip[0]-center[0],tip[1]-center[1];m=math.hypot(dx,dy);u=(dx/m,dy/m)
  bend=(center[0]-18*u[0],center[1]-18*u[1]);end=(bend[0]+(-43 if j==0 else 43),bend[1])
  s.line(tip,bend,s.thin);s.line(bend,end,s.thin);s.arrow(*tip,*u)
  if mut=='wrong_radius' and idx==1 and j==1:label='R9±0,1'
  s.text((bend[0]+end[0])/2,bend[1]-1.6,label,3.5)
 # Actual apex height from baseline, no redundant θ or axial width.
 apex=fn((g['x'],30+g['sign']*g['h']));base=fn((x1,30));dim=[220,465,685][idx]
 label=str(g['h']).replace('.',',').removesuffix(',0')+'±0,1'
 if mut=='wrong_amplitude' and idx==0:label='6,5±0,1'
 y1,y2=sorted((apex[1],base[1]));p1=apex if apex[1]==y1 else base;p2=base if apex[1]==y1 else apex
 if y2-y1>=10:s.vd(dim,y1,y2,p1[0],p2[0],label)
 else:
  s.line(p1,(dim+2,y1),s.thin);s.line(p2,(dim+2,y2),s.thin);s.line((dim,y1-14),(dim,y2+5),s.thin)
  s.arrow(dim,y1,0,1);s.arrow(dim,y2,0,-1);s.line((dim,y1-14),(dim+34,y1-14),s.thin);s.text(dim+17,y1-15.5,label,3.5)
 # Thickness on constant-thickness entry land, normal to baseline; scope is all of this corrugation.
 tx=[65,310,570][idx];p=fn((x0+.8,30));q=fn((x0+.8,30-t));s.line(p,(tx-2,p[1]),s.thin);s.line(q,(tx-2,q[1]),s.thin)
 s.line((tx,p[1]-5),(tx,q[1]+18),s.thin);s.arrow(tx,p[1],0,1);s.arrow(tx,q[1],0,-1);s.line((tx-35,q[1]+18),(tx,q[1]+18),s.thin)
 label=str(t).replace('.',',').removesuffix(',0')+'±0,1'
 if mut=='wrong_thickness' and idx==2:label='2±0,1'
 s.text(tx-17.5,q[1]+16.4,label,3.5)
 # Real outer second transition surface address, shelf separated from size.
 b=outer[-1];tip=fn(b['mid']);bend=((240,307),(488,410),(698,322))[idx];rough(s,tip,bend,'1,6' if idx==1 and mut!='wrong_Ra' else '3,2')
 s.text(cx,285,['Б (5:1)','В (5:1)','Г (5:1)'][idx],7)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0271 — Кольцо гофрированное')
 body=cq.importers.importStep(str(step)).val() if body is None else body;g,e=views(body) if view_data is None else view_data
 G,_,_,_,_=geometry()
 s.rect(20,5,836,589,.6);section(s,g,A,mut!='omit_hatch',show_tangent=mut=='show_tangent_seams');outline(s,e,E)
 s.center((25,140),(175,140),anchors=[(100,140)]);s.center((100,65),(100,215),anchors=[(100,140)])
 for q in ((100,62),(100,218)):mark(s,q)
 draw_center(s,(202,140),(398,140),width=s.thin)
 s.text(300,42,'А–А' if mut!='wrong_A' else 'Б–Б',7)
 s.vd(188,80,200,210,210,'⌀60±0,2')
 s.hd(210,390,235,200,200,'90±0,2' if mut!='wrong_length' else '91±0,2')
 # Distinct actual enlarged-element reference circles.
 for cx,cy,r,bend,end,label in ((246,78,24,(230,37),(214,37),'Б'),(304,84,24,(320,37),(336,37),'В'),(356,77,15,(382,42),(400,42),'Г')):
  s.circle(cx,cy,r,.3);s.line((cx,cy-r),bend,s.thin);s.line(bend,end,s.thin);s.text((bend[0]+end[0])/2,bend[1]-1.6,label,4.7)
 # P1 and P2 inner actual conical transitions, readably addressed in clear bore.
 s.leader((275,84.5),(271,116),(279,116),'П1')
 s.leader((334,84),(330,126),(338,126),'П2')
 for idx,(q,cx) in enumerate(zip(G,(145,390,625))):detail(s,q,cx,idx,mut)
 cols=(650,686,738,786,833);yy=120;s.text(741,112,'Координаты от левого торца, мм',4.2)
 rows=[('Поз.','X вершины','X нач.','X кон.'),('Б','18±0,1','—','—'),('В','47±0,1','—','—'),('Г','73±0,1','—','—'),('П1','—','30±0,1','35±0,1'),('П2','—','59±0,1','65±0,1')]
 if mut=='wrong_station':rows[2]=('В','48±0,1','—','—')
 for x in cols:s.line((x,yy),(x,yy+54),s.thin)
 for i in range(7):s.line((cols[0],yy+i*9),(cols[-1],yy+i*9),s.thin)
 for i,row in enumerate(rows):
  for j,v in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+6.5+9*i,v,3.5)
 notes=['1. Гофры симметричны относительно',
 '    своих плоскостей вершин.',
 '2. Наружные и внутренние дуги',
 '    сопряжены по касательной.',
 '3. Толщина указана по нормали,',
 '    постоянна на каждом гофре.',
 '    П1, П2 — линейные переходы толщины.',
 '4. Ra 1,6 — наружные дуги гофра В.',
 '    Ra 3,2 — наружные дуги Б и Г.',
 '5. Учебный лист. Не для производства.']
 if mut=='wrong_scope':notes[5]='    постоянна на всех трех гофрах.'
 for i,q in enumerate(notes):s.text(652,432+9*i,q,3.5,False)
 if mut!='missing_ra':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
 form1(s,designation='СПУРВ.0271',name='Кольцо гофрированное',material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0271.step',ROOT/'SPURV-0271.pdf')
