import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return (110+2*p[0],128-2*p[1])
def L(p):return (483+2*p[0],128-2*p[1])
def B(p):return (110+4*p[0],280-4*p[1])
def A(p):return (280+4*p[0],280-4*p[1])
def D(p):return (410+5*(p[0]-44),270-5*(p[1]-10))
def outlines(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,fn):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for l in loops:
  p=[fn(q) for q in l];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for l in loops:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0132 (условная геометрия)','volume_ref':'STEP, мм³, без витков','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 so=cq.importers.importStep(str(step)).val();f,l,b,a=views(so);s=S(pdf);s.c.setTitle('СПУРВ.0132 - Винт ручной подачи')
 w=lambda key,v,m:m if mutation==key else v
 s.rect(20,5,589,415,.6);outlines(s,f,F);outlines(s,l,L);outlines(s,b,B);hatching(s,a,A)
 # conventional full-profile intervals, with different runout starts and ends.
 for i,(z0,z1,r,d3,ra,rb) in enumerate([(49.5,89,12,9.25,None,94),(98,137,9,6.75,94,142)]):
  if mutation=='thread_bound' and i==0:z1=90
  for sign in (-1,1):
   s.line(F((z0,sign*d3)),F((z1,sign*d3)),w('root_width',.22,.6))
   if ra is not None:s.line(F((ra,sign*r)),F((z0,sign*d3)),.22)
   if mutation!='omit_runout' or i!=1:s.line(F((z1,sign*d3)),F((rb,sign*r)),.22)
  for z in (z0,z1):s.line(F((z,r)),F((z,-r)),.6)
 # end view enlargement, profile arcs; projection from right.
 for r in (9.25,6.75):s.arc(110,280,4*r,15,w('end_arc',270,360),.22)
 s.center((48,280),(172,280),anchors=[(110,280)]);s.center((110,218),(110,342),anchors=[(110,280)])
 # Longitudinal centreline: ГОСТ 2.307-2011 §5.31. Keep original
 # stroke phase; trim only the six measured vertical dimension label zones.
 # Explicit physical sheet coordinates include both journal deviations.
 from centerlines import center_segments
 gaps=[(149.31,157.15),(174.65,179.95),(188.65,193.95),
       (234.65,239.95),(342.65,347.95),(399.65,404.95)]
 if mutation and mutation.startswith('axis_restore_'):
  gaps.pop(int(mutation.rsplit('_',1)[1]))
 if mutation=='axis_excess':gaps.append((250,258))
 for a0,b0 in center_segments((100,128),(420,128)):
  pieces=[(a0[0],b0[0])]
  for lo,hi in gaps:
   pieces=[part for a,b in pieces for part in
           ((a,min(b,lo)),(max(a,hi),b)) if part[1]-part[0]>1e-6]
  for a,b in pieces:s.line((a,128),(b,128),.2)
 s.center((449,128),(517,128),anchors=[(483,128)]);s.center((483,94),(483,162),anchors=[(483,128)])
 s.center((248,280),(312,280),anchors=[(280,280)]);s.center((280,248),(280,312),anchors=[(280,280)])
 # Main lengths, no closed chain: last tip length derived; total controls.
 s.hd(110,410,193,140,140,w('overall','150±0,2','151±0,2'))
 s.hd(110,142,175,140,140,w('square_len','16±0,1','17±0,1'))
 s.hd(142,174,175,144,144,w('journal_len','16±0,1','17±0,1'))
 s.hd(174,186,175,156,156,w('collar_len','6±0,1','7±0,1'),short=True)
 s.hd(186,202,191,156,145,w('relief_len','8±0,1','7±0,1'),short=True)
 # Actual absolute right shoulders from left datum: avoid redundant chained dimensions.
 s.hd(209,298,175,152,152,w('first_env','44,5*','45*'))
 s.hd(298,394,175,152,146,w('second_env','48*','49*'))
 s.leader(F((143.5,7.5)),(397,160),(445,160),w('tip_chamfer','3±0,1×45°','2±0,1×45°'))
 s.vd(157,112,144,156,156,w('journal','⌀16','⌀17'),dev=('+0,02','-0,03' if mutation!='journal_lower' else '-0,04'))
 s.rough(146,112,w('journal_ra','1,6','3,2'))
 s.vd(180,100,156,180,180,w('collar','⌀28±0,1','⌀29±0,1'))
 s.vd(405,116,140,405,405,w('tip','⌀12±0,1','⌀13±0,1'))
 # thread designations on actual outer diameter, not root.
 s.vd(240,104,152,240,240,w('thread1','Tr 24×5 LH','Tr 24×5'))
 s.vd(348,110,146,348,348,w('thread2','Tr 18×4 LH','Tr 18×5 LH'))
 s.hd(209,288,66,104,104,w('full1','39,5±0,2','44±0,2'))
 s.hd(306,384,66,110,110,w('full2','39±0,2','40±0,2'))
 s.hd(288,298,51,104,104,w('runout1','5±0,1','6±0,1'),short=True)
 s.hd(298,306,81,110,110,w('runout2_start','4±0,1','5±0,1'),short=True)
 s.hd(384,394,51,110,110,w('runout2_end','5±0,1','4±0,1'),short=True)
 # cut trace for square cross section.
 for y in (105,151):
  s.line((126,y-3),(126,y+3),.65);s.line((117,y),(126,y),.22);s.arrow(126,y,1,0);s.text(111,y+7,'А',w('small_label',7,4))
 s.hd(256,304,323,304,304,w('square','□12±0,1','□13±0,1'))
 s.text(280,239,'А-А (4:1)',7)
 # reference direction for right end view B
 s.line((430,116),(420,116),.22);s.arrow(420,116,-1,0);s.text(440,118,'Б',7);s.text(110,212,'Б (4:1)',7)
 # actual source marked on front; enlarged local contour cropped from HLR.
 s.circle(198,108,15.6,.22);s.line((209.03,96.97),(217,88),.22);s.text(222,88,'В',7)
 s.text(410,219,'В (5:1)',7)
 s.c.saveState();p=s.c.beginPath();p.circle(*s.p(410,270),39*U);s.c.clipPath(p,stroke=0,fill=0);outlines(s,f,D);s.c.restoreState()
 s.circle(410,270,39,.22)
 s.vd(194,111,145,194,194,w('relief','⌀17±0,1','⌀18±0,1'))
 # detail only shows upper side: diameter dimension on main instead; local relief width already indicated.
 s.rough(*D((42,8.5)),w('relief_ra','3,2','6,3'))
 s.leader(D((40-math.sqrt(2),10.5-math.sqrt(2))),(386,240),(349,240),w('relief_R','R2±0,1','R3±0,1'))
 tx=46-math.tan(math.pi/8);s.leader(D((tx+math.sin(math.pi/8),9.5-math.cos(math.pi/8))),(433,296),(470,296),w('relief_R1','R1±0,1','R1,5±0,1'))
 s.leader(D((48,10.5)),(443,245),(480,245),w('relief_angle','45°±1°','40°±1°'))
 # A generic finish in the top-right applies to unmarked thread profiles too.
 # Their Ra is unconfirmed: keep 6,3 as a provisional source value only;
 # don't silently turn it into a thread requirement or new local addresses.
 if mutation=='unapproved_general_ra':
  s.rough(536,21,'6,3');s.text(561,17,'(',4);s.text(581,17,')',4);s.line((566,14),(569,19),.22);s.line((569,19),(576,8),.22)
 if mutation=='unapproved_thread_ra':s.rough(240,104,'6,3')
 for y,t in [(316,'1. Tr 24×5 LH и Tr 18×4 LH, однозаходные.'),(321,'2. Полный профиль и сбеги — по размерам.'),(326,'3. Поля допуска резьб, Ra профиля и длины'),(331,'    свинчивания не подтверждены.'),(336,'4. Ra 6,3 из задания — предварительно для'),(341,'    прочих гладких поверхностей; адреса согласовать.'),(346,'5. Неуказанные ±0,2 мм, углы ±1°.'),(351,'6. Масса по условной модели без витков.'),(356,'7. Учебная модель. Не для производства.')]:
  s.text(405,y,w('note' if y==331 else 'zz',t,'    свинчивания подтверждены.'),3.1,False)
 s.text(222,202,'* Размеры для справок.',3.1,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display'])
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0132.step',ROOT/'SPURV-0132.pdf')
