import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from reportlab.pdfbase import pdfmetrics
def F(p):return (45+2*p[0],105-2*p[1])
def T(p):return (45+2*p[0],205-2*p[1])
def A(p):return (330+2*p[0],105-2*p[1])
def B(p):return (330+2*p[0],235-2*p[1])
def G(p):return (45+p[0],350-p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 for l in g['smooth']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.22)
def hatch(s,g,fn,skip=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for l in loops:
  p=[fn(q) for q in l];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if not skip:
  for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for l in loops:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0164','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,d=(0,-1)):
 x,y=p;dx,dy=d;s.line((x-3,y),(x+3,y),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x,y-12*dy+2,t,7)
def scaled_heading(s,x,y,t,suffix):
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
 s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def center(s,p,rx=12,ry=9):
 x,y=p;s.center((x-rx,y),(x+rx,y),anchors=[p]);s.center((x,y-ry),(x,y+ry),anchors=[p])
def radial(r,a):a=math.radians(a);return (90+r*math.cos(a),r*math.sin(a))
def rough_lead(s,tip,bend,ra):
 s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def short_depth(s,x,a,b,xa,xb,side,t,end):
 # a,b sorted paper values; side=-1 shelf above, +1 shelf below.
 for y,q in ((a,xa),(b,xb)):s.line((q,y),(x+2 if q<x else x-2,y),.22)
 s.line((x,a-6),(x,b+6),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
 y=a-6 if side<0 else b+6;s.line((x,y),(end,y),.22);s.text((x+end)/2,y-1.5,t,3.5)
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,g)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0164 - Крышка фасонная с расточками');w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);hatch(s,a,A);outline(s,b['full'],B);hatch(s,b,B,mutation=='omit_hatch');outline(s,g,G)
 s.text(442,38,'А-А',w('small_A',7,5));s.text(442,170,w('wrong_B','Б-Б','В-В'),7)
 # True nominal global thickness. Local inclined shelf begins at arc center X90.
 s.vd(30,57,105,45,45,w('thickness','24±0,1','25±0,1'))
 o=F((90,24));rr=46;th=math.pi/12;x,y=o
 s.line(o,(x+rr+4,y),.22);s.arc(x,y,rr,-15,15,.22);s.arrow(x+rr*math.cos(th),y+rr*math.sin(th),-math.sin(th),math.cos(th));s.arrow(x+rr,y,0,-1);s.text(x+30,y-2,w('slope','15°±0,5°','17°±0,5°'),3.5)
 # Lower normal projection, physically opposite entrance.
 s.line((280,118),(280,106),.22);s.arrow(280,106,0,-1);s.text(289,118,'Г',7)
 scaled_heading(s,100,315,'Г','(1:1)')
 # Outer contour coordinate identifiers with actual vertex endpoints.
 labels=[((33,247),(25,247)),((90,252),(75,252)),((98,269),(85,269)),((199,269),(214,269)),((179,240),(162,240)),((240,258),(253,258)),((239,151),(252,151)),((162,169),(150,169)),((188,136),(203,136)),((83,136),(70,136)),((107,174),(120,174)),((33,155),(25,155))]
 for i,(p,(bend,end)) in enumerate(zip(R['nominal']['vertices'],labels),1):
  s.leader(T(p),bend,end,w('swap_vertices',f'К{i}',f'К{4 if i==3 else 3}' if i in (3,4) else f'К{i}'),3.2)
 center(s,T((90,0)),48,50);s.text(218,201,'О2',3.5)
 s.leader(T(radial(22,40)),T(radial(31,40)),(302,T(radial(31,40))[1]),w('radius','R22±0,2','R23±0,2'))
 s.text(52,201,'О',3.5);s.line((31,205),(45,205),.22);s.line((45,199),(45,211),.22)
 # Two actual section traces, observer -Y, at Y=-6 and +9.
 for Y,l in ((-6,'А'),(9,'Б')):
  for x in (37,281):cut_mark(s,(x,T((0,Y))[1]),l,w('reverse_cut',(0,-1),(0,1)) if l=='А' else (0,-1))
 center(s,T((43,-6)),24,24);s.leader(T((54,-6)),(166,196),(181,196),w('swap_top','1','2'))
 center(s,G((77,-9)),13,13);s.leader(G((86,-9)),(150,380),(165,380),w('swap_bottom','2','1'))
 # Cylinder depths measured from distinct physical entry planes, not total blank height.
 s.center((416,49),(416,89),anchors=[(416,57),(416,81)])
 s.vd(409,57,81,394,402,w('top_depth','12±0,1','13±0,1'))
 short_depth(s,431,57,65,438,430,-1,w('top_cb_depth','4±0,1','5±0,1'),461)
 s.center((484,201),(484,244),anchors=[(484,209),(484,235)])
 s.vd(479,209,235,472,466,w('bottom_depth','13±0,1','14±0,1'))
 short_depth(s,498,225,235,496,502,1,w('bottom_cb_depth','5±0,1','6±0,1'),532)
 rough_lead(s,A((36,18)),(369,47),w('top_ra','1,6','3,2'))
 rough_lead(s,B((71,8)),(443,260),w('bottom_ra','3,2','1,6'))
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 # Table of independent axes and opposite entries, depth callouts at sections.
 xs=[26,65,117,166,224,288,342,398];ys=[278,287,296,305]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Отв.','X±0,1','Y±0,1','d±0,1','D±0,1','Вход','Глубины'),('1','43','-6',w('top_d','⌀14','⌀15'),w('top_D','⌀22','⌀23'),'Сверху','А-А'),('2',w('bottom_x','77','78'),'9',w('bottom_d','⌀12','⌀13'),w('bottom_D','⌀18','⌀19'),'Снизу','Б-Б')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.1,val,3.2)
 xs=[180,230,282,340,398];ys=[315+7*j for j in range(14)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Точка','X±0,1','Y±0,1','Примечание')]
 for i,(x,y) in enumerate(R['nominal']['vertices'],1):
  # Arc endpoints controlled by the center and radius, given as reference only.
  rows.append((f'К{i}',str(x)+('*' if i in (6,7) else ''),str(y)+('*' if i in (6,7) else ''),'Кромка дуги' if i in (6,7) else '-'))
 if mutation=='vertex_table':rows[4]=('К4','73','-28','-')
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-1.7,val,3.0)
 for y,txt in [(313,'1. X, Y от О на плане; X вправо, Y вверх.'),(321,'2. Центр О2: X90±0,1; Y=0. Дуга 180° между К6 и К7.'),(329,'3. Наклонная полка начинается в плоскости X центра О2.'),(337,'4. Расточки глухие, дно плоское; глубины от своих входов.'),(345,'5. Неуказанные ±0,2 мм. Заусенцы удалить. * Размер для справок.'),(353,'6. Учебное задание. Не для производства.')]:
  s.text(405,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0164.step',ROOT/'SPURV-0164.pdf')
