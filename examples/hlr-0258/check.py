from geometry import ROOT,R,V,sha,make_model,views
from drawing import render,U
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from scipy.integrate import quad
import cadquery as cq, math,fitz,json,tempfile,numpy as np,sys
REQHASH='d455f61e8502cb70456f0c8570f0791f982aaa7158f6ede70b9971059c86d2fb'
def need(b,msg):
 if not b:raise AssertionError(msg)
def eq(a,b,t=.00003):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def material(x,y,z):
 r=math.hypot(x,y)
 if not 0<z<80:return False
 if z<16:
  return -14<x<12 and r<16 and not (z<10 and r<6) and not (y*y+(z-7)**2<6.25)
 if z<46:return r<9
 if z<48:return r<7
 if z<79:return r<8
 return r<8-(z-79)
def check_model(path):
 need(sha(ROOT/'requirements.json')==REQHASH,'authority');ss=cq.importers.importStep(str(path)).vals();need(len(ss)==1,'one root');s=ss[0];need(s.isValid() and len(s.Solids())==1 and len(s.Faces())==17,'one solid 17 faces')
 cap=lambda d:256*math.acos(d/16)-d*math.sqrt(256-d*d)
 over=quad(lambda y:4*math.sqrt(6.25-y*y)*math.sqrt(36-y*y),-2.5,2.5,epsabs=1e-9)[0]
 vol=(math.pi*256-cap(12)-cap(14))*16-math.pi*36*10-math.pi*6.25*26+over+math.pi*81*30+math.pi*49*2+math.pi*64*31+math.pi*(64+56+49)/3
 props=GProp_GProps();er=BRepGProp.VolumePropertiesGK_s(s.wrapped,props,1e-10,True,False,False,False,False);need(abs(vol-props.Mass())<2e-6 and er<1e-7,'adaptive independent volume')
 cyl=[];plane=[];cones=[]
 for f in s.Faces():
  a=BRepAdaptor_Surface(f.wrapped);bb=f.BoundingBox();b=(bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax)
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();cyl.append((c.Radius(),*c.Axis().Direction().Coord(),*c.Location().Coord(),*b))
  elif f.geomType()=='CONE':
   c=a.Cone();cones.append((abs(c.SemiAngle()),*c.Axis().Direction().Coord(),bb.zmin,bb.zmax,bb.xmax))
  else:
   need(f.geomType()=='PLANE','actual analytic faces');plane.append(b)
 v1=math.sqrt(256-14**2);v2=math.sqrt(256-12**2);w=math.sqrt(36-2.5**2)
 exp=[(8,0,0,1,0,0,48,-8,8,-8,8,48,79),(7,0,0,1,0,0,46,-7,7,-7,7,46,48),(9,0,0,1,0,0,16,-9,9,-9,9,16,46),(16,0,0,1,0,0,0,-14,12,-16,-v1,0,16),(16,0,0,1,0,0,0,-14,12,v1,16,0,16),(2.5,1,0,0,-20,0,7,-14,-w,-2.5,2.5,4.5,9.5),(2.5,1,0,0,-20,0,7,w,12,-2.5,2.5,4.5,9.5),(6,0,0,1,0,0,-1,-6,6,-6,6,0,10)]
 need(len(cyl)==8 and all(any(eq(a,b) for a in cyl) for b in exp),'actual cylinder and cross-hole addresses')
 need(len(cones)==1 and eq(cones[0],(math.pi/4,0,0,-1,79,80,8)),'true tip chamfer')
 expplane=[(-8,8,-8,8,48,48),(-7,7,-7,7,80,80),(-9,9,-9,9,46,46),(-14,12,-16,16,16,16),(-14,-14,-v1,v1,0,16),(12,12,-v2,v2,0,16),(-14,12,-16,16,0,0),(-6,6,-6,6,10,10)]
 need(len(plane)==8 and all(any(eq(a,b) for a in plane) for b in expplane),'planar flats and shoulder addresses')
 probes=[]
 for z in (.2,3,4.3,4.7,7,9.3,9.7,10.2,15.8,16.2,30,45.8,46.2,47.8,48.2,70,78.8,79.2,79.7):
  for a in range(0,360,15):
   for r in (3.1,5.9,6.1,6.9,7.1,7.9,8.1,8.9,9.1,11.9,12.1,13.9,14.1,15.8,16.2):
    a0=math.radians(a+.17);q=(r*math.cos(a0),r*math.sin(a0),z)
    if abs(q[1]*q[1]+(z-7)**2-6.25)>1e-5:probes.append(q)
 need(all(s.isInside(V(*q),1e-6)==material(*q) for q in probes),'actual addressed material/void')
 links=[(x,0,7) for x in np.linspace(-13.9,11.9,83)]
 need(all(not s.isInside(V(*q),1e-6) for q in links),'continuous cross hole through head and socket')
 return s,{'faces':17,'analytic_volume_mm3':vol,'adaptive_imported_volume_mm3':props.Mass(),'default_volume_mm3':s.Volume(),'actual_cylinder_addresses':8,'actual_plane_addresses':8,'material_void_probes':len(probes),'connected_path_witnesses':len(links)}
