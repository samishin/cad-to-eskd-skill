from terminal_tick import draw_tick
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from roughness_symbol import draw_parameter_symbol,SymbolStyle
F=lambda q:(150+2*q[0],195-2*q[1]);G=lambda q:(340+2*q[0],195-2*q[1]);T=lambda q:(150+2*q[0],310-2*q[1]);D=lambda q:(545+2*q[0],195-2*q[1])
A=lambda q:(350+2*q[0],310-2*q[1]);B=lambda q:(550+2*q[0],310-2*q[1]);C=lambda q:(745+2*q[0],310-2*q[1])
def line_rows(s,rows,fn):
 for row in rows:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):line_rows(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,full=False,hatch=True):
 if hatch:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
   for p in pp[1:]:path.lineTo(*s.p(*p))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 if full:outline(s,g['full'],fn)
 else:line_rows(s,g['section'],fn)
def bigarrow(s,x,y,dx,dy):
  a,b=x-dx*5.5,y-dy*5.5;s.poly([(x,y),(a-.85*dy,b+.85*dx),(a+.85*dy,b-.85*dx)],fill=1)
def secmark(s,x,y,tx,m):
 draw_tick(s,(x,y),((-1 if x==72 else 1),0),5,m,first=(x==72 and tx=='А'),width=.8,first_vector=(-1,0))
 d=-1 if m=='reverse_section' and tx=='Б' else 1
 s.line((x,y-d*13),(x,y),s.thin);bigarrow(s,x,y,0,d)
 s.text(x-12 if x<150 else x+12,y-2,tx,7)
def rough(s,a,b,v):
 s.line(a,b,s.thin);d=math.dist(a,b);s.arrow(*a,(a[0]-b[0])/d,(a[1]-b[1])/d)
 draw_parameter_symbol(s,b,value='Ra '+v,style=SymbolStyle(width=s.thin))
