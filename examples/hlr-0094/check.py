"""Independent nominal bend/slot address verification on the reopened B-Rep and actual vector PDF."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops,trig,radial,tstep
from drawing import render,front,top,A,B,G,mass_contract,U
from form1_layout import verify_form1
from pdf_view_arrows import view_arrow_at
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=5e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='ab557ff507c77cb900f7af486bf5c91214121f38dbdb1692c9a078a783e39b1b','requirements revision'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox();sn,co=trig(60)
 assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,138,-6,60+6*sn+20*co,8,30)),'bounds including bent flange and lug'
 bends=[];zslots=[];yslots=[];inclined=[];planes=[];normals=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox()
  if g=='CYLINDER':
   c=q.Cylinder();d=c.Axis().Direction();lo=c.Axis().Location();r=c.Radius()
   if abs(d.X())>.999999:bends.append((r,lo.Y(),lo.Z(),b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
   elif abs(d.Z())>.999999:zslots.append((r,lo.X(),lo.Y(),b.zmin,b.zmax,b.xmin,b.xmax))
   elif abs(d.Y())>.999999:yslots.append((r,lo.X(),lo.Z(),b.ymin,b.ymax,b.xmin,b.xmax))
   else:
    assert near(abs(d.Y()),sn) and near(abs(d.Z()),co) and d.Y()*d.Z()>0,'right slot axis normal to actual bent flange'
    local_s=(lo.Y()-60)*co-(lo.Z()-24)*sn;rad=[(v.Center().y-60)*sn+(v.Center().z-24)*co for v in f.Vertices()];inclined.append((r,lo.X(),local_s,min(rad),max(rad),b.xmin,b.xmax))
  elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax));normals.append(f.normalAt().toTuple())
  else:raise AssertionError('unexpected face type')
 ex_b=[(r,0,24,0,120,-r,0,24,24+r) for r in (4,6)]+[(r,60,24,0,120,60,60+r*sn,24+r*co,24+r) for r in (4,6)]
 ex_z=[(4,37,30,28,30,33,37),(4,51,30,28,30,51,55),(6,132,30,28,30,132,138),(3,132,30,28,30,129,135)]
 ex_y=[(3,cx+k,16,-6,-4,cx+k+min(0,3*sg),cx+k+max(0,3*sg)) for cx in (30,90) for k,sg in ((-5,-1),(5,1))]
 ex_i=[(2.5,68.5,10,4,6,66,68.5),(2.5,81.5,10,4,6,81.5,84)]
 for a,b,key in [(bends,ex_b,'bend radius, centre, sweep or extent'),(zslots,ex_z,'base slot/lug address and width'),(yslots,ex_y,'left slot addresses and width'),(inclined,ex_i,'angled slot true-plane address, width or sheet thickness')]:assert len(a)==len(b) and all(eq(x,y) for x,y in zip(sorted(a),sorted(b))),key
 targets=[(0,138,0,60,30,30),(0,138,0,60,28,28),(0,120,-6,-6,8,24),(0,120,-4,-4,8,24),(0,120,60+6*sn,60+6*sn+20*co,24+6*co-20*sn,24+6*co),(0,120,60+4*sn,60+4*sn+20*co,24+4*co-20*sn,24+4*co),(0,120,-6,-4,8,8),(120,132,24,24,28,30),(120,132,36,36,28,30),(37,51,26,26,28,30),(37,51,34,34,28,30)]
 for p in targets:assert any(eq(q,p) for q in planes),('flat/tangent face',p)
 # Measure angles of actual large planar surfaces, not arbitrary annotated geometry.
 def plane_for(p):return normals[next(i for i,v in enumerate(planes) if eq(p,v))]
 n0=plane_for(targets[1]);nl=plane_for(targets[3]);nr=plane_for(targets[5]);included=lambda a,b:180-math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(a,b))))))
 ang=[included(n0,nl),included(n0,nr)];assert eq(ang,[90,120]),('included angles',ang)
 # True-plane material probes through independently located slots, and nearby solid regions.
 rp=lambda x,d,r:(x,60+r*sn+d*co,24+r*co-d*sn)
 void=[(44,30,29),(30,-5,16),(90,-5,16),rp(75,10,5),(132,30,29)]
 material=[(44,36,29),(30,-5,12),(90,-5,20),rp(75,14,5),(132,34,29),(10,30,29)]
 assert all(not s.isInside(cq.Vector(*p),1e-6) for p in void),'slot or lug bore filled';assert all(s.isInside(cq.Vector(*p),1e-6) for p in material),'adjacent sheet or lug material lost'
 slit=lambda l,w:(l-w)*w+math.pi*(w/2)**2
 vol=120*(2*(60+16+20)+.5*(6**2-4**2)*math.radians(90+60))+2*(12*12+.5*math.pi*6**2)-2*(slit(22,8)+2*slit(16,6)+slit(18,5)+math.pi*3**2)
 assert near(vol,s.Volume(),1e-3),'analytic folded volume (no unfolding)'
 f,t,a,b,g=views(s);assert [len(x['section']) for x in (a,b)]==[12,16] and [len(x['full']['sharp']) for x in (a,b)]==[12,18],'section topology';assert [len(closed_loops(x['section'])) for x in (a,b)]==[1,2],'shell section connectivity'
 return s,{'faces':len(s.Faces()),'bends':bends,'vertical_slot_cylinders':zslots,'side_slot_cylinders':yslots,'inclined_slot_cylinders':inclined,'included_angles_deg':ang,'plane_addresses_checked':len(targets),'void_probes':void,'solid_probes':material,'volume_mm3':s.Volume(),'formula_mm3':vol,'section_edges':[12,16],'full_section_edges':[12,18],'A_note':'empty cross section has same visible geometry as removed section; B full projection has extra visible edges'}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];stamp=verify_form1(p,page_format='А2',designation='СПУРВ.0094',name='Крышка кабельного канала',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
  norm=re.sub(r'\s+','',p.get_text());must=['А-А','Б-Б','Г','(1:1)','120±0,2','18±0,1','12±0,1','60±0,1','16±0,2','2±0,1','2×R4±0,1','90°±1°','120°±1°','20±0,2','Ra3,2','Ra6,3','⌀6','Развёрткаитехнологиягибкиненазначены.Учебноезадание.Недляпроизводства.']
  assert all(q in norm for q in must),[q for q in must if q not in norm]
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()];dcap=next(v for t,v in texts if t=='120±0,2');scaps=[next(v for t,v in texts if t==label) for label in ('А-А','Б-Б')];tracecaps=[v for t,v in texts if t in ('А','Б','Г')]
  assert all(abs(v/dcap-2)<.01 for v in scaps+tracecaps) and len(tracecaps)==6,'section/view letters actual 2× cap height'
  assert txt((432,20,449,32))=='А-А' and txt((432,136,449,149))=='Б-Б','section labels'
  assert txt((115,50,122,59))=='2' and txt((235,50,242,59))=='2','left slot addresses'
  assert txt((145,210,155,219))=='1' and txt((330,218,338,226))=='4' and txt((470,270,477,278))=='3','aperture addresses'
  assert txt((165,251,193,264))=='Ra3,2','slot roughness addressed'
  for box,value in [((393,50,399,63),'2±0,1'),((292,270,305,277),'18±0,1'),((325,47,342,54),'2×R4±0,1'),((518,178,530,194),'20±0,2'),((378,87,391,95),'90°±1°'),((470,92,486,100),'120°±1°')]:assert txt(box)==value,('addressed size or angle',value,txt(box))
  assert txt((540,400,588,414))=='','graph9 blank'
  for y,k in [(337,'1.X'),(343,'2.Концы'),(349,'3.Ra'),(355,'4.Развёртка')]:assert txt((403,y-4,588,y+2)).startswith(k),('technical requirement above stamp',k)
  # Coordinate table rows, independently anchored to the actual views and physical feature dimensions.
  cols=[26,65,123,207,260,345];ys=[346,354,362,370,378,386];rows=[('Отв.','X±0,1','Поперечноеположение±0,1','Размер±0,1','Плоскость'),('1','44','Y=30','22×8','Основание'),('2(2шт.)','30;90','14отверха','16×6','Левыйотгиб'),('3','75','s=10','18×5','Правыйотгиб'),('4','132','Y=30','⌀6','Проушина')]
  def visible(rect):
   words=p.get_text('words',clip=fitz.Rect(*[q*U for q in rect]));assert words,('text absent',rect)
   for w in words:
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*w[:4]),colorspace=fitz.csGRAY,alpha=False);assert any(x<150 for x in pix.samples),('text masked',w[4],rect)
  for j,row in enumerate(rows):
   for i,v in enumerate(row):
    box=(cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3);assert txt(box)==v,('aperture address table',j,i,txt(box));visible(box)
  for box in [(325,47,341,54),(378,87,391,95),(470,92,486,100),(518,178,530,193),(393,50,398,62),(403,333,588,339),(403,339,588,345),(403,345,588,351),(403,351,588,357)]:visible(box)
  paths=p.get_drawings();thick=[];thin=[];arrows=[]
  for dr in paths:
   w=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):arrows.append([tuple((v.x/U,v.y/U)) for o in dr['items'] if o[0]=='l' for v in o[1:]])
   for it in dr['items']:
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:])
    if .49<=w<=.62:thick.append(q)
    if .17<=w<=.32:thin.append(q)
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
  for tip,direction in [((60,142),(-1,0)),((60,327),(-1,0)),((190,142),(-1,0)),((190,327),(-1,0))]:arrow_at(tip,direction)
  view_arrow=view_arrow_at(p,(533,196),(-math.sin(math.pi/3),math.cos(math.pi/3)))
  sn,co=trig(60);yc,zc=tstep(radial((60,24),4,60),60,10);proj=co*yc-sn*zc;rt=math.sqrt(2)
  leads=[(front((30,19)),(111,58)),(front((90,19)),(231,58)),(top((44,34)),(141,218)),(top((44,26)),(165,264)),(top((132+3/rt,30+3/rt)),(324,225)),(A(radial((0,24),4,-45)),(348,53)),(G((75,proj+2.5)),(462,278))]
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  dims=[((40,35),(280,35)),((280,276),(316,276)),((329,233),(329,257)),((370,50),(490,50)),((345,77),(345,109))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  assert exact((398,59),(398,75),thin),'small thickness dimension';arrow_at((398,65),(0,1));arrow_at((398,69),(0,-1))
  p0=radial((60,24),6,60);p1=tstep(p0,60,20);a0,b0=B(p0),B(p1);n=(sn,-co);q0=(a0[0]+13*n[0],a0[1]+13*n[1]);q1=(b0[0]+13*n[0],b0[1]+13*n[1]);assert exact(q0,q1,thin),'true aligned length';arrow_at(q0,(-co,-sn));arrow_at(q1,(co,sn))
  # Two actual angular dimension paths. Independently sample Bezier circle approximation from PDF and check endpoints/arrow directions.
  def arc_check(center,r,start,end):
   cx,cy=center;a,b=map(math.radians,(start,end));direction=1 if end>start else -1;expected_start=(cx+r*math.cos(a),cy+r*math.sin(a));expected_end=(cx+r*math.cos(b),cy+r*math.sin(b));matches=[]
   for dr in paths:
    if not near((dr.get('width') or 0)/U,.22,.025):continue
    cs=[it for it in dr['items'] if it[0]=='c']
    if not cs:continue
    q=lambda p:(p.x/U,p.y/U);startp=q(cs[0][1]);endp=q(cs[-1][4]);
    if math.dist(startp,expected_start)>.07 or math.dist(endp,expected_end)>.07:continue
    for it in cs:
     p0,p1,p2,p3=[q(v) for v in it[1:]]
     for i in range(11):
      t=i/10;v=[(1-t)**3*p0[k]+3*(1-t)**2*t*p1[k]+3*(1-t)*t*t*p2[k]+t**3*p3[k] for k in (0,1)];assert abs(math.dist(v,center)-r)<.04,'angular dimension curve radius'
    matches.append(dr)
   assert len(matches)==1,('angular dimension path',center,start,end,len(matches))
   for angle,sg in ((a,-direction),(b,direction)):
    tip=(cx+r*math.cos(angle),cy+r*math.sin(angle));arrow_at(tip,(-sg*math.sin(angle),sg*math.cos(angle)))
  arc_check(A((-4,28)),24,0,90);yi=60+4*sn-2*co/sn;arc_check(A((yi,28)),24,180,60)
  f,t,a,b,g=views(s);fs=[f,t,a['full'],b['full'],g]
  def sampled(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(fs,[front,top,A,B,G])];smooth=[sampled(q['smooth'],fn) for q,fn in zip(fs,[front,top,A,B,G])]
  def grid(lines):
   cells={}
   for a,b in lines:
    for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
     for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):cells.setdefault((i,j),[]).append((a,b))
   return cells
  gr=grid(thick);gt=grid(thin)
  def candidates(q,g):i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in g.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q,gr)) for q in points),('true projected edge missing',i)
  for i,points in enumerate(smooth):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q,gt)) for q in points),('tangent transition missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  for pp in smooth:
   if pp:assert sum(map(ink,pp))/len(pp)>.92,'raster tangent'
  def frac(x,y,dx=1.,dy=1.):return sum(ink((x+i*dx/10,y+j*dy/10),0) for i in range(10) for j in range(10))/100
  for x,y in [(410,66),(410,171),(360,95)]:assert frac(x,y,3,1.5)>.02,('sheet hatch missing',x,y)
  for x,y in [(420,85),(420,190),(120,240)]:assert frac(x,y,3,2)<.06,('empty cavity or slot hatched',x,y)
  crosses=[check_cross(p,top((44,30))),check_cross(p,top((132,30))),check_cross(p,front((30,16))),check_cross(p,front((90,16))),check_cross(p,G((75,proj)))];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(q) for q in allpts],'smooth_HLR_samples':[len(q) for q in smooth],'linear_dims':len(dims)+2,'true_angle_dimensions':2,'leader_addresses':len(leads),'centre_crosses':5,'table_cells':25,'section_and_aux_cap_height_mm':scaps+tracecaps,'dim_cap_height_mm':dcap,'stamp':stamp,'view_arrow_geometry':[view_arrow]}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0094.step';pdf=ROOT/'SPURV-0094.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td)
  for label in ('thickness','right_angle','radius','left_length','right_length','base_slot_x','base_slot_y','left_slot_shift','left_slot_width','right_slot_s','right_slot_length','lug_shift','lug_hole_shift','lug_hole_dia'):
   p=tmp/(label+'.step');m=make_model(p,label);volumes[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('removed_B','caption','small_section','wrong_slot_address','wrong_ra','reverse_cut','wrong_thickness','wrong_angle','right_dim','slot_s','slot_width','wrong_lug_size','wrong_radius','wrong_aux_direction','wrong_aux_scale','old_aux_arrow'):
   p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for name,box in [('masked_table_address',(150,371,180,378)),('masked_hatch',(408,64.9,414,68.5)),('fake_org',None),('fake_divider',None)]:
   p=tmp/(name+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[q*U for q in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif name=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+name))
  regen=tmp/'regen.step';regenpdf=tmp/'regen.pdf';make_model(regen);q,g2=check_model(regen);render(regen,regenpdf);check_pdf(regenpdf,q,g2);assert abs(q.Volume()-s.Volume())<1e-6 and sha(regenpdf)==sha(pdf),'reproducibility'
  recheck={'pdf_byte_identical':True,'step_byte_identical':sha(regen)==sha(step),'step_semantically_rechecked':True,'regenerated_step_sha256':sha(regen)}
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'reproducibility':recheck,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
