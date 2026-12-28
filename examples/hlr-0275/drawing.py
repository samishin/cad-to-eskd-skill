from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from roughness_symbol import draw_parameter_symbol,SymbolStyle
F=lambda q:(210+2*q[0],125-2*q[1]);P=lambda q:(210+2*q[0],285-2*q[1]);A=lambda q:(560+2*q[0],125-2*q[1]);B=lambda q:(560+2*q[0],285-2*q[1]);C=lambda q:(745+5*(q[0]+19),185-5*(q[1]-5))
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,full=False,hatch=True):
 if hatch:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 if full:outline(s,g['full'],fn)
 else:lines(s,g['section'],fn)
def bigarrow(s,x,y,dx,dy):
  a,b=x-dx*5.5,y-dy*5.5;s.poly([(x,y),(a-.85*dy,b+.85*dx),(a+.85*dy,b-.85*dx)],fill=1)
def rough(s,a,b,v):
 s.line(a,b,s.thin);d=math.dist(a,b);s.arrow(*a,(a[0]-b[0])/d,(a[1]-b[1])/d)
 draw_parameter_symbol(s,b,value='Ra '+v,style=SymbolStyle(width=s.thin))
def rad(c,r,a):return (c[0]+r*math.cos(math.radians(a)),c[1]+r*math.sin(math.radians(a)))
def render(step,pdf,m=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 if m=='thin_old':s.thin=.22
 solid=cq.importers.importStep(str(step)).val();f,p,a,b=views(solid)
 outline(s,f,F);outline(s,p,P);section(s,a,A,True,m!='missing_hatch');section(s,b,B,m!='removed_B',m!='missing_hatch')
 # Do not draw physical sharp edges at tangent joints.
 for x in (210,560):s.center((x,75),(x,134),anchors=[])
 s.center((210,196),(210,374),anchors=[]);s.center((92,285),(328,285),anchors=[(210,285)])
 # Small hole centers, exact ortho directions.
 for x,y,r,sm in ((124,347,5,True),(298,223,7,False)):
  s.center((x-r-3,y),(x+r+3,y),anchors=[(x,y)],solid=sm)
  s.center((x,y-r-3),(x,y+r+3),anchors=[(x,y)],solid=sm)
 # A-A cuts y=0 from -Y: upward in plan.
 for xx in (86,334):
  draw_tick(s,(xx,285),((-1 if xx==86 else 1),0),5,m,first=(xx==86),width=.8,first_vector=(-1,0))
  dy=1 if m=='reverse_section' else -1
  s.line((xx,285-dy*13),(xx,285),.30);bigarrow(s,xx,285,0,dy);s.text(xx-14 if xx<210 else xx+14,283,'А',7)
 # B-B cuts x=0 from +X: leftward in plan.
 for yy in (193,377):
  draw_tick(s,(210,yy),(0,(-1 if yy==193 else 1)),5,m,width=.8,first_vector=(0,-1));s.line((223,yy),(210,yy),.30);bigarrow(s,210,yy,-1,0);s.text(229,yy+2,'Б',7)
 s.text(560,65,'А-А',7);s.text(560,225,'Б-Б',7)
 # Panel envelope and reference derived rise.
 s.hd(100,320,61,121,121,'110±0,2' if m!='wrong_length' else '111±0,2')
 s.vd(42,205,365,100,100,'80±0,2' if m!='wrong_width' else '81±0,2')
 s.vd(350,83,125,210,320,'21*' if m!='wrong_rise' else '22*')
 # Dimensions from the actual window boundaries; three physical adjacent intervals, last margin is not closed.
 for y0,y1,tx in ((235,269,'17±0,2'),(269,301,'16±0,2'),(301,335,'17±0,2'),(335,365,'15±0,2')):
  if m=='wrong_bridge_width' and y0==269:tx='15±0,2'
  if m=='wrong_window_width' and y0==235:tx='18±0,2'
  s.vd(377,y0,y1,248,248 if y1!=365 else 320,tx)
 s.hd(172,248,397,335,335,'38*' if m!='wrong_window_ref' else '39*')
 # Hole positions from near actual panel edges.
 s.hd(100,124,386,365,347,'12±0,2' if m!='wrong_hole1_x' else '13±0,2')
 s.hd(298,320,183,223,205,'11±0,2' if m!='wrong_hole2_x' else '12±0,2')
 s.vd(80,347,365,124,100,'9±0,2' if m!='wrong_hole1_y' else '8±0,2')
 s.vd(346,205,223,320,298,'9±0,2' if m!='wrong_hole2_y' else '8±0,2')
 s.leader((124-5/math.sqrt(2),347+5/math.sqrt(2)),(145,376),(182,376),'⌀5±0,1' if m!='wrong_hole1_d' else '⌀6±0,1')
 s.leader((298+7/math.sqrt(2),223-7/math.sqrt(2)),(337,194),(373,194),'⌀7±0,1' if m!='wrong_hole2_d' else '⌀8±0,1')
 # Genuine inner arch radius, measured normal thickness of the planar tail.
 tip=A(rad((0,5),14,45));s.leader(tip,(536,139),(500,139),'R14±0,2' if m!='wrong_arch_r' else 'R15±0,2')
 s.line((450,121),(417,121),.30);s.line((450,125),(417,125),.30)
 s.line((419,110),(419,146),.30);s.arrow(419,121,0,1);s.arrow(419,125,0,-1)
 s.dtext(416.8,138,'2±0,1' if m!='wrong_t' else '2,5±0,1',True)
 # Source detail around the left tangent foot, linked to actual section.
 source=A((-19,5));rr=18
 
 if m!='missing_detail_source':s.circle(*source,rr,.30)
 dl=(source[0]-rr*math.cos(math.pi/4),source[1]-rr*math.sin(math.pi/4))
 s.line(dl,(480,80),.30);s.line((480,80),(450,80),.30);s.text(465,77,'В' if m!='wrong_detail_label' else 'Г',7)
 s.text(745,126,'В (5:1)' if m!='wrong_detail_scale_text' else 'В (4:1)',7)
 center=(745,185);radius=45
 s.c.saveState();cl=s.c.beginPath();cl.circle(*s.p(*center),radius*U);s.c.clipPath(cl,stroke=0,fill=0)
 fn=(lambda q:(745+4*(q[0]+19),185-4*(q[1]-5))) if m=='wrong_detail_scale' else C
 section(s,a,fn,False,m!='missing_detail_hatch');s.c.restoreState();s.circle(*center,radius,.30)
 tip=C(rad((-19,5),5,-45));s.leader(tip,(700,140),(660,140),'2×R5±0,2' if m!='wrong_foot_r' else '2×R4±0,2')
 # Surface requirements, unspecified method, no blanket invention.
 rough(s,A((-40,2)),(438,93),'3,2' if m!='wrong_flat_ra' else '1,6')
 rough(s,A(rad((0,5),14,25)),(570,146),'3,2' if m!='wrong_arch_ra' else '1,6')
 rough(s,B((25,1)),(590,319),'6,3' if m!='wrong_window_ra' else '3,2')
 rough(s,(298-7/math.sqrt(2),223+7/math.sqrt(2)),(297,256),'6,3' if m!='wrong_hole_ra' else '3,2')
 notes=['1. Толщина задана по нормали на всех',
 '   участках листа.',
 '2. Окна и перемычка симметричны',
 '   относительно плоскости Б-Б.',
 '3. Ra 6,3 — кромки двух окон и стенки',
 '   обоих отверстий; прочие не указанные',
 '   поверхности не нормированы.',
 '4. * Размеры для справок.',
 '5. Материал, технология и развёртка',
 '   не заданы. Учебный лист. Не для производства.']
 if m=='wrong_tt':notes[0]='1. Толщина задана по вертикали.'
 for i,tx in enumerate(notes):s.text(652,444+8*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0275.step',ROOT/'SPURV-0275.pdf')
