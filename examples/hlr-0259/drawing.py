from geometry import *
from sheet_style import S,U,CAP,FONT
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle,general_finish
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
class Sheet(S):
 def __init__(self,path):
  self.w,self.h=420,297;pdfmetrics.registerFont(TTFont('Drawing',str(FONT)));self.c=canvas.Canvas(str(path),pagesize=(420*U,297*U),invariant=True,initialFontName='Drawing');self.c.setAuthor('СПУРВ');self.events=[]
def F(q):return(112+q[0],100-q[1])
def A(q):return(88+q[0],210-q[1])
def B(q):return(196+q[0],210-q[1])
def G(q):return(302+q[0],110-q[1])
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def polar(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def proj(s,g,fn):
 for poly in g['sharp']+g['silhouette']:
  for a,b in zip(poly,poly[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut):
 loops=closed_loops(g['section']);p=s.c.beginPath()
 for loop in loops:
  q=[fn(z) for z in loop];p.moveTo(*s.p(*q[0]));[p.lineTo(*s.p(*v)) for v in q[1:]];p.close()
 if mut!='no_hatch':
  s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
  for k in range(-400,850,3):s.line((k,0),(k-297,297),.22)
  s.c.restoreState()
 proj(s,g['full'],fn)
def mark(s,x,y,t,n=-1):
 s.line((x,y-3),(x,y+3),.8);s.line((x,y),(x+8,y),.22);s.arrow(x,y,n,0);s.text(x+(15 if t=='Б' else 12),y+1.6,t,5)
def rough(s,t,e,val):
 s.line(t,e,.22);s.arrow(*t,*unit(sub(t,e)));draw_parameter_symbol(s,e,value=val,style=SymbolStyle(width=.22))
def render(step,pdf,mut=None):
 g=cq.importers.importStep(str(step)).val();f,a,b=views(g);s=Sheet(pdf);s.c.setTitle('СПУРВ.0259 Гайка разрезная учебная');s.rect(20,5,415,292,.6)
 proj(s,f,F);cut(s,a,A,mut);cut(s,b,B,mut)
 c=F((0,0));draw_center(s,(82,100),(158,100),anchors=[c]);draw_center(s,(112,70),(112,131),anchors=[c]);s.arc(*c,12 if mut!='thread_wrong_r' else 11.4,45,270 if mut!='thread_full_arc' else 360,.22 if mut!='thread_thick' else .6)
 for x,y in [(142,93),(147,108)]:
  draw_center(s,(x-4.5,y),(x+4.5,y),anchors=[(x,y)]);draw_center(s,(x,y-4.5),(x,y+4.5),anchors=[(x,y)])
 for y in (70,131):mark(s,112,y,'А',1 if mut=='wrong_cut' else -1)
 for y in (82,125):mark(s,142,y,'Б')
 s.text(88,169,'А-А',7);s.text(196,180,'Б-Б',7)
 draw_center(s,(88,190),(88,218),anchors=[(88,203)]);draw_center(s,(203,190),(203,218),anchors=[(203,203)])
 for x in (76,100):
  if not (mut=='thread_missing_line' and x==100):s.line((x,196),(x,210),.22 if mut!='thread_thick' else .6)
 s.leader(polar(c,24,135),(74,59),(41,59),'⌀48±0,1')
 s.leader(polar(c,12 if mut!='thread_wrong_tip' else 10.9175,135),(80,81),(39,81),'M24×2-6H' if mut!='thread_wrong_pitch' else 'M24×1,5-6H')
 s.hd(112,146,47,70,88,'34±0,1');s.hd(112,152,146,131,114,'40±0,1')
 s.vd(171,88,100,146,158,'12±0,1');s.vd(171,100,114,158,152,'14±0,1')
 for x in (194,198):s.line((x,210),(x,235),.22)
 s.line((188,232),(224,232),.22);s.arrow(194,232,1,0);s.arrow(198,232,-1,0);s.text(214,230.4,'4±0,1',3.5)
 rev=hlr(g,(0,0,1 if mut=='wrong_rear' else -1),(1,0,0));proj(s,rev,G);gc=G((0,0));s.text(302,51,'Г',7)
 draw_center(s,(272,110),(349,110),anchors=[gc]);draw_center(s,(302,81),(302,140),anchors=[gc]);
 if mut!='missing_rear_thread':s.arc(*gc,12,45,270,.22)
 for x,y in ((337,102),(332,117)):
  draw_center(s,(x-4.5,y),(x+4.5,y),anchors=[(x,y)]);draw_center(s,(x,y-4.5),(x,y+4.5),anchors=[(x,y)])
 s.hd(302,337,67,81,102,'35±0,1' if mut!='swap_hole_x' else '30±0,1');s.hd(302,332,153,140,117,'30±0,1' if mut!='swap_hole_x' else '35±0,1')
 for y in (102,110):s.line((337 if y==102 else 349,y),(369,y),.22)
 s.line((365,94),(365,116),.22);s.arrow(365,102,0,1);s.arrow(365,110,0,-1);s.line((365,94),(388,94),.22);s.text(376.5,92.4,'8±0,1' if mut!='swap_hole_y_dims' else '7±0,1',3.5)
 for y in (110,117):s.line((349 if y==110 else 332,y),(357,y),.22)
 s.line((353,104),(353,128),.22);s.arrow(353,110,0,1);s.arrow(353,117,0,-1);s.line((353,128),(382,128),.22);s.text(367.5,126.4,'7±0,1' if mut!='swap_hole_y_dims' else '8±0,1',3.5)
 tip=polar((337,102),3,145);s.leader(tip,(294,78),(262,78),'2 отв. ⌀6 H12' if mut!='wrong_hole_count' else '1 отв. ⌀6 H12')
 s.line((98,228),(98,210),.22);s.arrow(98,210,0,-1);s.text(98,235,'Г',5)
 s.vd(54,196,210,64,64,'14±0,1');rough(s,A((-16,14)),(69,186),'Ra 1,6');s.line((112,210),(118,210),.22);draw_parameter_symbol(s,(118,210),value='Ra 1,6',style=SymbolStyle(width=.22));rough(s,polar(c,24,208),(45,103),'Ra 3,2')
 general_finish(s,tip=(346,29),bracket_tip=(400,27),value='Ra 6,3',brackets=(389,412,24))
 notes=['1. Паз симметричен относительно продольной оси.','2. Резьба сквозная, правая.','3. STEP: условный цилиндр, винтовой профиль не задан.','4. Материал, технология не заданы.','5. Учебный лист. Не для производства.']
 if mut=='wrong_hand':notes[1]='2. Резьба сквозная, левая.'
 for j,t in enumerate(notes):s.text(233,187+j*9,t,3.3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='1:1',revision=R['revision'],page_format='А3');s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0259.step',ROOT/'SPURV-0259.pdf')
