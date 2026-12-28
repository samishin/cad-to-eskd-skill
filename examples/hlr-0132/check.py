from pathlib import Path
import math,json,hashlib,tempfile
import cadquery as cq,fitz
from numpy.polynomial.legendre import leggauss
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,F,L,B,A,D,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def volume(s):p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-10,True,False);return p.Mass(),er
def theoretical(N=64):
 x,w=leggauss(N)
 def q(f,a,b):return float((b-a)/2*sum(wi*f((a+b)/2+(b-a)*t/2) for wi,t in zip(w,x)))
 tx=46-math.tan(math.pi/8);ex=tx+1/math.sqrt(2);ey=9.5-1/math.sqrt(2)
 # Integrate each toroidal meridian analytically parameterized by angle.
 left=q(lambda th:math.pi*(10.5-2*math.cos(th))**2*2*math.cos(th),0,math.pi/2)
 right=q(lambda th:math.pi*(9.5-math.cos(th))**2*math.cos(th),0,math.pi/4)
 cones=math.pi*(49.5-ex)*(ey*ey+12*ey+144)/3+math.pi*3*(81+54+36)/3
 linear=math.pi*(64*16+196*6+8.5**2*(tx-40)+144*44.5+81*48+36*5)
 return 12**2*16+linear+left+right+cones
