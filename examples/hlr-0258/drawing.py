from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from section_geometry import closed_loops
F=lambda q:(225+2*q[0],340-2*q[1]);D=lambda q:(100+2*q[0],340-2*q[1]);T=lambda q:(225+2*q[0],420-2*q[1]);B=lambda q:(225+2*q[0],90-2*q[1]);A=lambda q:(470+2*q[0],340-2*q[1])
def outline(s,g,fn,suppress=False,m=None):
 for row in g['sharp']+g['silhouette']:
  # Only the actual ordinary end chamfer rim is suppressed in thread end-view convention.
  if suppress and m!='show_chamfer_circle' and len(row)>10 and all(abs(math.hypot(*p)-7)<.0001 for p in row):continue
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def cut(s,g,m):
 if m!='no_hatch':
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   p=[A(z) for z in row];path.moveTo(*s.p(*p[0]))
   for z in p[1:]:path.lineTo(*s.p(*z))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 outline(s,g['full'],A)
def thread_long(s,fn,m):
 if m=='missing_symbol':return
 r=7.4 if m!='minor_wrong' else 7.8
 for x in (-r,r):
  s.line(fn((x,48)),fn((x,79.6)),s.thin)
 s.line(fn((-8,48)),fn((8,48)),.60)
def rough(s,a,b,v):
 s.line(a,b,s.thin);d=math.dist(a,b);s.arrow(*a,(a[0]-b[0])/d,(a[1]-b[1])/d);draw_parameter_symbol(s,b,value='Ra '+v,style=SymbolStyle(width=s.thin))
def render(step,pdf,m=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0258 Винт удерживающий с отверстием');s.rect(20,5,836,589,.60)
 if m=='old_width':s.thin=.22
 solid=cq.importers.importStep(str(step)).val();f,d,t,b,a=views(solid)
 outline(s,f,F);outline(s,d,D);outline(s,t,T,True,m);outline(s,b,B);cut(s,a,m)
 for fn in (F,D,A):thread_long(s,fn,m)
 if m!='missing_symbol':s.arc(225,420,14.8 if m!='minor_wrong' else 15.6,45,270 if m!='full_thread_arc' else 360,.30)
 s.text(470,155,'А-А',7)
 # Longitudinal section source line in actual lower end view, observer y- toward +Y.
 for x in (179,271):
  dy=1 if m=='reverse_section' else -1
  if m!='missing_section':s.line((x-4,420),(x+4,420),.8);s.line((x,420-dy*12),(x,420),s.thin);s.arrow(x,420,0,dy);s.text(x,420-dy*19,'А',7)
 # Axis strokes deliberately avoid central dimension labels.
 for fn in (F,D,A):
  xx,_=fn((0,0))
  if fn is F:
   s.center((xx,172),(xx,273),anchors=[]);s.center((xx,285),(xx,348),anchors=[])
  else:s.center((xx,172),(xx,348),anchors=[])
 for fn in (T,B):
  x,y=fn((0,0));s.center((x-37,y),(x+37,y),anchors=[(x,y)]);s.center((x,y-37),(x,y+37),anchors=[(x,y)])
 # Side visible cross-hole Ø5 at axial station 7 (paper Ø10 requires solid centre).
 x,y=D((0,7));s.center((x-8,y),(x+8,y),anchors=[(x,y)],solid=True);s.center((x,y-8),(x,y+8),anchors=[(x,y)],solid=True)
 # Main axial dimensions from a shared underside, no closed chain.
 s.vd(45,180,340,100-14,100-32,'80' if m!='wrong_length' else '81')
 s.vd(283,308,340,249,249,'16' if m!='wrong_head_height' else '17')
 s.vd(300,248,340,243,249,'46' if m!='wrong_z46' else '45')
 s.vd(317,244,340,241,249,'48' if m!='wrong_z48' else '49')
 # Actual diameter dimensions perpendicular to axis, inside clear main view.
 s.hd(207,243,280,280,280,'⌀18' if m!='wrong_shank' else '⌀19')
 s.leader(F((-7,47)),(175,228),(147,228),'⌀14' if m!='wrong_relief' else '⌀15')
 # Thread designation at the actual major cylinder and explicit symbolic graphic.
 s.hd(209,241,165,182,182,'M16×1,5-6g' if m!='wrong_thread' else 'M16×2-6g')
 # Flat distances separately from the end-view axis. Radius belongs to actual outer arcs.
 s.hd(197,225,28,90-2*math.sqrt(16**2-14**2),53,'14' if m!='wrong_flat_left' else '13')
 s.hd(225,249,28,53,90-2*math.sqrt(16**2-12**2),'12' if m!='wrong_flat_right' else '13')
 e=(225+46*math.cos(math.radians(-70)),90-46*math.sin(math.radians(-70)));tip=B((16*math.cos(math.radians(-70)),16*math.sin(math.radians(-70))));s.leader(tip,e,(290,e[1]),'R16' if m!='wrong_head_radius' else 'R17')
 # Side cross-hole and actual station.
 s.vd(145,326,340,100,132,'7' if m!='wrong_cross_station' else '8')
 tip=D((2.5/math.sqrt(2),7+2.5/math.sqrt(2)));s.leader(tip,(135,304),(170,304),'⌀5' if m!='wrong_cross_d' else '⌀6')
 # Axial section dimensions at true socket and chamfer.
 s.hd(458,482,365,340,340,'⌀12' if m!='wrong_socket_d' else '⌀13')
 s.vd(522,320,340,482,482,'10' if m!='wrong_socket_depth' else '11')
 s.leader(A((7.5,79.5)),(510,170),(553,170),'1×45°' if m!='wrong_chamfer' else '2×45°')
 # Distinct local address signs; no inferred general Ra.
 rough(s,B((-14,0)),(172,128),'3,2' if m!='wrong_flat_ra' else '1,6')
 rough(s,F((-9,35)),(172,258),'1,6' if m!='wrong_shank_ra' else '3,2')
 rough(s,A((-6,3)),(395,310),'3,2' if m!='wrong_socket_ra' else '1,6')
 rough(s,D((-2.5,7)),(53,300),'1,6' if m!='wrong_cross_ra' else '3,2')
 notes=['1. Резьба изображена условно; гладкая модель','    задаёт только наружный номинал.','2. Длина резьбы по номиналу 32 мм*.','3. * Размер для справок.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал, технология не заданы. Не для производства.']
 if m=='wrong_thread_note':notes[0]='1. Винтовой профиль полностью подтвержден.'
 for i,x in enumerate(notes):s.text(652,466+8*i,x,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='02',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0258.step',ROOT/'SPURV-0258.pdf')
