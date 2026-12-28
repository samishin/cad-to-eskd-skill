import math,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np,fitz,cadquery as cq
from collections import Counter
from OCP.BRepAdaptor import BRepAdaptor_Surface
from geometry import views,make_model,validate_authority
from analytic_plan import expected_outer,expected_inner,independent_volume,halfsection_area,contains
from section_geometry import closed_loops
from drawing import render
from auxiliary_check import check_aux
from paper_form1_layout import verify_form1
from glyph_audit import review_layer_pair
ROOT=Path(__file__).parent;U=72/25.4;V=cq.Vector
sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def eq(a,b,t=.00001):return len(a)==len(b) and max(abs(x-y)for x,y in zip(a,b))<t
def area(lp):return abs(sum(a[0]*b[1]-b[0]*a[1]for a,b in zip(lp,lp[1:]+lp[:1])))/2
def check_model(path):
 validate_authority();s=cq.importers.importStep(str(path)).val();need(s.isValid() and len(s.Solids())==1,'one actual valid body')
 need(Counter(f.geomType()for f in s.Faces())=={'CYLINDER':10,'CONE':2,'PLANE':10},'actual cylinders cones and planar annular surfaces')
 need(abs(s.Volume()-independent_volume())<1e-5,('independent exact nominal volume',s.Volume(),independent_volume()))
 bb=s.BoundingBox();need(eq((bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax),(-36,36,-36,36,0,64)),'actual bounding limits')
 cyl=[];cones=[];planes=[]
 for f in s.Faces():
  b=f.BoundingBox();q=BRepAdaptor_Surface(f.wrapped)
  if f.geomType()=='CYLINDER':
   c=q.Cylinder();cyl.append((c.Radius(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)))
  elif f.geomType()=='CONE':
   c=q.Cone();cones.append((c.SemiAngle(),c.Location().Coord(),c.Axis().Direction().Coord(),f.Area(),(b.zmin,b.zmax)))
  else:planes.append((f.Center().z,f.Area()))
 for r,lo,hi in [(36,1,8),(29,8,52),(33,52,62.5),(18,0,12),(18,56,64),(14,12,18),(14,21,22),(14,44,56),(16,18,21),(10,22,44)]:
  need(sum(abs(q[0]-r)<1e-8 and eq(q[1][:2],(0,0))and abs(abs(q[2][2])-1)<1e-8 and abs(q[3]-2*math.pi*r*(hi-lo))<1e-6 and eq(q[4],(lo,hi))for q in cyl)==1,('actual independent cylinder station',r,lo,hi))
 for a,b,lo,hi in [(35,36,0,1),(33,31.5,62.5,64)]:
  need(sum(abs(abs(q[0])-math.pi/4)<1e-8 and eq(q[1][:2],(0,0))and abs(abs(q[2][2])-1)<1e-8 and abs(q[3]-math.pi*(a+b)*math.hypot(a-b,hi-lo))<1e-6 and eq(q[4],(lo,hi))for q in cones)==1,'actual true 45-degree conical edge')
 for z,r0,r1 in [(0,18,35),(8,29,36),(12,14,18),(18,14,16),(21,14,16),(22,10,14),(44,10,14),(52,29,33),(56,14,18),(64,18,31.5)]:need(sum(abs(q[0]-z)<1e-7 and abs(q[1]-math.pi*(r1*r1-r0*r0))<1e-6 for q in planes)==1,'actual independent annular planar shoulder')
 counts=Counter()
 for z in np.arange(.43,64,1.3):
  for r in np.arange(.31,37,1.2):
   if min(abs(r-expected_inner(z)),abs(r-expected_outer(z)))<.025:continue
   for a in range(0,360,45):
    t=math.radians(a);p=V(r*math.cos(t),r*math.sin(t),z);want=contains(r,z);need(s.isInside(p,1e-7)==want,('actual local material/void',r,z,a,want));counts['material' if want else 'void']+=1
 probes=0
 for z in (.3,1.2,7.8,8.2,11.8,12.2,17.8,18.2,20.8,21.2,21.8,22.2,43.8,44.2,51.8,52.2,55.8,56.2,62.3,62.7,63.8):
  ri=expected_inner(z);ro=expected_outer(z)
  for a in range(0,360,15):
   t=math.radians(a)
   for r,want in [(ri-.08,False),(ri+.08,True),(ro-.08,True),(ro+.08,False)]:need(s.isInside(V(r*math.cos(t),r*math.sin(t),z),1e-7)==want,'actual local cylindrical/conical normal address');probes+=1
 gs=views(s);aa=sorted(area(lp)for lp in closed_loops(gs[1]['section']));need(eq(aa,(halfsection_area(),halfsection_area()),1e-5),'true axial section two separate material islands')
 return s,gs,{'faces':22,'actual_cylinders':cyl,'actual_cones':cones,'actual_annular_planes':planes,'analytic_volume_mm3':independent_volume(),'imported_volume_mm3':s.Volume(),'actual_material_void_witnesses':dict(counts),'actual_normal_station_witnesses':probes,'actual_section_material_areas_mm2':aa,'material_islands':2}