def radial(r,a):return (r*math.sin(math.radians(a)),-r*math.cos(math.radians(a)))
def render(step,pdf,m=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 if m=='thin_old':s.thin=.22
 solid=cq.importers.importStep(str(step)).val();f,g,t,d,a,b,c=views(solid)
 outline(s,f,F);outline(s,g,G);outline(s,t,T);section(s,d,D,True,m!='missing_hatch')
 section(s,a,A,False,m!='missing_hatch');section(s,b,B,m not in ('removed_B','removed_BC'),m!='missing_hatch');section(s,c,C,m not in ('removed_C','removed_BC'),m!='missing_hatch')
 if m=='hatch_behind':
  section(s,cut_projection(solid,2,4,1,(0,1,0)),B,False,True)
 # Axes; longitudinal vertical ones do not cross dimension text.
 for fn in (F,G,D):
  x,_=fn((0,0));s.center((x,67),(x,203),anchors=[])
 for fn in (T,A,B,C):
  x,y=fn((0,0));s.center((x-77,y),(x+77,y),anchors=[(x,y)]);s.center((x,y-77),(x,y+77),anchors=[(x,y)])
 # Mark true removed transverse section planes, looked downward along +z to -z.
 for z,tx in ((32,'А'),(39,'Б'),(50,'В')):
  for x in (72,228):
   secmark(s,x,195-2*z,tx,m)
 for fn,tx in ((A,'А-А'),(B,'Б-Б'),(C,'В-В')):
  x,y=fn((0,0));s.text(x,y-77,tx,7)
 # Additional opposite view (Г) looked from -X toward +X; mark on actual end view.
 s.line((105,225),(105,235),.30);bigarrow(s,105,235,0,1);s.text(94,228,'Г',7);s.text(340,55,'Г',7)
 # Actual full longitudinal cut Д-Д through radial flat normal.
 for y in (229,391):
  draw_tick(s,(150,y),(0,(-1 if y==229 else 1)),5,m,width=.8,first_vector=(0,-1));s.line((137,y),(150,y),.30);bigarrow(s,150,y,1,0);s.text(127,y+2,'Д',7)
 s.text(545,55,'Д-Д',7)
 # Overall axial length and true flange size on main/section.
 s.vd(40,75,195,90,78,'60±0,2' if m!='wrong_length' else '61±0,2')
 s.vd(244,179,195,210,222,'8±0,2' if m!='wrong_flange_h' else '9±0,2')
 s.hd(90,210,57,75,75,'⌀60' if m=='lost_body_dev' else ('⌀60±0,2' if m!='wrong_body' else '⌀61±0,2'))
 s.hd(78,222,215,195,195,'⌀72±0,2' if m!='wrong_flange' else '⌀73±0,2')
 # True flat dimension from zero axis. 32 is radial position from the actual axis to the plane.
 s.vd(245,310,374,227,150+2*math.sqrt(36**2-32**2),'32±0,2' if m!='wrong_flat' else '31±0,2')
 # Actual axial cut through counterbore; diameter margins and depth.
 s.hd(505,585,46,75,75,'⌀40±0,2' if m!='wrong_bore' else '⌀41±0,2')
 s.hd(499,591,214,195,195,'⌀46±0,2' if m!='wrong_counter' else '⌀45±0,2')
 s.vd(635,175,195,591,591,'10±0,2' if m!='wrong_counter_depth' else '11±0,2')
 # The origin ray is the axis to midpoint of unique flange flat; table angles use this sign.
 s.leader((150,374),(190,394),(218,394),'0°' if m!='wrong_origin' else '90°')
 # Distinct leaders to actual longitudinal edges, fixing semantic slot address.
 p1=F((30*math.sin(math.radians(30)),52));p2=G((-30*math.sin(math.radians(205)),52))
 s.leader(p1,(185,68),(213,68),'Е' if m!='swap_labels' else 'Ж')
 s.leader(p2,(403,66),(431,66),'Ж' if m!='swap_labels' else 'Е')
 # Actual local roughness marks; the slot requirement applies all surfaces in its addressed group.
 rough(s,F((-30,21)),(45,145),'3,2' if m!='wrong_body_ra' else '1,6')
 rough(s,D((-20,24)),(464,138),'1,6' if m!='wrong_bore_ra' else '3,2')
 rough(s,D((23,4)),(615,165),'3,2' if m!='wrong_counter_ra' else '1,6')
 rough(s,B(radial(25,65)),(613,360),'6,3' if m!='wrong_slot_ra' else '3,2')
 rough(s,A(radial(25,160)),(375,250),'6,3')
 # Angular coordinate table: no inferred developed lengths. Values are from lower face to exact radial boundary planes.
 x=[286,310,361,405,449,491,533,595,635]; y0=424;dy=11
 s.text(x[0],414,'Координаты сквозных пазов',5,False)
 for row in range(6):s.line((x[0],y0+row*dy),(x[-1],y0+row*dy),.30)
 for xx in x:s.line((xx,y0),(xx,y0+5*dy),.30)
 data=[('Паз','Участок','z1','z2','φ1','φ2','Разрез/сечение','Ra'),
       ('Е', 'осевой', '34±0,2', 'торец', '10°±1°', '30°±1°', 'Б-Б, В-В', '6,3'),
       ('Е', 'дуговой', '34±0,2', '42±0,2', '30°±1°', '65°±1°', 'Б-Б', '6,3'),
       ('Ж', 'осевой', '28±0,2', 'торец', '190°±1°', '205°±1°', 'А-А, Б-Б, В-В', '6,3'),
       ('Ж', 'дуговой', '28±0,2', '36±0,2', '160°±1°', '190°±1°', 'А-А', '6,3')]
 if m=='swap_table':data[1],data[3]=data[3],data[1]
 if m=='wrong_azimuth':data[2]=('Е', 'дуговой', '34±0,2', '42±0,2', '30°±1°', '64°±1°', 'Б-Б', '6,3')
 if m=='lost_angular_dev':data[2]=('Е','дуговой','34±0,2','42±0,2','30°±1°','65°','Б-Б','6,3')
 if m=='wrong_station':data[3]=('Ж', 'осевой', '29±0,2', 'торец', '190°±1°', '205°±1°', 'А-А, В-В', '6,3')
 if m=='wrong_section_link':data[4]=('Ж', 'дуговой', '28±0,2', '36±0,2', '160°±1°', '190°±1°', 'Б-Б', '6,3')
 for i,row in enumerate(data):
  for j,tx in enumerate(row):s.text((x[j]+x[j+1])/2,y0+7+dy*i,tx,3.5)
 # Section stations directly referenced from datum lower face via displayed z values.
 s.text(286,493,'Плоскости разрезов и сечения от нижнего торца:',3.5,False)
 s.text(286,502,'А-А — 32 мм; Б-Б — 39 мм; В-В — 50 мм.',3.5,False)
 # TT strictly above Form1.
 notes=['1. z — от нижнего торца фланца.',
 '2. φ — от луча 0° к лыске, против часовой',
 '   стрелки при взгляде с открытого торца.',
 '3. Ra — для всех поверхностей данного паза.',
 '4. Совпадающие координаты — общие границы.',
 '   Отклонения указаны возле номиналов.',
 '5. Материал, технология не заданы.',
 '   Учебный лист. Не для производства.']
 for i,tx in enumerate(notes):s.text(652,460+8*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0269.step',ROOT/'SPURV-0269.pdf')