def check_pdf(path,s,gs):
 d=fitz.open(path);p=d[0];need(len(d)==1 and not p.rotation,'one page');verify_form1(p,page_format='А1',designation='СПУРВ.0258',name='Винт удерживающий с отверстием',scale='2:1',material='',revision='02',blank_organization=True)
 aux=check_aux(p,'СПУРВ.0258');lines=[];arrows=[];curves=[]
 for dr in p.get_drawings():
  width=(dr.get('width') or 0)/U;pts=[]
  for it in dr['items']:
   if it[0]=='l':
    a,b=(tuple(v/U for v in x) for x in it[1:]);lines.append((a,b,width));pts.extend((a,b))
   elif it[0]=='c':curves.append((tuple(tuple(v/U for v in x) for x in it[1:]),width))
  if dr['type']=='f' and pts:arrows.append(pts)
 bins={}
 for a,b,w in lines:
  for x,y in ((a,b),(b,a)):bins.setdefault((round(x[0]*10),round(x[1]*10)),[]).append((x,y,w))
 def exact(a,b,w):
  xx,yy=round(a[0]*10),round(a[1]*10)
  return any(abs(width-w)<.004 and eq(a,x,.03) and eq(b,y,.03) for dx in (-1,0,1) for dy in (-1,0,1) for x,y,width in bins.get((xx+dx,yy+dy),[]))
 def arr(t,d):
  need(any(any(eq(t,q,.03) for q in pts) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in pts) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in pts) for pts in arrows),('arrow direction',t,d))
 def leader(t,e,end):
  need(exact(t,e,.30) and exact(e,end,.30),'leader anchor');m=math.dist(t,e);arr(t,((t[0]-e[0])/m,(t[1]-e[1])/m))
 pix=p.get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY);im=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
 def black(q,r=2):
  x,y=(round(v*U*5) for v in q);return im[y-r:y+r+1,x-r:x+r+1].min()<90
 F=lambda q:(225+2*q[0],340-2*q[1]);D=lambda q:(100+2*q[0],340-2*q[1]);T=lambda q:(225+2*q[0],420-2*q[1]);B=lambda q:(225+2*q[0],90-2*q[1]);A=lambda q:(470+2*q[0],340-2*q[1])
 f,d,t,b,a=gs;counts=[];suppressed=0
 for fn,g in ((F,f),(D,d),(T,t),(B,b),(A,a['full'])):
  n=0
  for row in g['sharp']+g['silhouette']:
   sup=fn is T and len(row)>10 and all(abs(math.hypot(*p)-7)<.0001 for p in row)
   for x,y in zip(row,row[1:]):
    if math.dist(x,y)<1e-8:continue
    q,r=fn(x),fn(y)
    if sup:
     need(not exact(q,r,.6),'ordinary chamfer rim shall be suppressed in thread end');suppressed+=1;continue
    need(exact(q,r,.6),('native contour',q,r));need(black(((q[0]+r[0])/2,(q[1]+r[1])/2)),('visible native contour',q,r));n+=1
  counts.append(n)
 need(suppressed>100,'actual CAD chamfer rim identity')
 for fn in (F,D,A):
  for x in (-7.4,7.4):need(exact(fn((x,48)),fn((x,79.6)),.30),'symbolic longitudinal minor line')
  need(exact(fn((-8,48)),fn((8,48)),.60),'actual boundary of full thread convention')
 arc=[c for c,w in curves if abs(w-.30)<.004 and all(abs(math.dist(c[i],(225,420))-14.8)<.03 for i in (0,-1))]
 need(len(arc)==3,'symbolic 3/4 thin end arc')
 for ang in range(47,315,4):
  a0=math.radians(ang);need(black((225+14.8*math.cos(a0),420-14.8*math.sin(a0))),'visible thread arc')
 for ang in (-25,-15,15,25):
  a0=math.radians(ang);need(not black((225+14.8*math.cos(a0),420-14.8*math.sin(a0)),1),'actual missing quarter, not full minor circle')
 for x in (179,271):
  need(exact((x-4,420),(x+4,420),.8) and exact((x,432),(x,420),.30),'section stroke');arr((x,420),(0,-1))
 spans=[((45,180),(45,340)),((283,308),(283,340)),((300,248),(300,340)),((317,244),(317,340)),((207,280),(243,280)),((209,165),(241,165)),((197,28),(225,28)),((225,28),(249,28)),((145,326),(145,340)),((458,365),(482,365)),((522,320),(522,340))]
 for q,r in spans:
  need(exact(q,r,.30),'dimension span');m=math.dist(q,r);v=((q[0]-r[0])/m,(q[1]-r[1])/m);arr(q,v);arr(r,(-v[0],-v[1]))
 for q,r in [((86,180),(43,180)),((68,340),(43,340)),((249,308),(285,308)),((249,340),(285,340)),((243,248),(302,248)),((249,340),(302,340)),((241,244),(319,244)),((249,340),(319,340)),((209,182),(209,163)),((241,182),(241,163)),((197,90-2*math.sqrt(256-196)),(197,26)),((249,90-2*math.sqrt(256-144)),(249,26)),((225,53),(225,26)),((100,326),(147,326)),((132,340),(147,340)),((458,340),(458,367)),((482,340),(482,367)),((482,320),(524,320)),((482,340),(524,340))]:need(exact(q,r,.30),('actual extension origins',q,r))
 traces=p.get_texttrace()
 def traced(tx,xy,baseline=False):
  hits=[r for r in traces if ''.join(chr(c[0]) for c in r['chars'])==tx and eq(tuple(x/U for x in r['chars'][0][2]) if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in [0,1]),xy,.3)]
  need(len(hits)==1,('addressed text',tx,xy));return hits[0]
 targets=[('А-А',(470,153.197)),('А',(179,437.197)),('А',(271,437.197)),('80',(42.298,260)),('16',(280.298,324)),('46',(297.298,294)),('48',(314.298,292)),('⌀18',(225,277.499)),('⌀14',(161,225.599)),('M16×1,5-6g',(225,162.499)),('14',(211,25.499)),('12',(237,25.499)),('R16',(265.366,130.825)),('7',(142.298,333)),('⌀5',(152.5,301.599)),('⌀12',(470,362.499)),('10',(519.299,330.001)),('1×45°',(531.5,167.598))]
 for tx,xy in targets:traced(tx,xy)
 e=(225+46*math.cos(math.radians(-70)),90-46*math.sin(math.radians(-70)))
 for t0,e0,end in [(F((-7,47)),(175,228),(147,228)),(B((16*math.cos(math.radians(-70)),16*math.sin(math.radians(-70)))),e,(290,e[1])),(D((2.5/math.sqrt(2),7+2.5/math.sqrt(2))),(135,304),(170,304)),(A((7.5,79.5)),(510,170),(553,170))]:leader(t0,e0,end)
 for tip,el,val in [(B((-14,0)),(172,128),'3,2'),(F((-9,35)),(172,258),'1,6'),(A((-6,3)),(395,310),'3,2'),(D((-2.5,7)),(53,300),'1,6')]:
  need(exact(tip,el,.30),'Ra address');m=math.dist(tip,el);arr(tip,((tip[0]-el[0])/m,(tip[1]-el[1])/m));x,y=el;traced('Ra '+val,(x+5,y-2.7),True)
  for q,r in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:need(exact(q,r,.30),'physical Ra mark')
 hc=vc=0
 for x in (-11,-8,-4,4,8,10,7.65,-7.65):
  for z in (2,12,20,35,50,60,70):
   xx,yy=A((x,z));yy=4*round((xx+yy)/4)-xx;zz=(340-yy)/2
   if material(x,0,zz) and all(material(x+dx,0,zz+dz) for dx,dz in ((.1,0),(-.1,0),(0,.1),(0,-.1))):
    need(black((xx,yy)),('material hatch',x,z));hc+=1
 for x,z in [(-4,3),(4,3),(-10,7),(10,7),(-1,7),(1,7)]:
  xx,yy=A((x,z));yy=4*round((xx+yy)/4)-xx;need(not black((xx,yy),1),'void hatch stop');vc+=1
 need(hc>20,'hatch witnesses')
 notes=['1. Резьба изображена условно; гладкая модель','    задаёт только наружный номинал.','2. Длина резьбы по номиналу 32 мм*.','3. * Размер для справок.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал, технология не заданы. Не для производства.']
 for i,tx in enumerate(notes):
  r=traced(tx,(652,466+8*i),True);need(r['bbox'][2]/U<836 and r['bbox'][3]/U<534,'TT above Form1')
 return {'native_vector_segments':counts,'raster_native_segments':sum(counts),'ordinary_chamfer_segments_suppressed':suppressed,'true_symbolic_minor_arc_cubics':len(arc),'symbolic_paper_gap_mm':1.2,'hatch_witnesses':hc,'void_witnesses':vc,'addressed_Ra':4,'dimension_and_section_text_count':len(targets),'auxiliary':aux}