def check_pdf(path,s,gs):
 with fitz.open(str(path)) as d:
  need(len(d)==1 and d[0].rotation==0,'one unrotated A1 sheet');p=d[0];verify_form1(p,page_format='А1',designation='СПУРВ.0340',name='Ролик направляющей',scale='2:1',material='',revision='01',blank_organization=True);aux=check_aux(p,'СПУРВ.0340')
  paths=p.get_drawings();need(all((r.get('fill') is None or r.get('fill')==(0.,0.,0.))and(r.get('color')is None or r.get('color')==(0.,0.,0.))for r in paths),'unsupported overpaint / masked physical ink')
  bins={};arrows=[]
  for dr in paths:
   w=(dr.get('width')or 0)/U;pts=[]
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(v/U for v in x)for x in it[1:]]
    if dr['type']=='s':
     for q,r in ((a,b),(b,a)):bins.setdefault((round(q[0]*10),round(q[1]*10)),[]).append((q,r,w))
    pts.extend((a,b))
   if dr['type']=='f' and pts:arrows.append(pts)
  def exact(q,r,w):
   xx,yy=round(q[0]*10),round(q[1]*10);return any(abs(v-w)<.004 and eq(q,a,.03)and eq(r,b,.03)for dx in(-1,0,1)for dy in(-1,0,1)for a,b,v in bins.get((xx+dx,yy+dy),[]))
  pix=p.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride))
  def black(q,r=1):
   x,y=[round(v*U*4)for v in q];return im[y-r:y+r+1,x-r:x+r+1].min()<140
  def plus(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
  def unit(v):l=math.hypot(*v);return(v[0]/l,v[1]/l)
  def arr(q,d,big=False):
   d=unit(d);h=5.5 if big else 2.7;b=plus(q,d,-h);n=(-d[1],d[0]);w=.85 if big else .55
   need(any(all(any(eq(a,v,.045)for v in row)for a in(q,plus(b,n,w),plus(b,n,-w)))for row in arrows),'physical directed arrow actual fill');need(black(plus(q,d,-.7)),'actual arrow ink')
  F=lambda q:(100+2*q[0],165-2*q[1]);A=lambda q:(405+2*q[0],165-2*q[1]);B=lambda q:(130+2*q[0],392-2*q[1]);C=lambda q:(340+2*q[0],392-2*q[1]);G=lambda q:(700+5*(q[0]-19.5),165-5*(q[1]-15));fns=(F,A,B,C)
  count=[];dense=0
  for fn,g in zip(fns,gs):
   h=g.get('full',g);rows=h['sharp']+h['silhouette']+g.get('section',[]);n0=0
   for row in rows:
    for a,b in zip(row,row[1:]):
     if math.dist(a,b)<1e-8:continue
     q,r=fn(a),fn(b);need(exact(q,r,.6),('native contour exact address + physical 2:1',q,r));n=max(1,math.ceil(math.dist(q,r)/1.0));n0+=1
     for j in range(n):need(black(plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n),0),'actual black contour raster');dense+=1
   count.append(n0)
  # Verify actual source circle and true circular clip of the 5:1 view. No new synthetic outline.
  src=fitz.Rect(*[v*U for v in(432,123,456,147)]);need(any(r.get('type')=='s' and abs((r.get('width')or 0)/U-.30)<.005 and eq(tuple(r['rect']),tuple(src),.04)and all(it[0]=='c'for it in r['items'])for r in paths),'actual detail source circle')
  clips=[r for r in p.get_drawings(extended=True)if r['type']=='clip' and eq(tuple(r['scissor']),tuple(fitz.Rect(*(x*U for x in(670,135,730,195)))),.05)and len(r['items'])==4 and all(it[0]=='c'for it in r['items'])];need(len(clips)==1,'actual circular detail clip 5:1')
  detail=0;detail_dense=0;g=gs[1];h=g['full']
  for row in h['sharp']+h['silhouette']+g['section']:
   for a,b in zip(row,row[1:]):
    if math.dist(a,b)<1e-8:continue
    q,r=G(a),G(b);n=max(1,math.ceil(math.dist(q,r)/.8));inside=[]
    for j in range(n):
     z=plus(q,(r[0]-q[0],r[1]-q[1]),(j+.5)/n)
     if math.dist(z,(700,165))<29.4:inside.append(z)
    if inside:
     need(exact(q,r,.60),'actual clipped detail native vectors at true 5:1');detail+=1
     for z in inside:need(black(z,0),'actual clipped contour raster');detail_dense+=1
  need(detail>5 and detail_dense>20,'actual enlarged geometry coverage')
  for q in ((664,165),(700,201),(666,145),(729,190)):need(not black(q,0),'detail no fake visible geometry outside clip')
  # All dimensions and physical arrow positions (including all four diameter labels and independent seat depths).
  spans=[((100,45),(228,45)),((100,62),(116,62)),((204,62),(228,62)),((70,93),(70,237)),((270,99),(270,231)),((375,129),(375,201)),((565,129),(565,201)),((405,139),(429,139)),((517,139),(533,139)),((405,251),(449,251)),((493,251),(533,251)),((405,267),(441,267)),((692.5,183),(707.5,183))]
  for q,r in spans:
   need(exact(q,r,.30),'actual dimension span');d0=unit((r[0]-q[0],r[1]-q[1]));arr(q,(-d0[0],-d0[1]));arr(r,d0)
  ext=[((100,95),(100,43)),((228,102),(228,43)),((116,93),(116,60)),((204,99),(204,60)),((108,93),(68,93)),((108,237),(68,237)),((214,99),(272,99)),((214,231),(272,231)),((405,129),(373,129)),((405,201),(373,201)),((533,129),(567,129)),((533,201),(567,201)),((405,129),(405,141)),((429,137),(429,141)),((517,137),(517,141)),((533,129),(533,141)),((405,201),(405,253)),((449,193),(449,253)),((493,193),(493,253)),((533,201),(533,253)),((405,253),(405,269)),((441,197),(441,269)),((692.5,170),(692.5,185)),((707.5,170),(707.5,185))]
  for q,r in ext:need(exact(q,r,.30),'actual extension from geometric feature')
  leaders=[(F((30,29)),(168,75),(200,75)),(F((.5,-35.5)),(88,258),(48,258)),(F((63.25,-32.25)),(240,258),(284,258)),(A((14,14)),(420,80),(380,80)),(A((50,14)),(510,80),(552,80)),(A((32,-10)),(480,278),(530,278)),(G((19.5,16)),(721,130),(762,130))]
  for q,el,end in leaders:need(exact(q,el,.30)and exact(el,end,.30),'actual diameter/chamfer leader source');arr(q,(q[0]-el[0],q[1]-el[1]))
  need(exact((444+12/math.sqrt(2),135-12/math.sqrt(2)),(477,100),.30)and exact((477,100),(499,100),.30),'actual detail source shelf')
  for q,d0 in [((85,165),(1,0)),((243,165),(-1,0))]:need(exact(plus(q,d0,-12),q,.30),'true end-view arrow direction');arr(q,d0,True)
  for q,sg in(((48,392),-1),((212,392),1)):need(exact((q[0]+2.5*sg,q[1]),(q[0]-5.5*sg,q[1]),.8)and exact((q[0],q[1]-12),q,.30),'actual section source line with 2.5 mm near end');arr(q,(0,1),True)
  from centerlines import check_cross,center_segments
  for q in((130,392),(340,392)):check_cross(p,q);need(black(q),'actual centre crossing ink')
  axis_lines=0
  for a,b,anchors in [((90,165),(238,165),[(164,165)]),((395,165),(543,165),[(469,165)])]:
   for q,r in center_segments(a,b,anchors=anchors):need(exact(q,r,.30),'actual dash-dot centreline not solid');axis_lines+=1
  # Actual material hatch witness in main A and detail from independent BRep and known clip.
  def dist(q,a,b):
   d0=(b[0]-a[0],b[1]-a[1]);t=max(0,min(1,((q[0]-a[0])*d0[0]+(q[1]-a[1])*d0[1])/max(1e-20,sum(x*x for x in d0))));return math.dist(q,plus(a,d0,t))
  section=[(a,b)for row in gs[1]['section']for a,b in zip(row,row[1:])];full=[(a,b)for row in gs[1]['full']['sharp']+gs[1]['full']['silhouette']for a,b in zip(row,row[1:])if math.dist(a,b)>1e-8]
  rear=[]
  for a,b in full:
   for t in(.25,.5,.75):
    q=plus(a,(b[0]-a[0],b[1]-a[1]),t)
    if min(dist(q,x,y)for x,y in section)>.4:rear.append(A(q))
  need(all(black(q)for q in rear),'actual rear-only visible ink')
  hatch=[]
  for fn,scale,xrange,rrange in [(A,2,range(1,64,2),np.arange(-35,36,1.0)),(G,5,np.arange(14,25,.5),np.arange(10,21,.5))]:
   n=[0,0];ink=[0,0]
   for z in xrange:
    for r in rrange:
     X,Y=fn((z,r));Y=round((X+Y)/4)*4-X;r=(fn((0,0))[1]-Y)/scale
     if scale==5 and math.dist((X,Y),(700,165))>28.8:continue
     if not 0<z<64 or min(dist((z,r),a,b)for a,b in full+section)<(.5 if scale==2 else .2):continue
     j=int(s.isInside(V(-r,0,z),1e-7));n[j]+=1;ink[j]+=black((X,Y),0)
   ratios=[ink[i]/max(1,n[i])for i in(0,1)];need(n[1]>20 and ratios[1]>.95 and ratios[0]<.16,('actual material hatch and true void',n,ratios));hatch.append({'sample_counts':n,'ratios':ratios})
  tr=p.get_texttrace()
  def tx(t,xy,baseline=False):
   hs=[r for r in tr if ''.join(chr(c[0])for c in r['chars'])==t and eq(tuple(x/U for x in r['chars'][0][2])if baseline else tuple((r['bbox'][i]+r['bbox'][i+2])/2/U for i in(0,1)),xy,.25)]
   need(len(hs)==1,('addressed text',t,xy))
   for cc in hs[0]['chars']:
    if chr(cc[0]).isspace():continue
    x0,y0,x1,y1=[round(q*4)for q in cc[3]];need((im[y0:y1+1,x0:x1+1]<140).sum()>2,'actual individual text glyph ink')
   return hs[0]
  targets=[('А-А',(469,58.197)),('Б',(130,305.197)),('В',(340,305.197)),('Б',(78,150.197)),('В',(250,150.197)),('А',(43,374.197)),('А',(217,374.197)),('64',(164,42.499)),('8',(108,59.499)),('12',(216,59.499)),('⌀72',(67.298,165)),('⌀66',(267.298,165)),('⌀58',(184,72.599)),('1×45°',(68,255.599)),('1,5×45°',(262,255.599)),('12',(417,136.499)),('8',(525,136.499)),('22',(427,248.499)),('20',(513,248.499)),('18',(423,264.499)),('S1 ⌀28',(400,77.599)),('S2 ⌀28',(531,77.599)),('⌀20',(505,275.599)),('Г',(488,96.697)),('Г',(695.565,112.197)),('(5:1)',(703.235,113.099)),('3',(700,180.499)),('⌀32',(741.499,127.598))]
  for t,xy in targets:tx(t,xy)
  # Vertical two-tier ordering is measured in the rotated *reading* coordinates: upper = smaller paper x.
  # Explicit original author authority is hash gated; values are never inferred from the nominal cylindrical BRep.
  from sheet_style import CAP
  tiers=[]
  for shift,up,lo in[(0,'+0,025','+0,005'),(190,'+0,06','+0,03')]:
   # Direct mask from actual printed PDF, both rows and dimension line, no text reconstruction.
   box=(365+shift,156 if shift==0 else 157.6,375+shift,166.5 if shift==0 else 164.75);z=p.get_pixmap(dpi=600,clip=fitz.Rect(*(v*U for v in box)),colorspace=fitz.csGRAY,alpha=False);arr0=np.frombuffer(z.samples,dtype=np.uint8).reshape((z.height,z.stride));groups=[];start=None
   for k,col in enumerate(arr0.T):
    ink=(col<128).any()
    if ink and start is None:start=k
    if not ink and start is not None:groups.append((start,k-1));start=None
   if start is not None:groups.append((start,arr0.shape[1]-1))
   gaps=[b0[0]-a0[1]-1 for a0,b0 in zip(groups,groups[1:])];need(len(groups)==3 and min(gaps)>=7,('physical separated two rows and diameter dimension line',groups,gaps))
   nom=tx('⌀36',(372.298+shift,169.57 if shift==0 else 168.835));u=tx(up,(369.256+shift,161.29));l=tx(lo,(373.206+shift,161.29))
   for r,h in ((nom,3.5),(u,2.5),(l,2.5)):need(eq(r['dir'],(0,-1),.01)and abs(r['size']/U*CAP-h)<.025,'actual embedded font physical nominal/deviation size')
   ub=np.array(u['chars'][0][2])/U;lb=np.array(l['chars'][0][2])/U
   need(abs((lb[0]-ub[0])-3.95)<.03 and abs(ub[1]-lb[1])<.03,'physical upper/lower tier baseline order')
   tiers.append({'address':'P1' if shift==0 else 'P2','upper':up,'lower':lo,'baseline_x_mm':[float(ub[0]),float(lb[0])],'actual_white_gap_px_600dpi':gaps})
  for i,t in enumerate(['1. P1 — левое, P2 — правое гнездо.','   Предельные отклонения назначены раздельно.','2. S1 и S2 — самостоятельные ступени.','3. Кольцевая выборка Г только слева.','4. Материал, Ra и прочие допуски не заданы.','   Посадки, нагрузки и технология не определены.','5. Учебный лист. Не для производства.']):tx(t,(652,450+9*i),True)
  return {'actual_native_segments':count,'actual_contour_raster_witnesses':dense,'actual_detail_5_to_1_segments':detail,'actual_detail_raster_witnesses':detail_dense,'actual_primary_2_to_1_mappings':4,'actual_stacked_deviation_witnesses':tiers,'actual_addressed_text_count':len(targets)+13,'actual_axis_segments':axis_lines,'actual_rear_only_witnesses':len(rear),'actual_hatch_witnesses':hatch,'aux':aux}
