"""One A2 drawing with actual opposite HLR views and two axial pocket cuts."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
NAME='Корпус с боковыми карманами'
def F(p):return(60+2*p[0],170-2*p[1])
def Rv(p):return(535+2*p[0],170-2*p[1])
def T(p):return(60+2*p[0],330-2*p[1])
def A(p):return(310+2*p[0],290-2*p[1])
def B(p):return(460+2*p[0],290-2*p[1])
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
 return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0181','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def hax(s,x,y,t,direction):
 s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-5 if t=='А' else x+14,y-4 if y<300 else y+10,t,7)
def rough_lead(s,tip,bend,end,value):
 s.leader(tip,bend,end,'',arrow=True);s.rough(*end,value)
def render(step,pdf,mutation=None):
 solid=cq.importers.importStep(str(step)).val();f,r,t,a,b=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0181 - '+NAME)
 w=lambda key,v,alt:alt if key==mutation else v
 s.rect(20,5,589,415,.6)
 outline(s,f,F);outline(s,r,Rv);outline(s,t,T);outline(s,a['full'],A);cut(s,a,A,mutation=='hatch_A');outline(s,b['full'],B);cut(s,b,B,mutation=='hatch_B')
 # Main body dimensions and physical ramp-angle arc.
 ang=math.pi/12;c=math.cos(ang);q=math.sin(ang);p0=F((100,38-36*math.tan(ang)));x0,y0=p0
 s.hd(60,260,52,94,y0,w('body_x','100±0,1','101±0,1'));s.hd(60,188,73,94,94,w('ramp_start','64±0,1','65±0,1'))
 s.vd(35,94,170,60,60,w('height','38±0,1','39±0,1'))
 s.line(p0,(x0+29,y0),.22);s.line(p0,(x0+29*c,y0+29*q),.22)
 s.arc(x0,y0,23,0,15 if mutation=='angle_arc' else -15,.22)
 s.arrow(x0+23,y0,0,-1);s.arrow(x0+23*c,y0+23*q,-q,c);s.dtext(x0+31,y0+18,w('ramp_angle','15°±0,2°','16°±0,2°'))
 # Rounded-pocket identities, actual corners on their own faces.
 ftip=F((14-4/math.sqrt(2),18+4/math.sqrt(2)));rtip=Rv((-(53+3/math.sqrt(2)),29+3/math.sqrt(2)))
 s.leader(ftip,(65,115),(49,115),w('front_id','К1','К2'))
 s.leader(rtip,(405,94),(387,94),'К2')
 for fn,x,z,d,idx,bend,end in [(F,30,14,8,3,(154,119),(174,119)),(Rv,-38,26,6,4,(486,99),(506,99))]:
  cx,cy=fn((x,z));s.center((cx-d-4,cy),(cx+d+4,cy),anchors=[(cx,cy)]);s.center((cx,cy-d-4),(cx,cy+d+4),anchors=[(cx,cy)])
  tip=(cx+d/math.sqrt(2),cy-d/math.sqrt(2));s.leader(tip,bend,end,'4' if idx==3 and mutation=='blind_address' else str(idx))
 # Top view and section trace directions, rear-view pointer.
 s.vd(35,210,330,60,60,w('body_y','60±0,1','61±0,1'))
 for i,(x,y,d) in enumerate(((12,40,8),(83,20,10)),1):
  cx,cy=T((x,y));s.center((cx-d-4,cy),(cx+d+4,cy),anchors=[(cx,cy)]);s.center((cx,cy-d-4),(cx,cy+d+4),anchors=[(cx,cy)])
  bend=(98,230) if i==1 else (246,269);end=(113,230) if i==1 else (263,269)
  s.leader((cx+d/math.sqrt(2),cy-d/math.sqrt(2)),bend,end,str(i))
 for x,label in ((120,'А'),(136,'Б')):
  for y in (203,334):hax(s,x,y,label,1 if mutation=='cut_direction' else -1)
 # Rear view is projected from direction marked В on top.
 s.line((246,190),(246,203),.22);s.arrow(246,203,0,1);s.text(255,195,'В',7)
 s.text(435,83,'В',7)
 s.text(370,202,'А-А',4 if mutation=='small_label' else 7);s.text(520,202,'Б-Б',7)
 # Side pocket floor roughness on actual planes, outside material.
 rough_lead(s,A((12,20)),(302,246),(279,246),'3,2' if mutation=='front_Ra' else '1,6')
 rough_lead(s,B((49,30.5)),(584,207),(545,207),'3,2')
 # Independent pocket table: coordinates from left and lower planes in common XZ.
 s.text(414,29,'Боковые карманы, размеры от левого торца и подошвы, мм',3.3)
 cols=(310,336,366,396,427,458,488,518);ys=(34,46,58,70)
 for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
 rows=(('Карман','X±0,1','Z±0,1','L±0,1','H±0,1','R±0,1','Гл.±0,1'),('К1','10','6','40','16','4','12'),('К2','20',w('rear_level','20','21'),'36','12','3',w('rear_depth','11','12')))
 for j,row in enumerate(rows):
  for i,t in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+8,t,3.3)
 # Addressed hole table: 1/2 X,Y and 3/4 X,Z; depth from corresponding face.
 s.text(146,353,'Отверстия, координаты от базовых торцов, мм',3.4)
 co=(27,47,83,125,166,205,268);yy=(357,368,379,390,401,412)
 for x in co:s.line((x,yy[0]),(x,yy[-1]),.22)
 for y in yy:s.line((co[0],y),(co[-1],y),.22)
 rows=(('Поз.','X±0,1','Y/Z±0,1','⌀','Гл.±0,1','Поверхность'),('1','12','40','⌀8','—','Верх'),('2','83','20','⌀10','—','Скос'),('3','30','14','⌀8','7','К1'),('4','38',w('hole4_z','26','27'),'⌀6','6','К2'))
 for j,row in enumerate(rows):
  for i,t in enumerate(row):
   x=(co[i]+co[i+1])/2;y=yy[j]+7
   if i==3 and j:s.dtext(x,y,t,dev=('+0,2' if mutation=='hole_tolerance' and j==3 else '+0,1',''))
   else:s.text(x,y,t,3.3)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value=w('general_wrong_value','Ra 6,3','Ra 3,2'),brackets=(565,586,17),main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1)
 for yy,txt in [(301,'1. К1 от переднего, К2 от заднего торца.'),(309,'    По 4 радиуса в каждом кармане; глубины по Y.'),(317,'2. Отв. 1, 2 сквозные, X и Y от левого и переднего торцов.'),(325,'    Оси нормальны подошве. Отв. 3, 4 по Y, дно плоское;'),(333,'    X, Z от левого торца и подошвы, глубины от дна К1, К2.'),(341,'3. Кромки притупить до 0,2 мм.'),(349,'4. Учебное задание. Не для производства.')]:
  s.text(405,yy,txt,3.15,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0181.step',ROOT/'SPURV-0181.pdf')