def main():
 from glyph_audit import review_layer_pair
 step=ROOT/'SPURV-0258.step';pdf=ROOT/'SPURV-0258.pdf';solid,m=check_model(step);gs=views(solid);p=check_pdf(pdf,solid,gs)
 glyph=review_layer_pair(pdf,pdf);need(not glyph['overlap_cases'],'physical glyph overlaps')
 if '--light' in sys.argv:print(m,p,glyph);return
 ms=['head_d','head_h','flat_swap','flat_left','flat_right','shank_d','relief_end','relief_d','length','major_d','chamfer','no_chamfer','socket_missing','socket_depth','socket_offset','socket_d','cross_missing','cross_y','cross_z','cross_d','cross_axis_wrong','cross_blind']
 pm=['old_width','no_hatch','show_chamfer_circle','missing_symbol','minor_wrong','full_thread_arc','reverse_section','missing_section','wrong_length','wrong_head_height','wrong_z46','wrong_z48','wrong_shank','wrong_relief','wrong_thread','wrong_flat_left','wrong_flat_right','wrong_head_radius','wrong_cross_station','wrong_cross_d','wrong_socket_d','wrong_socket_depth','wrong_chamfer','wrong_flat_ra','wrong_shank_ra','wrong_socket_ra','wrong_cross_ra','wrong_thread_note']
 neg={}
 with tempfile.TemporaryDirectory() as tmp:
  tmp=__import__('pathlib').Path(tmp)
  for mode in ms:
   f=tmp/'bad.step';make_model(f,mode)
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  for mode in pm:
   f=tmp/'bad.pdf';render(step,f,mode)
   try:check_pdf(f,solid,gs)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_aux_label',(9,325,12.9,345)),('masked_aux_divider',(12.7,365,13.3,390))]:
   f=tmp/'masked.pdf';doc=fitz.open(pdf);doc[0].draw_rect(fitz.Rect(*(x*U for x in bb)),fill=(1,1,1),color=None,overlay=True);doc.save(f);doc.close()
   try:check_pdf(f,solid,gs)
   except (AssertionError,ValueError) as e:neg[mode]=str(e)
   else:raise AssertionError('accepted '+mode)
  f=tmp/'repeat.pdf';render(step,f);need(sha(pdf)==sha(f),'exact PDF repeat')
 report={'status':'passed','model':m,'pdf':p,'glyph':glyph,'negative_count':len(neg),'negatives':neg,'pdf_replay_exact':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'requirements_sha256':REQHASH,'manufacturing_release_allowed':False,'reconstruction_scope':'new revision 02, not old byte recovery'}
 (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS',len(neg),report['pdf_sha256'])
if __name__=='__main__':main()
