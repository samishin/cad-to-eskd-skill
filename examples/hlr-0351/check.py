from terminal_tick import audit_pdf
import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import views,make_model,validate_authority
from analytic_plan import expected_material,expected_volume,section_areas,local_coords,world
from section_geometry import closed_loops
from drawing import render
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4;V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<t
def area(lp):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(lp,lp[1:]+lp[:1])))/2
t=math.radians(35);u=(math.cos(t),math.sin(t));n=(-math.sin(t),math.cos(t));cc=(89/math.hypot(89,40),-40/math.hypot(89,40));nc=(cc[1],-cc[0]);dot=lambda x,y:sum(a*b for a,b in zip(x,y))
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1,'one actual valid body');need(Counter(f.geomType()for f in s.Faces())=={'PLANE':21,'CYLINDER':8,'CONE':1},'actual cylinders and cone')
 need(abs(s.Volume()-expected_volume())<1e-5,('independent exact nominal volume',s.Volume(),expected_volume()));bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(0,110,0,60,0,48)),'actual bbox')
 cy=[];co=[]
 for f in s.Faces():
  if f.geomType() not in('CYLINDER','CONE'):continue
  q=BRepAdaptor_Surface(f.wrapped);c=q.Cylinder()if f.geomType()=='CYLINDER'else q.Cone();row=(c.Radius()if f.geomType()=='CYLINDER'else c.SemiAngle(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),f.Center().toTuple());(cy if f.geomType()=='CYLINDER'else co).append(row)
 def distaxis(p,o,d):return (V(*p)-V(*o)).cross(V(*d)).Length
 cases=[(4.5,(99,7,0),(0,0,1),2*math.pi*4.5*12,(99,7,6)),(6,(10,47,0),(0,0,1),2*math.pi*6*4,(10,47,10)),(3.5,(10,47,0),(0,0,1),2*math.pi*3.5*8,(10,47,4)),(16,(33,17,32),(0,1,0),math.pi*16*10,(33,17,32+2*16/math.pi)),(9,(33,17,32),(0,1,0),2*math.pi*9*3,(33,13.5,32)),(6,(33,17,32),(0,1,0),2*math.pi*6*7,(33,18.5,32)),(12,(84,38,35),(*n,0),math.pi*12*8,(84,38,35+2*12/math.pi)),(5,(84,38,35),(*n,0),2*math.pi*5*7,world((84,38,35),35,0,.5,0))]
 for r,origin,axis,area0,ctr in cases:need(sum(abs(q[0]-r)<1e-8 and distaxis(origin,q[1],q[2])<1e-7 and abs(abs(dot(axis,q[2]))-1)<1e-8 and abs(q[3]-area0)<1e-6 and eq(q[4],ctr,1e-6)for q in cy)==1,('true local cylinder and world address',r,origin,axis))
 q=co[0];need(abs(abs(q[0])-math.pi/4)<1e-8 and distaxis((84,38,35),q[1],q[2])<1e-7 and abs(abs(dot((*n,0),q[2]))-1)<1e-8 and abs(q[3]-math.pi*11*math.sqrt(2))<1e-6,'true chamfer cone in P2 axis')
 counts=Counter()
 for x in np.arange(.43,111,3.3):
  for y in np.arange(.71,61,3.1):
   for z in (.43,5.23,9.43,11.63,13.13,18.53,26.33,30.73,34.13,39.73,45.23,47.73):
    p=(x,y,z);want=expected_material(p);got=s.isInside(V(*p),1e-8);need(want==got,('actual material/void witness',p,want));counts['material'if want else'void']+=1
 probes=0
 for center,yaw,th,stations in [((33,17,32),0,10,[(-4.8,9),(-2.2,9),(-1.8,6),(0,6),(4.8,6)]),((84,38,35),35,8,[(-3.8,5.8),(-3.2,5.2),(-2.8,5),(0,5),(3.8,5)])]:
  for nn0,r in stations:
   for a in range(0,360,15):
    aa=math.radians(a)
    for rr,want in [(r-.06,False),(r+.06,True)]:need(s.isInside(V(*world(center,yaw,rr*math.cos(aa),nn0,rr*math.sin(aa))),1e-7)==want,'actual local bore normal witness');probes+=1
 for p,want in [((60,30,10),False),((60,30,8),True),((53.8,30,10),True),((66.2,30,10),True),((10,47,10),False),((15.8,47,10),False),((15.8,47,7.8),True),((99,7,5),False),((103.7,7,5),True)]:need(s.isInside(V(*p),1e-7)==want,'actual mount and pocket locality');probes+=1
 gs=views(s);areas=[]
 for i,g in enumerate(gs[3:]):
  aa=sorted(area(lp)for lp in closed_loops(g['section']));need(len(aa)==(2,2,3)[i] and abs(sum(aa)-section_areas()[i])<.001,'actual independent section area and separated material islands');areas.append(aa)
 return s,gs,{'faces':30,'actual_cylinders':cy,'actual_cone':co,'analytic_volume_mm3':expected_volume(),'actual_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(counts),'actual_normal_address_witnesses':probes,'actual_sections':areas,'section_material_islands':[2,2,3],'actual_axis_angle_deg':35,'skew_axis_distance_mm':3}
def check_pdf(path,s,gs):
 audit_pdf(path,'0351')
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0351',name='Кронштейн измерительного упора',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0351')
  # This flat black drawing profile does not permit opaque nonblack overpaint (including local white masks).
  paths=p.get_drawings();need(all((r.get('fill') is None or r.get('fill')==(0.,0.,0.)) and (r.get('color') is None or r.get('color')==(0.,0.,0.)) for r in paths),'unsupported overpaint / masked physical ink')
  bins={};arrows=[]
  for dr in paths:
   w=(dr.get('width') or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in ((a,b),(b,a)):bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pts.extend((a,b))
   if dr['type']=='f' and pts:arrows.append(pts)
  def exact(q,r,w):
   xx,yy=round(q[0]*10),round(q[1]*10);return any(abs(v-w)<.004 and eq(q,a,.03) and eq(r,b,.03) for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in bins.get((xx+dx,yy+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=1):
   x,y=[round(v*U*4)for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<140
  def plus(q,d,t):return (q[0]+t*d[0],q[1]+t*d[1])
  def unit(v):l=math.hypot(*v);return(v[0]/l,v[1]/l)
  def arr(q,d,big=False):
   d=unit(d);h=5.5 if big else 2.7;b=plus(q,d,-h);n=(-d[1],d[0]);w=.85 if big else .55
   need(any(all(any(eq(a,v,.045)for v in row)for a in (q,plus(b,n,w),plus(b,n,-w)))for row in arrows),'physical directed arrow actual fill');need(black(plus(q,d,-.7)),'actual arrow ink')
  F=lambda q:(65+2*q[0],145-2*q[1]);T=lambda q:(65+2*q[0],335-2*q[1]);G=lambda q:(465+2*q[0],145-2*q[1]);A=lambda q:(355+2*q[0],320-2*q[1]);B=lambda q:(650+2*q[0],320-2*q[1]);C=lambda q:(112+2*q[0],505-2*q[1]);fns=(F,T,G,A,B,C)
  count=[];dense=0
  for fn,g in zip(fns,gs):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));nn0=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(nn0):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/nn0),0),'actual black contour raster');dense+=1
   count.append(n0)
  nn=dot((84,38),n);x0=650+2*(nn-4);x1=650+2*(nn+4);c1=dot((10,47),cc);c2=dot((99,7),cc);cx1=112+2*c1;cx2=112+2*c2;rt=math.sqrt(2);uc=dot((84,38),u)
  for q,r in [((38,121),(38,145)),((65,366),(285,366)),((38,215),(38,335)),((379,190),(399,190)),((x0,210),(x1,210)),((50,481),(50,489))]:need(exact(q,r,.30),'actual dimension span');d0=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d0[0],-d0[1]));arr(r,d0)
  need(exact((374,200),(394,200),.30),'actual short depth line');arr((379,200),(1,0));arr((385,200),(-1,0))
  for q,r in [((65,121),(36,121)),((65,145),(36,145)),((65,335),(65,368)),((285,335),(285,368)),((65,215),(36,215)),((65,335),(36,335)),((379,224),(379,188)),((399,224),(399,188)),((379,238),(379,198)),((385,238),(385,198)),((x0,226),(x0,208)),((x1,226),(x1,208)),((cx1-12,481),(48,481)),((cx1-12,489),(48,489))]:need(exact(q,r,.30),'actual extension from geometric feature')
  leaders=[(F((33-16/rt,32+16/rt)),(78,39),(42,39)),(G((uc+12/rt,35+12/rt)),(680,42),(726,42)),(T((17,17)),(88,276),(51,276)),(T((84+12*u[0],38+12*u[1])),(290,236),(323,236)),(T((10+6/rt,47+6/rt)),(102,200),(120,200)),(T((99+4.5/rt,7-4.5/rt)),(287,352),(312,352)),(T((60,50)),(176,197),(190,197)),(A((19,38)),(425,214),(463,214)),(A((13,41)),(368,209),(335,209)),(B((nn+1,40)),(660,198),(697,198)),(B((nn-3.5,40.5)),(593,191),(550,191)),(C((c1-3.5,5)),(cx1-25,465),(cx1-50,465)),(C((c1+6,10)),(cx1+24,452),(cx1+52,452)),(C((c2+4.5,6)),(cx2+25,460),(cx2+55,460))]
  for q,el,end in leaders:need(exact(q,el,.30)and exact(el,end,.30),'actual leader from addressed feature');arr(q,(q[0]-el[0],q[1]-el[1]))
  marks=[(q,(-1,0),(0,1))for q in((131,204),(131,343))]+[(T((84+n[0]*v,38+n[1]*v)),(-u[0],u[1]),(n[0],-n[1]))for v in(-51,32)]+[(plus(T((x,47+(x-10)*(-40/89))),(cc[0],-cc[1]),-3 if x==-2 else 0),(-nc[0],nc[1]),(cc[0],-cc[1]))for x in(-2,125)]
  for q,d0,u0 in marks:need(exact(plus(q,d0,-12),q,.30),'actual cut station and direction');arr(q,d0,True)
  q=(233-42*n[0],259+42*n[1]);d0=(n[0],-n[1]);need(exact(plus(q,d0,-13),q,.30),'actual normal auxiliary sight direction');arr(q,d0,True)
  # Physical angle arcs and directed dimension arrows on the actual E2 azimuth, not a projected ellipse.
  q=T((84,38));a0=(q[0]+25,q[1]);a1=(q[0]+25*u[0],q[1]-25*u[1]);need(exact(q,(q[0]+34,q[1]),.30)and exact(q,(q[0]+34*u[0],q[1]-34*u[1]),.30),'actual two angle rays');arr(a0,(0,1));arr(a1,(-u[1],-u[0]));need(any(abs((r.get('width')or 0)/U-.30)<.005 and any(it[0]=='c' and ((eq(tuple(v/U for v in it[1]),a0,.04)and eq(tuple(v/U for v in it[-1]),a1,.04))or(eq(tuple(v/U for v in it[-1]),a0,.04)and eq(tuple(v/U for v in it[1]),a1,.04)))for it in r['items'])for r in paths),'actual angular arc endpoints');need(black((q[0]+25*math.cos(t/2),q[1]-25*math.sin(t/2))),'actual angle arc ink')
  from centerlines import check_cross,center_segments
  axis_lines=0
  for q0,r0 in [(F((33,32)),23),(G((uc,35)),17),(T((10,47)),16),(T((99,7)),13)]:
   check_cross(p,q0);need(black(q0),'actual centre crossing ink')
   for a,b in [((q0[0]-r0,q0[1]),(q0[0]+r0,q0[1])),((q0[0],q0[1]-r0),(q0[0],q0[1]+r0))]:
    for q,r in center_segments(a,b,anchors=[q0]):need(exact(q,r,.30),'actual dash-dot centreline not solid');axis_lines+=1
  def dist(q,a,b):
   d0=(b[0]-a[0],b[1]-a[1]);tt=max(0,min(1,((q[0]-a[0])*d0[0]+(q[1]-a[1])*d0[1])/max(1e-20,sum(x*x for x in d0))));return math.dist(q,plus(a,d0,tt))
  hatches=[];rears=[];k1=dot((84,38),u);k2=dot((10,47),nc)
  for i,fn,g,xx in [(0,A,gs[3],range(1,60,2)),(1,B,gs[4],range(-62,50,2)),(2,C,gs[5],range(-24,100,2))]:
   sec=[(a,b)for row in g['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in g['full']['sharp']+g['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8];rr=[]
   for a,b in full:
    for tt in(.25,.5,.75):
     q=plus(a,(b[0]-a[0],b[1]-a[1]),tt)
     if min(dist(q,x,y)for x,y in sec)>.4:rr.append(fn(q))
   need(all(black(q)for q in rr),'actual rear-only visible ink');rears.append(len(rr));cnt=[0,0];ink=[0,0]
   for x in xx:
    for z in np.arange(.3,48,.85):
     X,Y=fn((x,z));Y=round((X+Y)/4)*4-X;z=(fn((0,0))[1]-Y)/2
     if not 0<z<48 or min(dist((x,z),a,b)for a,b in sec+full)<.5:continue
     p0=V(33,x,z)if i==0 else(V(k1*u[0]+x*n[0],k1*u[1]+x*n[1],z)if i==1 else V(k2*nc[0]+x*cc[0],k2*nc[1]+x*cc[1],z));j=int(s.isInside(p0,1e-7));cnt[j]+=1;ink[j]+=black((X,Y),0)
   ratio=[ink[j]/max(1,cnt[j])for j in(0,1)];need(cnt[1]>20 and ratio[1]>.95 and ratio[0]<.16,('actual material hatch and true void',cnt,ratio));hatches.append({'sample_counts':cnt,'ratios':ratio})
  tr=p.get_texttrace()
  def tx(t,xy,baseline=False):
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and eq(tuple(x/U for x in r['chars'][0][2])if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.25)];need(len(hs)==1,('addressed text',t,xy))
   for c in hs[0]['chars']:
    if chr(c[0]).isspace():continue
    x0,y0,x1,y1=[round(q*4)for q in c[3]];need((im[y0:y1+1,x0:x1+1]<140).sum()>2,'actual individual text glyph ink')
  targets=[('Г',(590,33.197)),('А-А',(415,176.197)),('Б-Б',(650,176.197)),('В-В',(180,388.197)),('12',(35.298,133.001)),('110',(175,363.499)),('60',(35.298,275)),('R16',(60,36.599)),('R12',(703,39.599)),('А',(145,195.197)),('А',(145,353.197)),('Б',(317,336.197)),('Б',(208,187.197)),('В',(51,247.197)),('В',(337,348.197)),('Г',(275,286.197)),('E1',(69.5,273.599)),('E2',(306.5,233.599)),('M1',(111,197.599)),('M2',(299.5,349.599)),('G1',(183,194.599)),('35°',(263.517,248.476)),('10',(389,187.499)),('3',(391,197.098)),('P1 ⌀12',(444,211.599)),('⌀18',(351.5,206.598)),('8',(615.895,207.499)),('P2 ⌀10',(678.5,195.598)),('1×45°',(571.5,188.599)),('M1 ⌀7',(54.206,462.599)),('⌀12',(129.707,449.599)),('4',(47.298,485)),('M2 ⌀9',(326.859,457.599))]
  for t0,xy in targets:tx(t0,xy)
  xs=[380,430,490,550,610];rows=[('Адрес','X, мм','Y, мм','Z, мм'),('E1','33','17','32'),('E2','84','38','35'),('M1','10','47','—'),('M2','99','7','—')]
  for j in range(6):need(exact((380,374+12*j),(610,374+12*j),.6 if j in(0,5)else .3),'actual table row')
  for x in xs:need(exact((x,374),(x,434),.6 if x in(380,610)else .3),'actual table column')
  for i,row in enumerate(rows):
   for j,t0 in enumerate(row):tx(t0,((xs[j]+xs[j+1])/2,381.099+12*i))
  for t0,y in [('Координаты центров от угла основания',365),('G1: X от 54 до 66; Y от 10 до 50 мм.',446),('Глубина G1 — 3 мм.',456)]:tx(t0,(380,y),True)
  for i,t0 in enumerate(['1. X вправо, Y вверх на виде сверху.','2. Z от нижнего торца основания.','3. Оси P1 и P2 раздельны по направлению','   и высоте; круглые входы.','4. Материал, Ra, допуски и технология','   не заданы. Резьба не предусмотрена.','5. Учебный лист. Не для производства.']):tx(t0,(652,450+9*i),True)
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_rear_only_witnesses':rears,'actual_hatch_witnesses':hatches,'actual_2_to_1_mappings':6,'actual_axis_segments':axis_lines,'actual_role_specific_cut_and_sight_arrows':7,'actual_addressed_text_count':len(targets)+30,'aux':aux}
def main():
 step=ROOT/'SPURV-0351.step';pdf=ROOT/'SPURV-0351.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light'in sys.argv:return
 neg={};same={}
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('E1_thickness','E2_thickness','E1_radius','E2_radius','E2_reflected_yaw','E2_parallel','E2_orthogonal','E2_shift','swap_bore_nominals','P1_blind','P1_counterbore_missing','P1_cbore_d','P1_cbore_depth','P2_height','P2_wrong_axis','P2_chamfer_missing','mount_swap','M2_unintended_cbore','G1_missing','G1_width','G1_depth'):
   f=td/'bad.step';print('BUILD',mode,flush=True);make_model(f,mode)
   if mode in('E2_reflected_yaw','E2_shift','mount_swap'):
    vv=cq.importers.importStep(str(f)).val().Volume();need(abs(vv-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=vv-s.Volume()
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('missing_rear_B','missing_rear_C','missing_hatch_A','missing_hatch_B','missing_hatch_C','reverse_А','reverse_Б','reverse_В','reverse_Г','wrong_scale_B','wrong_caption','wrong_thickness','wrong_length','wrong_width','wrong_R1','wrong_R2','swap_ears','swap_mount','wrong_angle','wrong_E1_t','wrong_P1_depth','swap_diameters','wrong_P1_cbore','wrong_E2_t','wrong_chamfer','wrong_M1_d','wrong_M1_cb','wrong_M1_depth','wrong_M2_d','wrong_table','wrong_G1_depth','wrong_note','solid_axis'):
   f=td/'bad.pdf';print('PDF',mode,flush=True);render(step,f,mode)
   try:check_pdf(f,s,gs)
   except(AssertionError,ValueError)as e:neg['pdf_'+mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(100,120,105,122)),('masked_arrow',(255,291,260,295)),('masked_table',(456,403,464,408)),('masked_angle',(261,246,267,251)),('masked_hatch',(390,304,395,307))]:
   f=td/(mode+'.pdf');print('MASK',mode,flush=True)
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(x*U for x in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual target mask removes ink');doc.save(f)
   try:check_pdf(f,s,gs)
   except(AssertionError,ValueError)as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in('authority_yaw','authority_material','authority_release','authority_depth'):
   data=json.loads((ROOT/'requirements.json').read_text());a=data['authority']
   if mode=='authority_yaw':a['features'][3]['local_horizontal_azimuth_deg']=30
   if mode=='authority_depth':a['features'][2]['counterbore_depth_mm']=4
   if mode=='authority_material':a['material']='fabricated'
   if mode=='authority_release':data['manufacturing_release_allowed']=True
   r=td/'bad.json';r.write_text(json.dumps(data));f=td/'blocked.pdf'
   try:render(step,f,authority_path=r)
   except ValueError as e:need(not f.exists(),'invalid raw must not output');neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0351','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
