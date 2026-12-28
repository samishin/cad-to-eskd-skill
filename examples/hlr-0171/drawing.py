"""One A2: true HLR and two true sections of an inclined stopped undercut."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,map_uv
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
NAME='Направляющая с наклонным пазом'
def F(p):return(85+2*p[0],225-2*p[1])
def A(p):return(326+2.5*p[0],172-2.5*p[1])
def B(p):return(85+2*p[0],330-2*p[1])
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,wrong=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for row in loops:
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if not wrong:
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
  s.c.restoreState()
 for row in loops:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):
 return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0171','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def ax(s,x,y,t,direction):
 s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def hax(s,x,y,t,direction):
 s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def render(step,pdf,mutation=None):
 solid=cq.importers.importStep(str(step)).val();f,a,b=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0171 - '+NAME)
 w=lambda key,v,alt:alt if key==mutation else v
 s.rect(20,5,589,415,.6)
 outline(s,f,F);outline(s,a['full'],A);cut(s,a,A,mutation=='hatch_A');outline(s,b['full'],B);cut(s,b,B,mutation=='hatch_B')
 # Main plan: actual projection of opening and mounting holes.
 s.hd(85,213,45,65,65,w('body_x','64±0,1','65±0,1'))
 s.vd(48,65,225,85,85,w('body_y','80±0,1','81±0,1'))
 s.hd(85,149,244,225,193,w('slot_origin','32±0,1','33±0,1'))
 s.center((149,87),(149,205))
 for n,(x,y) in enumerate(((12,12),(53,68)),1):
  x0,y0=F((x,y));s.center((x0-12,y0),(x0+12,y0),anchors=[(x0,y0)]);s.center((x0,y0-12),(x0,y0+12),anchors=[(x0,y0)])
  tip=(x0+7/math.sqrt(2),y0-7/math.sqrt(2));bend=(x0+17,y0-18);end=(x0+(24 if n==1 else 30),y0-18)
  s.leader(tip,bend,end,w('hole_label','1','2') if n==1 else '2')
 for x in (78,220):ax(s,x,145,'А',1 if mutation=='cut_direction' else -1)
 for y in (58,232):hax(s,149,y,'Б',-1)
 s.text(406,47,w('scale_caption','А-А (2,5:1)','А-А (3:1)'),4 if mutation=='small_label' else 7)
 s.text(165,260,'Б-Б',7)
 # Actual incline angle in exterior extension of true section A-A.
 p0=A((64,18+64*math.tan(math.pi/12)));x0,y0=p0;r=32.;ang=math.pi/12
 s.line(p0,(x0+40,y0),.22);s.line(p0,(x0+40*math.cos(ang),y0-40*math.sin(ang)),.22)
 s.arc(x0,y0,r,0,-15 if mutation=='angle_arc' else 15,.22)
 s.arrow(x0+r,y0,0,1)
 s.arrow(x0+r*math.cos(ang),y0-r*math.sin(ang),-math.sin(ang),-math.cos(ang))
 s.dtext(x0+41,y0-17,w('slope','15°±0,2°','16°±0,2°'))
 s.vd(303,127,172,326,326,w('left_height','18±0,1','19±0,1'))
 # Local-coordinate frame directly on cut; U along top slope, V into material.
 o=A(map_uv(0,0));c=math.cos(ang);q=math.sin(ang)
 u=(o[0]+10*c,o[1]-10*q);v=(o[0]+7*q,o[1]+7*c)
 s.line(o,u,.22);s.arrow(*u,c,-q);s.text(u[0]+1,u[1]-2,'U',3.5)
 s.line(o,v,.22);s.arrow(*v,-q,-c) if mutation=='uv_reverse' else s.arrow(*v,q,c);s.text(v[0]-5,v[1]-2,'V',3.5)
 # Numbered coordinate-table targets at measured true-cut vertices.
 for n,(uv,bend,end) in enumerate(zip(((-5,0),(5,0),(8,7),(-10,7)),((375,88),(435,78),(458,129),(367,141)),((361,88),(450,78),(475,129),(353,141))),1):
  tip=A(map_uv(*uv))
  if mutation=='vertex_address' and n==3:tip=A(map_uv(-10,7))
  s.leader(tip,bend,end,str(n),3.5)
 # Local Ra on the actual inclined floor, leader from inside the gap.
 rt=A(map_uv(-5,7));s.rough(*rt,'3,2' if mutation=='local_Ra' else '1,6',rot=15)
 # Coordinate table: vertices of actual undercut profile in local plane.
 s.text(448,192,'Координаты вершин паза в сечении А-А, мм',3.5)
 cols=(326,366,423,480,555);ys=(198,211,224,237,250,263)
 for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
 rows=(('Точка','U±0,05','V±0,05','Примечание'),('1','-5','0','Устье'),('2','+5','0','Устье'),('3',w('vertex_3','+8','+9'),'7','Дно'),('4','-10','7','Дно'))
 for j,row in enumerate(rows):
  for i,t in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+8,t,3.5)
 # True longitudinal cut shows both closed ends; no apparent vertical depth label.
 top=330-2*(18+32*math.tan(ang))
 s.hd(85,117,344,330,top,w('slot_start','16±0,1','17±0,1'))
 s.hd(117,215,359,top,top,w('slot_length','49±0,1','50±0,1'))
 # Mounting holes are explicitly tabulated, axes from left/front envelope.
 s.text(332,274,'Крепёжные отверстия, мм',3.5)
 co=(270,291,325,360,397);yy=(279,292,305,318)
 for x in co:s.line((x,yy[0]),(x,yy[-1]),.22)
 for y in yy:s.line((co[0],y),(co[-1],y),.22)
 for j,row in enumerate((('Поз.','X±0,1','Y±0,1','⌀'),('1','12','12','⌀7'),('2','53',w('hole_y','68','69'),'⌀7'))):
  for i,t in enumerate(row):
   x=(co[i]+co[i+1])/2;y=yy[j]+8
   if i==3 and j:s.dtext(x,y,t,dev=('+0,2' if mutation=='hole_tol' else '+0,15',''))
   else:s.text(x,y,t,3.5)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value=w('general_wrong_value','Ra 6,3','Ra 3,2'),brackets=(565,586,17),main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1)
 for y,t in [(303,'1. Оси U, V: U вдоль наклона, V внутрь; начало'),(311,'    на наклонной поверхности при X=32 мм.'),(319,'2. Паз остановленный; профиль неизменен по Y.'),(327,'3. X и Y отверстий от левого и переднего торцов.'),(335,'    Отверстия сквозные, оси нормальны подошве.'),(343,'4. Кромки притупить до 0,2 мм.'),(351,'5. Учебное задание. Не для производства.')]:
  s.text(405,y,t,3.15,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0171.step',ROOT/'SPURV-0171.pdf')