def check_model(path):
 assert sha(ROOT/'requirements.json')=='dd1636187c54927f068a792423f723f2ac04db487e441ab2b4cfb6f6af3bfd74' and R['manufacturing_release_allowed'] is False
 assert R['drawing_requirements']['thread_tolerance'] is None and R['drawing_requirements']['thread_flank_Ra'] is None
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1,'one solid'
 cy=[];co=[];to=[];sq=[]
 for f in s.Faces():
  g=f.geomType();b=f.BoundingBox();q=f._geomAdaptor()
  if g=='CYLINDER':
   c=q.Cylinder();a=c.Axis();assert abs(a.Direction().Z())>.999999 and math.hypot(a.Location().X(),a.Location().Y())<1e-6
   cy.append((c.Radius(),b.zmin,b.zmax))
  elif g=='CONE':
   c=q.Cone();a=c.Axis();assert abs(a.Direction().Z())>.999999 and math.hypot(a.Location().X(),a.Location().Y())<1e-6
   co.append((math.degrees(c.SemiAngle()),c.Apex().Z(),b.zmin,b.zmax))
  elif g=='TORUS':
   c=q.Torus();a=c.Axis();assert abs(a.Direction().Z())>.999999 and math.hypot(a.Location().X(),a.Location().Y())<1e-6
   to.append((c.MajorRadius(),c.MinorRadius(),a.Location().Z(),b.zmin,b.zmax))
  elif g=='PLANE' and b.zmax-b.zmin>1e-6:sq.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
  else:assert g=='PLANE','unexpected geometric surface'
 tx=46-math.tan(math.pi/8);ex=tx+1/math.sqrt(2)
 excy=[(8,16,32),(14,32,38),(8.5,40,tx),(12,49.5,94),(9,94,142),(6,145,150)]
 exco=[(45,37.5,ex,49.5),(45,151,142,145)]
 exto=[(10.5,2,40,38,40),(9.5,1,tx,tx,ex)]
 exsq=[(-6,-6,-6,6,0,16),(6,6,-6,6,0,16),(-6,6,-6,-6,0,16),(-6,6,6,6,0,16)]
 for act,exp,label in [(cy,excy,'cylinder addresses'),(co,exco,'cone/chamfer'),(to,exto,'two tangent relief radii'),(sq,exsq,'square faces')]:
  assert len(act)==len(exp) and all(any(eq(a,e) for a in act) for e in exp),(label,act,exp)
 assert abs(theoretical()-theoretical(32))<1e-8
 v,err=volume(s);assert abs(v-theoretical())<1e-4,('independent section integral',v,theoretical())
 f,l,b,a=views(s);loops=closed_loops(a['section']);assert len(loops)==1 and len(loops[0])==5,'actual removed square section'
 return s,{'faces':len(s.Faces()),'cylinders':cy,'cones':co,'tori':to,'square_faces':sq,'volume_mm3':v,'formula_mm3':theoretical(),'occt_error':err,'section_loops':1,'conceptual_thread_specs':R['threads']}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 with fitz.open(str(path)) as doc:
  assert len(doc)==1;p=doc[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  traces=[(''.join(chr(c[0]) for c in tr['chars']),tuple(k/U for k in tr['bbox']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  def mark(t,x,y,size=None):
   matched=[(b,h) for q,b,h in traces if q==t and b[0]-.1<x<b[2]+.1 and b[1]-.1<y<b[3]+.1];assert len(matched)==1,('text address',t,x,y,matched)
   b,h=matched[0]
   if size is not None:assert abs(h-size)<.015,('physical size',t,h,size)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[v*U for v in b]),colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in pix.samples),'missing visible label'
  ms=[('150±0,2',260,190),('16±0,1',126,172),('16±0,1',158,172),('6±0,1',180,172),('8±0,1',194,188),('44,5*',253,172),('48*',346,172),('3±0,1×45°',420,157),('⌀16',154,132),('+0,02',152,125),('-0,03',155,125),('Ra 1,6',156,108),('⌀28±0,1',177,128),('⌀12±0,1',402,128),('Tr 24×5 LH',237,128),('Tr 18×4 LH',345,128),('39,5±0,2',248,63),('39±0,2',345,63),('5±0,1',293,48),('4±0,1',302,78),('5±0,1',389,48),('□12±0,1',280,320),('⌀17±0,1',191,128),('Ra 3,2',410,274),('R2±0,1',367,237),('R1±0,1',451,293),('45°±1°',461,242)]
  for t,x,y in ms:mark(t,x,y,2.5 if t in ('+0,02','-0,03') else 3.5)
  for t,x,y in [('А',111,110),('А',111,157),('А-А (4:1)',280,237),('Б',440,117),('Б (4:1)',110,210),('В',222,86),('В (5:1)',410,217)]:mark(t,x,y,7)
  for t,y in [('1. Tr 24×5 LH и Tr 18×4 LH, однозаходные.',315),('2. Полный профиль и сбеги — по размерам.',320),('3. Поля допуска резьб, Ra профиля и длины',325),('    свинчивания не подтверждены.',330),('4. Ra 6,3 из задания — предварительно для',335),('    прочих гладких поверхностей; адреса согласовать.',340),('5. Неуказанные ±0,2 мм, углы ±1°.',345),('6. Масса по условной модели без витков.',350),('7. Учебная модель. Не для производства.',355)]:mark(t,435,y,3.1)
  mark('* Размеры для справок.',240,201,3.1)
  assert not any(t.startswith('Ra ') and t not in ('Ra 1,6','Ra 3,2') for t,b,h in traces),'unapproved graphic Ra on general or thread area'
  # The right-upper surface-finish area must have no residual graphic sign
  # even if a parameter is erased; test the actual exported vector region.
  upper=fitz.Rect(525*U,5.5*U,588*U,32*U)
  upper_pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=upper,colorspace=fitz.csGRAY,alpha=False)
  assert all(px>220 for px in upper_pix.samples),'unapproved graphic mark in upper-right region'
  assert not p.get_text(clip=upper).strip(),'unapproved general finish text in upper-right region'
  assert not p.get_text(clip=fitz.Rect(539.5*U,400.5*U,588.5*U,414.5*U)).strip(),'graph9 empty'
  thick=[];thin=[];arrows=[];paths=p.get_drawings()
  for z in paths:
   wd=(z.get('width') or 0)/U
   if z['type']=='f' and z.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in z['items'] if o[0]=='l' for q in o[1:]])
   for it in z['items']:
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=wd<=.66:thick.append(q)
    if .17<=wd<=.32:thin.append(q)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  def arrow(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   exp=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in exp) for vv in arrows),('arrow',t,d)
  nums=[(110,410,193,False),(110,142,175,False),(142,174,175,False),(174,186,175,True),(186,202,191,True),(209,298,175,False),(298,394,175,False),(209,288,66,False),(306,384,66,False),(288,298,51,True),(298,306,81,True),(384,394,51,True),(256,304,323,False)]
  for a,b,y,short in nums:
   assert exact((a-5 if short else a,y),(b+5 if short else b,y),thin),('dimension',a,b,y)
   arrow((a,y),(1 if short else -1,0));arrow((b,y),(-1 if short else 1,0))
  vds=[(157,112,144),(180,100,156),(405,116,140),(240,104,152),(348,110,146),(194,111,145)]
  for x,a,b in vds:
   assert exact((x,a),(x,b),thin);arrow((x,a),(0,-1));arrow((x,b),(0,1))
  # Exact selected vertical deviation baselines in physical paper mm.
  jt={''.join(chr(c[0]) for c in tr['chars']):tr for tr in p.get_texttrace()}
  jup,jlo=jt['+0,02'],jt['-0,03'];ux,uy=[v/U for v in jup['chars'][0][2]];lx,ly=[v/U for v in jlo['chars'][0][2]]
  assert abs(lx-ux-3.95)<.02 and abs(uy-ly)<.02,'stacked deviation physical baseline spacing'
  # Fixed-address glyph fields (incl. stacked deviations) on six vertical
  # dimensions. Independently derive exclusion intervals from exported
  # text extents, compare actual stroke geometry and unchanged complement.
  groups=[('⌀16','+0,02','-0,03'),('⌀28±0,1',),('⌀17±0,1',),('Tr 24×5 LH',),('Tr 18×4 LH',),('⌀12±0,1',)]
  exclusion=[]
  for group in groups:
   boxes=[b for t,b,h in traces if t in group and b[0]<420 and b[3]>121 and b[1]<135]
   assert len(boxes)==len(group),('axis label addresses',group)
   exclusion.append((min(b[0] for b in boxes)-.20,max(b[2] for b in boxes)+.20))
  axis=[]
  for z in paths:
   if abs((z.get('width') or 0)/U-.2)>.01:continue
   for it in z['items']:
    if it[0]!='l':continue
    a,b=[(v.x/U,v.y/U) for v in it[1:]]
    if max(abs(a[1]-128),abs(b[1]-128))<.035 and 99.95<=min(a[0],b[0])<420:
     axis.append(tuple(sorted((a[0],b[0]))))
  axis.sort()
  assert axis and all(min(hi,r)-max(lo,l)<.015 for lo,hi in axis for l,r in exclusion),'main axis intersects dimension text field'
  # Nominal uncut phase generated by existing centreline routine; every
  # original stroke outside measured field +0.35mm must still be present.
  from centerlines import center_segments
  def covered(x,intervals):return any(a-.015<=x<=b+.015 for a,b in intervals)
  source=[(a[0],b[0]) for a,b in center_segments((100,128),(420,128))]
  for k in range(32001):
   x=100+k*.01
   if any(l-.15<=x<=r+.15 for l,r in exclusion):continue
   assert covered(x,axis)==covered(x,source),('main axis phase/extra gap',x)
  # distinguish conventional root lines, runouts, complete-profile boundaries from B-Rep.
  for z0,z1,r,d3,ra,rb in [(49.5,89,12,9.25,None,94),(98,137,9,6.75,94,142)]:
   for sg in (-1,1):
    assert exact(F((z0,sg*d3)),F((z1,sg*d3)),thin),'root line missing/wrong thickness'
    assert exact(F((z1,sg*d3)),F((rb,sg*r)),thin),'runout end'
    if ra is not None:assert exact(F((ra,sg*r)),F((z0,sg*d3)),thin),'runout start'
   for z in (z0,z1):assert exact(F((z,r)),F((z,-r)),thick),'boundary of full thread'
  # Verify both 270-degree arcs at the exact root radius, sweep and direction.
  for rr in (37,27):
   x0,y0=110,280;st=(x0+rr*math.cos(math.radians(15)),y0-rr*math.sin(math.radians(15)));en=(x0+rr*math.cos(math.radians(285)),y0-rr*math.sin(math.radians(285)));found=[]
   for z in paths:
    if abs((z.get('width') or 0)/U-.22)>.025:continue
    cs=[i for i in z['items'] if i[0]=='c']
    if not cs:continue
    f=lambda p:(p.x/U,p.y/U)
    if math.dist(f(cs[0][1]),st)>.08 or math.dist(f(cs[-1][4]),en)>.08:continue
    assert len(cs)==3,('expected three quarter Béziers',len(cs))
    for k,i in enumerate(cs):
     aa=math.radians(15+90*k);bb=aa+math.pi/2
     for pt,a in [(i[1],aa),(i[4],bb)]:assert math.dist(f(pt),(x0+rr*math.cos(a),y0-rr*math.sin(a)))<.08
    found.append(z)
   assert len(found)==1,('3/4 thread arc',rr)
  tx=46-math.tan(math.pi/8)
  for a,b in [(F((143.5,7.5)),(397,160)),(D((40-math.sqrt(2),10.5-math.sqrt(2))),(386,240)),(D((tx+math.sin(math.pi/8),9.5-math.cos(math.pi/8))),(433,296)),(D((48,10.5)),(443,245))]:
   assert exact(a,b,thin);arrow(a,(a[0]-b[0],a[1]-b[1]))
  for y in (105,151):arrow((126,y),(1,0))
  arrow((420,116),(-1,0))
  # Verify actual STEP-projected edges on each view and inside clipped detail.
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out.extend((a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n))
   return out
  f,l,b,a=views(s);allpts=[samples(q['sharp']+q['silhouette'],fn) for q,fn in [(f,F),(l,L),(b,B),(f,D)]]+[samples(a['section'],A)]
  allpts[3]=[v for v in allpts[3] if math.dist(v,(410,270))<38]
  cells={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
  def candidate(q):
   i,j=[math.floor(k/5) for k in q]
   return [s for u in (-1,0,1) for v in (-1,0,1) for s in cells.get((i+u,j+v),[])]
  for i,q in enumerate(allpts):assert q and all(any(dist(v,a,b)<.06 for a,b in candidate(v)) for v in q),('HLR contour missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for q in allpts:assert sum(map(ink,q))/len(q)>.97,'raster contour'
  def frac(x,y):return sum(ink((x+i*.3,y+j*.3),0) for i in range(10) for j in range(10))/100
  assert frac(264,263)>.025 and frac(250,248)<.055,'actual square hatch'
  crosses=[check_cross(p,pt) for pt in ((483,128),(110,280),(280,280))];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(q) for q in allpts],'linear_dims':len(nums)+len(vds),'thread_full_intervals':2,'actual_runout_lines':6,'thread_root_arcs':2,'section_cap_mm':7,'dimension_cap_mm':3.5,'centre_crosses':3,'main_axis_text_clearances':6,'unconfirmed_thread_Ra_no_general_symbol':True,'provisional_smooth_Ra_scope_explicit':True,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0132.step';pdf=ROOT/'SPURV-0132.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('square','square_len','journal','journal_end','collar','collar_end','relief','relief_end','relief_root_R','relief_slope_R','thread1_d','thread1_end','thread2_d','thread2_end','tip_r','tip_start','total','square_rotated'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=m.Volume()-g['volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('thread_bound','root_width','omit_runout','end_arc','overall','square_len','journal_len','collar_len','relief_len','first_env','second_env','tip_chamfer','journal','journal_lower','journal_ra','collar','tip','thread1','thread2','full1','full2','runout1','runout2_start','runout2_end','small_label','square','relief','relief_ra','relief_R','relief_R1','relief_angle','note','unapproved_general_ra','unapproved_thread_ra','axis_restore_0','axis_restore_1','axis_restore_2','axis_restore_3','axis_restore_4','axis_restore_5','axis_excess'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_hand',(234,117,240,139)),('fake_org',None),('fake_divider',None),('masked_hatch',(257,257,303,303))]:
   p=q/(label+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif label=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=check_model(p);render(p,pp);check_pdf(pp,ss,g2);assert abs(g2['volume_mm3']-g['volume_mm3'])<1e-5 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
