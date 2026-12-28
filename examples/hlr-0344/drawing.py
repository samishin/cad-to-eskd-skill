"""One-sheet A1, two actual full cuts and three clipped true 5:1 detail projections."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
F=lambda p:(90+2*p[0],75-2*p[1])
T=lambda p:(90+2*p[0],300-2*p[1])
A=lambda p:(430+2*p[0],100-2*p[1])
B=lambda p:(820+2*p[0],100-2*p[1])
V0=lambda p:(180+5*(p[0]-26.5),430-5*(p[1]-22.5))
G=lambda p:(430+5*(p[0]-74),430-5*(p[1]-22.5))
D=lambda p:(600+5*(p[0]-104),430-5*(p[1]-51))
DETAILS=[((26.5,22.5),16,V0,'В',(180,375)),((74,22.5),12,G,'Г',(430,375)),((104,51),5,D,'Д',(600,390))]
def unit(a):m=math.hypot(*a);return tuple(x/m for x in a)
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,hatch=True,full=True):
 if hatch:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 if full:outline(s,g['full'],fn)
 else:lines(s,g['section'],fn)
def clip_detail(view,center,r):
 result=[]
 for ln in view['sharp']+view['silhouette']:
  for a,b in zip(ln,ln[1:]):
   v=sub(b,a);w=sub(a,center);aa=sum(x*x for x in v);bb=2*sum(x*y for x,y in zip(v,w));cc=sum(x*x for x in w)-r*r;disc=bb*bb-4*aa*cc
   if aa<1e-16 or disc<=0:continue
   d=math.sqrt(disc);lo=max(0,(-bb-d)/(2*aa));hi=min(1,(-bb+d)/(2*aa))
   if hi-lo>1e-7:result.append([add(a,v,lo),add(a,v,hi)])
 return result
def mark(s,t,d,nearend,label,text,mut):
 n=(-d[1],d[0]);s.line(add(t,n,nearend*2.5),add(t,n,-nearend*8.5),.8);dd=tuple(-x for x in d) if mut=='reverse_cut' else d
 h=2.7 if mut=='old_cut_arrow' else 5.5;b=add(t,dd,-h);w=.55 if mut=='old_cut_arrow' else h*math.tan(math.radians(8.75));s.line(add(t,dd,-12),t,.3);s.poly([t,add(b,n,w),add(b,n,-w)],fill=1);s.text(*text,label,7)
MARKS=[((230,45.5),(-1,0),-1,'А',(246,48)),((230,85.5),(-1,0),1,'А',(246,88)),((298,45.5),(1,0),1,'Б',(282,48)),((298,85.5),(1,0),-1,'Б',(282,88))]
def heading(s,x,y,t,suffix=None):
 if suffix is None:s.text(x,y,t,7);return
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def source_detail(s,center,r,label,theta,el,end,mut):
 c=T(center);rr=2*r;s.c.setLineWidth(.3*U)
 if mut!='missing_source_circle':s.c.circle(*s.p(*c),rr*U,stroke=1,fill=0)
 ang=math.radians(theta);tip=(c[0]+rr*math.cos(ang),c[1]-rr*math.sin(ang));s.line(tip,el,.3);s.line(el,end,.3);s.text((el[0]+end[0])/2,el[1]-1.5,label,5)
def radi(s,fn,center,r,deg,dist,shelf,label):
 a=math.radians(deg);tip=fn((center[0]+r*math.cos(a),center[1]+r*math.sin(a)));el=add(tip,(math.cos(a),-math.sin(a)),dist);end=(el[0]+shelf,el[1]);s.leader(tip,el,end,label)
def render(step,pdf,m=None):
 s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 shape=cq.importers.importStep(str(step)).val();f,t,a,b=views(shape);outline(s,f,F);outline(s,t,T);section(s,b if m=='swap_cut' else a,A,m!='missing_hatch',m!='removed_A');section(s,a if m=='swap_cut' else b,B,m!='missing_hatch',m!='removed_B')
 heading(s,500,67,'А-А');heading(s,750,67,'Б-Б' if m!='wrong_caption' else 'Е-Е')
 for z in MARKS:mark(s,*z,m)
 # Main and plan independent envelope/center coordinates, no redundant dependent widths.
 s.hd(90,330,25,55,55,'120' if m!='wrong_L' else '121');s.vd(67,55,75,90,90,'10' if m!='wrong_H' else '11');s.vd(36,160,300,90,90,'70' if m!='wrong_W' else '71')
 s.hd(90,126,320,300,260,'18' if m!='wrong_S1_X' else '19');s.hd(126,246,320,260,260,'60' if m!='wrong_S1_spacing' else '61');s.hd(90,160,342,300,250.2,'35' if m!='wrong_S2_X' else '36');s.hd(160,230,342,250.2,250.2,'35' if m!='wrong_S2_spacing' else '34')
 s.vd(56,260,300,126,90,'20' if m!='wrong_S1_Y' else '21');s.vd(46,250.2,300,160,90,'24,9' if m!='wrong_S2_Y' else '24,8')
 s.hd(90,298,140,160,198,'104' if m!='wrong_S3_X' else '105');s.vd(350,198,300,298,330,'51' if m!='wrong_S3_Y' else '52')
 # True center crosses on small projected circles; dimensions' extensions do not duplicate centerline segments.
 for x,y,r,up,down in ((126,260,2,True,False),(246,260,2,True,False),(160,250.2,2.6,True,False),(230,250.2,4,True,False),(298,198,3.2,False,True)):
  s.line((x-r-1,y),(x+r+1,y),.3);s.line((x,y),(x,y-r-1 if up else y+r+1),.3)
 src=[((26.5,22.5),16,'В',135,(118,213),(94,213)),((74,22.5),12,'Г',45,(268,218),(285,218)),((104,51),5,'Д',155,(276,184),(260,184))]
 for i,z in enumerate(src):source_detail(s,*z,'missing_source_circle' if m=='missing_source_circle' and i==0 else None)
 for i,(center,r,fn,label,loc) in enumerate(DETAILS):
  if m=='wrong_detail_scale_geometry' and i==1:fn=lambda p:(430+3*(p[0]-74),430-3*(p[1]-22.5))
  if m!='missing_detail' or i!=1:lines(s,clip_detail(t,center,r),fn)
  heading(s,*loc,label if m!='wrong_detail_label' or i!=1 else 'Е','(5:1)' if m!='wrong_detail_scale_label' or i!=1 else '(3:1)')
 # Explicit addressed actual small radii on true 5:1 detail, S2 ends differ.
 radi(s,V0,(18,20),1,180,22,-34,'R1 (2 места)' if m!='wrong_S1_R' else 'R1,1 (2 места)')
 radi(s,V0,(35,24.9),1.3,135,23,-25,'R1,3' if m!='swap_S2_radii' else 'R2')
 radi(s,G,(70,24.9),2,45,24,25,'R2' if m!='swap_S2_radii' else 'R1,3')
 radi(s,D,(104,51),1.6,-45,24,24,'R1,6' if m!='wrong_S3_R' else 'R1,5')
 # Geometric nominal minimum only, source location x70 actual gap, never a functional minimum tolerance.
 s.vd(403,428,437.5,410,410,'1,9*' if m!='wrong_web' else '1,9 min')
 # True circle center crosses in the actual 5:1 details. Each source radius address remains visible.
 for (fn,c,r0) in ((V0,(18,20),1),(V0,(35,24.9),1.3),(G,(70,24.9),2),(G,(78,20),1),(D,(104,51),1.6)):
  x,y=fn(c);rr=5*r0;draw_center(s,(x-rr-1,y),(x+rr+1,y),anchors=[(x,y)],solid=rr<=6,width=.3);draw_center(s,(x,y-rr-1),(x,y+rr+1),anchors=[(x,y)],solid=rr<=6,width=.3)
 notes=['1. Прямые участки окон — общие внешние', '   касательные к торцевым дугам.', '2. * Размер для справок.', '3. Материал, допуски, шероховатость,', '   контроль и технология не заданы.', '4. Учебная геометрия; не для производства.']
 if m=='invent_process':notes[4]='   контроль и проволочная электроэрозия.'
 for i,v in enumerate(notes):s.text(652,478+8*i,v,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.45)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0344.step',ROOT/'SPURV-0344.pdf')