def main():
 step=ROOT/'SPURV-0340.step';pdf=ROOT/'SPURV-0340.pdf';s,gs,m=check_model(step);p=check_pdf(pdf,s,gs);g=review_layer_pair(pdf,pdf);need(not g['overlap_cases'],'physical glyph overlap');print('LIGHT',m,p,g,flush=True)
 if '--light' in sys.argv:return
 neg={};same={}
 with tempfile.TemporaryDirectory()as td0:
  td=Path(td0)
  for mode in ('swapped_shoulders','left_shoulder_length','right_shoulder_length','missing_left_chamfer','missing_right_chamfer','swap_seat_depths','left_seat_d','right_seat_d','central_d','one_seat_through','left_step_missing','right_step_missing','left_step_depth','right_step_depth','missing_relief','relief_relocated_right','relief_width','relief_shift','relief_radius'):
   f=td/'bad.step';print('BUILD',mode,flush=True);make_model(f,mode)
   if mode in('swap_seat_depths','relief_relocated_right'):
    x=cq.importers.importStep(str(f)).val().Volume();need(abs(x-s.Volume())<1e-5,'actual equal-volume address trap');same[mode]=x-s.Volume()
   try:check_model(f)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in ('missing_rear_A','missing_hatch_A','missing_hatch_G','reverse_А','reverse_Б','reverse_В','old_tick','noncanonical_P2','wrong_scale_A','wrong_detail_scale','wrong_detail_caption','wrong_L','wrong_left_len','wrong_right_len','wrong_left_outer','wrong_right_outer','wrong_track','wrong_chamfer_left','wrong_chamfer_right','swap_deviations','reverse_left_rows','reverse_right_rows','wrong_left_digit','wrong_right_digit','missing_left_deviations','missing_right_deviations','collapsed_rows','wrong_left_seat','wrong_right_seat','swap_depths','wrong_left_step','wrong_right_step','wrong_relief_start','swap_steps','wrong_bore','wrong_relief_width','wrong_relief_d','wrong_note','solid_axis'):
   f=td/'bad.pdf';print('PDF',mode,flush=True);render(step,f,mode)
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError)as e:neg['pdf_'+mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  # Mask actual visible subregions, including individual upper/low deviation digits.
  for mode,bb in [('masked_field26',(22,6,88,18)),('masked_contour',(130,106,135,108)),('masked_left_upper_digit',(368,157,370,160)),('masked_right_lower_digit',(561,157,564,160)),('masked_detail_caption',(702,110,706,116)),('masked_detail_contour',(699,159,701,161))]:
   f=td/(mode+'.pdf');print('MASK',mode,flush=True)
   with fitz.open(pdf)as doc:
    roi=fitz.Rect(*(x*U for x in bb));before=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);doc[0].draw_rect(roi,fill=(1,1,1),color=None,overlay=True);after=doc[0].get_pixmap(dpi=600,clip=roi,colorspace=fitz.csGRAY,alpha=False);need(sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples),'actual target mask removes ink');doc.save(f)
   try:check_pdf(f,s,gs)
   except (AssertionError,ValueError)as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode in('authority_left_upper','authority_right_lower','authority_swap','authority_fit','authority_release'):
   data=json.loads((ROOT/'requirements.json').read_text());a=data['authority'];f1=a['features'][3]['dimensional_deviations_mm'];f2=a['features'][4]['dimensional_deviations_mm']
   if mode=='authority_left_upper':f1['upper']=.026
   if mode=='authority_right_lower':f2['lower']=.031
   if mode=='authority_swap':a['features'][3]['dimensional_deviations_mm'],a['features'][4]['dimensional_deviations_mm']=f2,f1
   if mode=='authority_fit':a['functional_fit']='H7'
   if mode=='authority_release':data['manufacturing_release_allowed']=True
   r=td/'bad.json';r.write_text(json.dumps(data));f=td/'blocked.pdf'
   try:render(step,f,authority_path=r)
   except ValueError as e:need(not f.exists(),'invalid raw must not output');neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  f=td/'repeat.pdf';render(step,f);need(sha(f)==sha(pdf),'exact replay')
 report={'status':'pass','designation':'СПУРВ.0340','cad':m,'pdf':p,'glyph':g,'actual_same_volume_negative_deltas_mm3':same,'rejected_negatives':neg,'negative_count':len(neg),'exact_pdf_replay':True,'step_sha256':sha(step),'pdf_sha256':sha(pdf),'raw_authority_sha256':sha(ROOT/'requirements.json'),'manufacturing_release_allowed':False}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print('PASS',len(neg),flush=True)
if __name__=='__main__':main()
