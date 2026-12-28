"""One-sheet formed-state cover, actual true normal offsets; no flat pattern or process inference."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
F=lambda p:(90+2*p[0],95-2*p[1])
T=lambda p:(90+2*p[0],370-2*p[1])
A=lambda p:(425+4*p[0],105-4*p[1])
B=lambda p:(793+4*p[0],258-4*p[1])
C=lambda p:(435+2*p[0],390-2*p[1])
def norm_segments(rr):
 # Unify collinear repeated HLR projection intervals on front view only; no invented contour.
 groups={};out=[]
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)<1e-8:continue
   if abs(a[1]-b[1])<1e-7:key=(0,round(a[1],7));t=sorted((a[0],b[0]))
   elif abs(a[0]-b[0])<1e-7:key=(1,round(a[0],7));t=sorted((a[1],b[1]))
   else:out.append([a,b]);continue
   groups.setdefault(key,[]).append(t)
 for (axis,k),vv in groups.items():
  vv.sort();merged=[]
  for lo,hi in vv:
   if merged and lo<=merged[-1][1]+1e-6:merged[-1][1]=max(hi,merged[-1][1])
   else:merged.append([lo,hi])
  for lo,hi in merged:out.append([(lo,k),(hi,k)] if axis==0 else [(k,lo),(k,hi)])
 return out
def lines(s,rr,fn,w=.60):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),w)
def outline(s,g,fn,norm=False):
 rr=g['sharp']+g['silhouette'];lines(s,norm_segments(rr) if norm else rr,fn)
def top_smooth(t):
 def d(p):return math.hypot(p[0]-max(40,min(110,p[0])),p[1]-45)
 return [ln for ln in t['smooth'] if all(abs(p[1])<1e-5 for p in ln) or all(abs(p[1]-90)<1e-5 for p in ln) or all(abs(d(p)-5)<1e-5 for p in ln) or all(abs(d(p)-11)<1e-5 for p in ln)]
def section(s,g,fn,hatch=True,full=False):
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
def mark(s,t,d,nearend,label,text,mut):
 n=(-d[1],d[0]);s.line(add(t,n,nearend*2.5),add(t,n,-nearend*8.5),.8);dd=tuple(-x for x in d) if mut=='reverse_cut' else d
 h=2.7 if mut=='old_cut_arrow' else 5.5;b=add(t,dd,-h);w=.55 if mut=='old_cut_arrow' else h*math.tan(math.radians(8.75));s.line(add(t,dd,-12),t,.3);s.poly([t,add(b,n,w),add(b,n,-w)],fill=1);s.text(*text,label,7)
MARKS=[((130,167.5),(-1,0),-1,'А',(146,170)),((130,388.5),(-1,0),1,'А',(146,391)),((240,167.5),(1,0),1,'Б',(224,170)),((240,388.5),(1,0),-1,'Б',(224,391)),((79.5,280),(0,-1),1,'В',(70.5,297)),((394,280),(0,-1),-1,'В',(397.5,305))]
def heading(s,x,y,t,suffix=None):
 if suffix is None:s.text(x,y,t,7);return
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def render(step,pdf,m=None):
 s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 shape=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(shape);outline(s,f,F,True);outline(s,t,T);lines(s,top_smooth(t),T,.30) if m!='missing_tangency' else None;section(s,b if m=='swap_sections' else a,A,m!='missing_hatch',False);section(s,a if m=='swap_sections' else b,(lambda p:(793+2*p[0],258-2*p[1])) if m=='wrong_B_scale_geometry' else B,m!='missing_hatch',m!='removed_B');section(s,c,C,m!='missing_hatch',m!='removed_V')
 heading(s,605,43,'А-А','(4:1)');heading(s,609,221,'Б-Б' if m!='wrong_caption' else 'Г-Г','(4:1)' if m!='wrong_B_scale_label' else '(2:1)');heading(s,585,369,'В-В')
 for z in MARKS:mark(s,*z,m)
 # Actual tangent-to-tangent base width, overall length, real thickness and flange straight segments.
 s.hd(90,390,35,93,93,'150' if m!='wrong_L' else '151');s.hd(425,785,65,101,101,'90' if m!='wrong_base_width' else '91');s.vd(398,121,169,405,405,'12' if m!='swap_flange_widths' else '20');s.vd(826,129,209,813,813,'20' if m!='swap_flange_widths' else '12');s.vd(826,101,109,785,785,'2' if m!='wrong_thickness' else '3')
 # True inner flange radii on A, no duplicate outer radius field.
 k=math.sqrt(.5);tip=A((-3*k,-4+3*k));el=add(tip,(k,k),24);end=(el[0]+22,el[1]);s.leader(tip,el,end,'R3' if m!='wrong_left_R' else 'R4')
 tip=A((90+5*k,-6+5*k));el=add(tip,(-k,k),24);end=(el[0]-22,el[1]);s.leader(tip,el,end,'R5' if m!='wrong_right_R' else 'R6')
 # Finite crown capsule dimensions: X40, center spacing70, Y45 relative to physical tangent, actual R5 at ends.
 
 for x0,y0 in ((90,380),(170,280),(310,280)):s.line((x0,y0),(x0,407),.3)
 for x0,x1,label in ((90,170,'40' if m!='wrong_rib_station' else '41'),(170,310,'70' if m!='wrong_rib_length' else '71')):s.line((x0,405),(x1,405),.3);s.arrow(x0,405,-1,0);s.arrow(x1,405,1,0);s.dtext((x0+x1)/2,403.4,label)
 s.line((170,280),(108,280),.30);s.line((110,280),(110,370),.30);s.arrow(110,280,0,-1);s.arrow(110,370,0,1);s.dtext(108.2,325,'45' if m!='wrong_rib_center' else '46',True)
 for x in (170,310):
  if x==170:draw_center(s,(x,280),(x+11,280),width=.3)
  else:draw_center(s,(x-11,280),(x+11,280),anchors=[(x,280)],width=.3)
  draw_center(s,(x,269),(x,280),width=.3)
 tip=T((110+5*k,45+5*k));el=add(tip,(k,-k),32);end=(el[0]+35,el[1]);s.leader(tip,el,end,'R5 (2 места)' if m!='wrong_crown_R' else 'R6 (2 места)')
 # B-B true convex/concave upper radii on opposite sides and top-to-top crown height6.
 tip=B((-45-5-4*k,3+4*k));el=add(tip,(-k,-k),26);end=(el[0]-24,el[1]);s.leader(tip,el,end,'R4' if m!='swap_rib_radii' else 'R2')
 tip=B((-45+11-2*k,3-2*k));el=add(tip,(k,-k),10);end=(el[0]+24,el[1]);s.leader(tip,el,end,'R2' if m!='swap_rib_radii' else 'R4')
 s.vd(710,230,254,633,665,'6' if m!='wrong_crown_height' else '7')
 notes=['1. Толщина указана по нормали.', '2. Тонкие линии на виде сверху —', '   линии касательных переходов.', '3. Сопряжения ребра одинаковы', '   вдоль всего контура.', '4. Материал, допуски, шероховатость,', '   контроль и технология не заданы.', '5. Учебная геометрия; не для производства.']
 if m=='fake_flat':notes[6]='   Развёртка, K=0,5 и формование заданы.'
 for i,v in enumerate(notes):s.text(652,473+7*i,v,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.45)
 old(751,558,'Крышка декоративная',3.5);old(751,565,'с продольным ребром',3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0347.step',ROOT/'SPURV-0347.pdf')
