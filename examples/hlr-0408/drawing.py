from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
def lines(s,rr,fn):
 for row in rr:
  # Edge-on analytic curves may be returned by HLR as hundreds of collinear samples.
  a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
  if l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2) and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):
   s.line(fn(a),fn(b),.60);continue
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section0(s,g,fn,m,label):
 if m!='missing_rear_'+label:outline(s,g['full'],fn)
 if m!='missing_hatch_'+label:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p)for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 lines(s,g['section'],fn)
def big(s,q,d):
 x,y=q;dx,dy=d;v=(x-5.5*dx,y-5.5*dy);s.poly([q,(v[0]-.85*dy,v[1]+.85*dx),(v[0]+.85*dy,v[1]-.85*dx)],fill=1)
def cut_mark(s,q,out,d,t,xy,m):
 # ГОСТ2.305 §6.5: arrow at 2.5 mm from OUTER end; stroke length8 (2.5+5.5), 2.303 table1.
 if m=='reverse_'+t:d=(-d[0],-d[1])
 x,y=q;ox,oy=out;dx,dy=d
 oa,ia=(5,5)if m=='bad_offset'else(2.5,3.5)if m=='short_stroke'else(2.5,5.5)
 s.line((x+oa*ox,y+oa*oy),(x-ia*ox,y-ia*oy),.8);s.line((x-13*dx,y-13*dy),q,.30);big(s,q,d);s.text(*xy,t,7)
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
F=lambda q:(150+2*q[0],250-2*q[1]);T=lambda q:(150+2*q[0],355-2*q[1]);D=lambda q:(150+2*q[0],80-2*q[1]);R=lambda q:(315+2*q[0],250-2*q[1]);A=lambda q:(475+2*q[0],250-2*q[1]);B=lambda q:(625+2*q[0],250-2*q[1]);C=lambda q:(475+2*q[0],380-2*q[1])
def plus(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
_view_cache={}
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 from pathlib import Path
 import hashlib
 digest=hashlib.sha256(Path(step).read_bytes()).hexdigest()
 if m is None or digest not in _view_cache:
  solid=cq.importers.importStep(str(step)).val();_view_cache.clear();_view_cache[digest]=views(solid)
 f,t,d,r0,a,b,c=_view_cache[digest]
 for gg,fn in zip((f,t,d,r0),(F,T,D,R)):outline(s,gg,fn)
 for gg,fn,tag in [(a,A,'A'),(b,B,'B'),(c,C,'C')]:section0(s,gg,(lambda q:(475+3*q[0],380-3*q[1]))if m=='wrong_scale_C'and tag=='C'else fn,m,tag)
 for tx,x,y in [('А-А',475,151),('Б-Б'if m!='wrong_caption'else'А-А',625,151),('В-В',455,350)]:s.text(x,y,tx,7)
 s.hd(116,144,265,250,250,'⌀14'if m!='wrong_stem_d'else'⌀16')
 s.vd(83,166,250,106,116,'42'if m!='wrong_height'else'43')
 if m=='old_closed_chain':s.vd(209,166,186,194,194,'10')
 if m!='missing_stem_length':s.vd(97,186,250,106,116,'32')
 s.hd(130,178,399,355,355,'24'if m!='wrong_distance'else'25')
 s.vd(414,166,178,445,445,'6'if m!='wrong_hex_depth'else'7')
 s.vd(415,240,250,451,451,'5'if m!='wrong_H_depth'else'6')
 for fn,xy,rad,u,el,end,lab in [(T,(-10,0),24,(-1,0),(88,328),(55,328),'R12'if m!='wrong_R12'else'R11'),(T,(14,0),16,(1,0),(215,328),(254,328),'R8'),(T,(14,0),5,(0,-1),(213,300),(253,300),'⌀5'),(D,(-10,0),4,(0,-1),(190,38),(236,38),'⌀4')]:
  s.leader(plus(fn(xy),u,rad),el,end,lab)
 for q,out,xy in[((95,355),(-1,0),(79,374)),((205,355),(1,0),(221,374))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 for q,out,xy in[((130,319),(0,-1),(142,307)),((130,391),(0,1),(142,408))]:cut_mark(s,q,out,(-1,0),'Б',xy,m)
 for q,out,xy in[((106,220),(-1,0),(91,237)),((156,220),(1,0),(174,237))]:cut_mark(s,q,out,(0,1),'В',xy,m)
 # Actual centered axes, separate minor/major addresses.
 for fn in (T,D):
  s.center(fn((-24,0)),fn((24,0)),anchors=[fn((-10,0)),fn((14,0))],solid=m=='solid_axis')
  for x,r1 in [(-10,12),(14,8)]:
   s.center(fn((x,-r1-2)),fn((x,r1+2)),anchors=[fn((x,0))],solid=m=='solid_axis')
 for fn in (F,A):
  s.center(fn((-10,43.5)),fn((-10,-1.5)),anchors=[fn((-10,0)),fn((-10,42))],solid=m=='solid_axis')
  s.center(fn((14,43.5)),fn((14,30.5)),anchors=[fn((14,32)),fn((14,42))],solid=m=='solid_axis')
 for fn in (R,B):s.center(fn((0,43.5)),fn((0,-1.5)),anchors=[fn((0,0)),fn((0,42))],solid=m=='solid_axis')
 s.center(C((-19,0)),C((-1,0)),anchors=[C((-10,0))],solid=m=='solid_axis');s.center(C((-10,-9)),C((-10,7)),anchors=[C((-10,0))],solid=m=='solid_axis')
 s.line((228,200),(215,200),.30);big(s,(215,200),(-1,0));s.text(235,193,'Г',7);s.text(315,151,'Г',7)
 s.text(40,440,'Номинальные координаты и уровни, мм',3.5,False)
 table(s,(40,95,140,185,235,285),453,[('Элемент','X','Y','Z','Размер'),('Стержень','-10','0','0–32','⌀14'),('Головка 1','-10','0','32–42','R12'),('Головка 2','14','0','32–42','R8'),('Шестигр.','-10','0','36–42','R5'),('Сквозное','14','0','32–42','⌀5'),('Глухое','-10','0','0–5','⌀4')])
 for i,tx in enumerate(['Положение X, Y по виду сверху; Z от торца стержня.','Контур головки — две общие внешние касательные к дугам.','Шесть вершин на окружности R5; первая вершина по +X.','Лыска: Y=5; Z=10–20. В-В: Z=15.','А-А: Y=0; Б-Б: X=-10.']):s.text(320,460+10*i,tx,3.5,False)
 notes=['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,479+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0408',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Палец учебный','с двурадиусной','касательной головкой']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0408.step',ROOT/'SPURV-0408.pdf')
