"""Independent exact nominal, table-cell and arrow-address audit of 0064."""
import hashlib,json,math,re,tempfile,copy
from pathlib import Path
import cadquery as cq
import fitz
from geometry import ROOT,R,make_model
from projection import section,visible_edges
from drawing import render,mass_contract
from sheet_style import U
from form1_layout import verify_form1
from centerlines import check_cross,check_raster_cross
REQ_SHA='b613656e85885bc1b53aace93083edb317451969eadf38800cef981bc6cda9b8'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=.00003):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def point(p):return (p.x,p.y,p.z)
def key(a,b):return tuple(sorted(tuple(round(x,5) for x in q) for q in (a,b)))
def rect(x0,x1):return [(x0,0),(x1,0),(x1,24),(x0,24)]
A_POLYS=[[(0,0),(0,24),(14,24),(14,20),(20,20),(20,.5),(19.5,0)],
[(40.5,0),(40,.5),(40,20),(46,20),(46,24),(79.5,24),(80,23.5),(80,6),(74,6),(74,0)],
[(106,0),(106,6),(100,6),(100,23.5),(100.5,24),(120,24),(120,0)]]
M_POLYS=[rect(0,8.5),rect(15.5,104.5),rect(111.5,120)]
def profile_edges(polys):return {key(a,b) for q in polys for a,b in zip(q,q[1:]+q[:1])}
def validate_passport(r):
 assert sha(ROOT/'requirements.json')==REQ_SHA and r==R and r['manufacturing_release_allowed'] is False,'unverified requirement revision'
 assert [(q['fit'],q['deviation_mm']) for q in r['seats']]==[('H7',[.021,0]),('H8',[.033,0])],'fit limit'
def check_model(path):
 validate_passport(R);s=cq.importers.importStep(str(path)).val()
 assert len(s.Solids())==1 and s.isValid(),'one solid'
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,120,0,70,0,24)),'stock'
 c=[];k=[]
 for f in s.Faces():
  b=f.BoundingBox()
  if f.geomType()=='CYLINDER':
   q=f._geomAdaptor().Cylinder();loc=q.Axis().Location();assert abs(q.Axis().Direction().Z())>.999999,'bore axis direction'
   c.append((loc.X(),loc.Y(),q.Radius(),b.zmin,b.zmax))
  if f.geomType()=='CONE':
   q=f._geomAdaptor().Cone();assert abs(q.Axis().Direction().Z())>.999999
   k.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax,abs(q.SemiAngle())))
 exp=[(12,10,3.5,0,24),(12,60,3.5,0,24),(108,10,3.5,0,24),(108,60,3.5,0,24),(30,35,10,.5,20),(30,35,16,20,24),(90,35,10,6,23.5),(90,35,16,0,6)]
 assert len(c)==len(exp) and all(eq(x,y) for x,y in zip(sorted(c),sorted(exp))),'axis/diameter/entry/depth inventory'
 expk=[(19.5,40.5,24.5,45.5,0,.5,math.pi/4),(79.5,100.5,24.5,45.5,23.5,24,math.pi/4)]
 assert len(k)==2 and all(eq(x,y) for x,y in zip(sorted(k),expk)),'chamfer side/extent'
 witness=[]
 for y,polys in [(35,A_POLYS),(10,M_POLYS),(60,M_POLYS),(.1,[rect(0,120)])]:
  e=section(s,(0,y,0),(0,1,0));assert all(z.geomType()=='LINE' for z in e)
  actual={key((z.startPoint().x,z.startPoint().z),(z.endPoint().x,z.endPoint().z)) for z in e}
  assert actual==profile_edges(polys),'independent section y='+str(y)
  witness.append((y,len(e)))
 cone_extra=math.pi*.5*(10**2+10*10.5+10.5**2)/3-math.pi*.5*10**2
 vol=120*70*24-2*math.pi*10**2*24-math.pi*(16**2-10**2)*10-4*math.pi*3.5**2*24-2*cone_extra
 assert near(s.Volume(),vol,.001) and len(s.Faces())==18,'volume or faces'
 return s,dict(cylinders=sorted(c),cones=k,section_witness=witness,volume_mm3=s.Volume())
def sample_points(edges,fn):
 out=[]
 for e in edges:
  n=max(3,math.ceil(e.Length()/.65))
  for i in range(n):out.append(fn(point(e.positionAt((i+.37)/n))))
 return out
def dist(p,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
from terminal_tick import audit_pdf
from depth_text_gate import audit_depth_text
def check_pdf(path,s,geo):
 audit_pdf(path,"0064")
 audit_depth_text(path)
 from datum_orientation_gate import check as check_planar_datum
 datum_orientation=check_planar_datum(path,420,267,'А',8)
 from pdf_roughness_witness import check_general_finish
 check_general_finish(path)
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  verify_form1(p,page_format='А2',designation='СПУРВ.0064',name='Плита установочная',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  cross_checks=[check_cross(p,xy) for xy in [(105,115),(225,115),(69,165),(261,165),(69,65),(261,65),(110,260),(170,260)]]
  cross_checks += [check_cross(p,xy,solid=True,radius=6.4) for xy in [(92,235),(188,235),(92,285),(188,285)]]
  assert all(check_raster_cross(p,c['center_mm']) for c in cross_checks)
  def text(box):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in box])))
  norm=re.sub(r'\s+','',p.get_text())
  for token in ('120±0,2','70±0,2','24±0,1','А-А','Б-Б','В(1:1)','4отв.3–6сквозные','0,05А','Ra6,3','Цековкаместа1состороныглавноговида.','Цековкаместа2состоронывидаВ.','Ra1,6нанижнейплоскостиА.','Допускпараллельностиотноситсякверхнейплоскости.','Углыуказанныхфасок±1°','Учебноезадание.Недляпроизводства.'):
   assert token in norm,token
  # Each label lives in its own region; global presence of both H7/H8 is insufficient.
  ref=[('⌀20H7(+0,021)',(367,136,417,146)),('⌀20H8(+0,033)',(486,51,537,61)),('⌀32+0,2',(355,40,430,50)),('⌀32+0,2',(474,149,550,159)),('4±0,1',(312,62,322,75)),('6±0,1',(572,110,582,127)),('Ra0,8',(402,91,414,109)),('Ra1,6',(490,90,502,106)),('0,5±0,1×45°',(350,159,382,169)),('0,5±0,1×45°',(550,51,576,61)),('⌀7+0,1',(344,199,369,208.5))]
  for token,box in ref:
   val=text(box)
   assert (val==token if token.startswith('⌀') else token in val),(token,val)
  values=[('Поз.','X±0,1','Y±0,1','Назначение'),('1','30','35','Посадочное'),('2','90','35','Посадочное'),('3','12','10','Крепёжное'),('4','108','10','Крепёжное'),('5','12','60','Крепёжное'),('6','108','60','Крепёжное')]
  xx=[45,84,148,212,285];cell_evidence=[]
  for i,row in enumerate(values):
   for j,token in enumerate(row):
    b=(xx[j]+.5,310+11*i+.4,xx[j+1]-.5,310+11*(i+1)-.4)
    assert text(b)==token.replace(' ',''),(i,j,text(b),token)
    words=p.get_text('words',clip=fitz.Rect(*[v*U for v in b]))
    assert words,('empty text cell',i,j)
    bbox=[min(w[k]/U for w in words) if k<2 else max(w[k]/U for w in words) for k in range(4)]
    cell_evidence.append({'row':i,'column':j,'printed':text(b),'bbox_mm':[round(v,5) for v in bbox],'table_cell_mm':b,
      'requirements_json_pointer':('/seats/'+str(i-1) if i in (1,2) else '/mounts/'+str(i-3))+'/'+('id','x','y','role')[j] if i>0 and j<3 else None})
  thick=[];thin=[];arrows=[]
  for dr in p.get_drawings(extended=True):
   if dr['type'] not in ('s','fs','f'):continue
   w=(dr.get('width') or 0)/U
   if dr['type'] in ('s','fs') and dr['level']==0:
    for it in dr['items']:
     if it[0]=='l': pairs=[it[1:]]
     elif it[0]=='re':
      r=it[1];qq=[r.tl,r.tr,r.br,r.bl,r.tl];pairs=list(zip(qq,qq[1:]))
     elif it[0]=='qu':
      r=it[1];qq=[r.ul,r.ur,r.lr,r.ll,r.ul];pairs=list(zip(qq,qq[1:]))
     else:continue
     for a,b in pairs:
      a,b=[tuple(v/U for v in q) for q in (a,b)]
      if .58<=w<=.62:thick.append((a,b))
      if .20<=w<=.26:thin.append((a,b))
   if dr['type']=='f' and len(dr['items'])<=4:
    pts=[]
    for it in dr['items']:
     if it[0]!='l':continue
     for q in it[1:]:
      q=tuple(v/U for v in q)
      if not any(math.dist(q,z)<.005 for z in pts):pts.append(q)
    if len(pts)==3:
     # Tip is opposite shortest side; do not rely on PDF path traversal order.
     k=min(range(3),key=lambda i:math.dist(pts[(i+1)%3],pts[(i+2)%3]))
     tip=pts[k];a,b=pts[(k+1)%3],pts[(k+2)%3]
     base=((a[0]+b[0])/2,(a[1]+b[1])/2);dx,dy=tip[0]-base[0],tip[1]-base[1];m=math.hypot(dx,dy)
     arrows.append((tip,(dx/m,dy/m)))
  def exact(a,b,segments):return any((math.dist(a,c)<.055 and math.dist(b,d)<.055) or (math.dist(a,d)<.055 and math.dist(b,c)<.055) for c,d in segments)
  def arrow_at(tip,vec):
   n=math.hypot(*vec);v=(vec[0]/n,vec[1]/n)
   hit=[(q,a) for q,a in arrows if math.dist(tip,q)<.055]
   assert len(hit)==1 and sum(a*b for a,b in zip(v,hit[0][1]))>.98,('arrow tip/direction',tip,hit)
   return {'tip_mm':[round(z,5) for z in hit[0][0]],'direction':[round(z,5) for z in hit[0][1]]}
  # Dimension lines, extension endpoints onto actual section surfaces, arrow orientations.
  # Each witness includes endpoints and both extension attachment coordinates.
  ds=[((45,24),(285,24),(45,45),(285,45)),((31,45),(31,185),(45,45),(45,185)),
   ((372,145),(412,145),(372,124),(412,124)),((492,60),(532,60),(492,78),(532,78)),
   ((360,49),(424,49),(360,77),(424,77)),((480,158),(544,158),(480,125),(544,125)),
   ((321,77),(321,85),(332,77),(360,85)),((581,113),(581,125),(544,113),(572,125)),
   ((310,77),(310,125),(332,77),(332,125))]
  for a,b,c,e in ds:
   assert exact(a,b,thin),('dimension line',a,b)
   for q,t in ((a,c),(b,e)):
    # 2 mm extension past dimension, oriented away from physical attachment.
    v=(q[0]-t[0],q[1]-t[1]);m=math.hypot(*v)
    end=(q[0]+2*v[0]/m,q[1]+2*v[1]/m)
    assert exact(t,end,thin),('dimension extension origin',t,end)
   arrow_at(a,(a[0]-b[0],a[1]-b[1]));arrow_at(b,(b[0]-a[0],b[1]-a[1]))
  assert exact((321,77),(321,62),thin),'actual contiguous dimension continuation for 4±0,1'
  # Mounting dimension deliberately short with arrows outside.
  assert exact((344,207.5),(368,207.5),thin)
  arrow_at((349,207.5),(1,0));arrow_at((363,207.5),(-1,0))
  # Positional leaders from ID to actual feature boundary, plus independent text region.
  s2=math.sqrt(2)
  leads=[((105-32/s2,115-32/s2),(60,79),(75,79),'1'),((225+21/s2,115-21/s2),(267,88),(282,88),'2')]
  # explicit drawing coordinates based on specified physical centers / actual diameter
  for x,y,id,dx,dy in [(69,165,'3',1,-1),(261,165,'4',-1,-1),(69,65,'5',-1,-1),(261,65,'6',1,-1)]:
   bend=(x+dx*13,y+dy*12);end=(bend[0]+(-11 if dx>0 else 11),bend[1]);leads.append(((x+dx*7/s2,y+dy*7/s2),bend,end,id))
  leads.extend([((371.5,124.5),(350,168),(380,168),'0,5±0,1×45°'),((532.5,77.5),(550,60),(575,60),'0,5±0,1×45°')])
  address_evidence=[]
  for q,(tip,bend,end,label) in enumerate(leads):
   assert exact(tip,bend,thin) and exact(bend,end,thin),('leader attachment',label)
   witness=arrow_at(tip,(tip[0]-bend[0],tip[1]-bend[1]))
   address_evidence.append({'label':label,'geometry_address':('seat_1_counterbore_top','seat_2_upper_chamfer','mount_3','mount_4','mount_5','mount_6','seat_1_bottom_chamfer','seat_2_top_chamfer')[q],'leader_mm':[tip,bend,end],**witness})
   assert text((min(bend[0],end[0])-.5,bend[1]-6,max(bend[0],end[0])+.5,bend[1]+.3))==label,('leader text',label)
  for x in (37,293):
   for y in (115,165):
    assert exact((x,y+9),(x,y),thin)
    arrow_at((x,y),(0,-1))
  assert exact((456,293),(456,279),thin);arrow_at((456,279),(0,-1))
  assert exact((420,270.1),(420,275),thin)  # datum apex, not an ordinary dimension arrow
  arrow_at((530,219),(15,25.5));assert exact((515,193.5),(530,219),thin)
  # Two distinct roughness marks on different cylinder walls.
  assert exact((408,112.5),(412,110),thin) and exact((412,110),(404.2,105.5),thin)
  assert exact((496,85.5),(492,88),thin) and exact((492,88),(499.8,92.5),thin)
  # Reopened actual CAD HLR and section paths; independent coordinate mappings.
  functions=[lambda q:(45+2*q[0],185-2*q[1]),lambda q:(80+q[0],225-q[1]),lambda q:(332+2*q[0],125-2*q[2]),lambda q:(332+2*q[0],267-2*q[2])]
  actual=[visible_edges(s,(0,0,1),(1,0,0)),visible_edges(s,(0,0,-1),(1,0,0)),section(s,(0,35,0),(0,1,0)),section(s,(0,10,0),(0,1,0))]
  points=[sample_points(e,f) for e,f in zip(actual,functions)]
  grid={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
  def candidates(q):
   i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for i,group in enumerate(points):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in group),('HLR or cut omitted',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q):
   x,y=map(lambda v:round(v*U*2),q);return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in (-1,0,1) for dx in (-1,0,1))
  for group in points:assert sum(map(ink,group))/len(group)>.97,'raster occlusion'
  for tip,_,_,_ in leads:assert ink(tip),'invisible leader tip'
  return {'datum_orientation':datum_orientation,'table_cells':28,'dimension_line_and_extensions':len(ds),'positional_and_chamfer_leaders':len(leads),'arrow_triangles':len(arrows),'outline_samples':[len(p) for p in points],'BRep_edges':[len(x) for x in actual],'equal_nominal_seats_distinct_fits':True,'addressed_leaders':address_evidence,'coordinate_table_cells':cell_evidence,'seat_fit_bindings':[{'address':'seat_1','requirements_json_pointer':'/seats/0','dimension_mm':[(372,145),(412,145)],'physical_cylinder_end_mm':[(372,124),(412,124)],'fit':'H7','limits_mm':[20,20.021]}, {'address':'seat_2','requirements_json_pointer':'/seats/1','dimension_mm':[(492,60),(532,60)],'physical_cylinder_end_mm':[(492,78),(532,78)],'fit':'H8','limits_mm':[20,20.033]}],'annotation_scope':'fixed_address_evidence_not_full_ocr_dataset','part_group_id':'СПУРВ.0064','split':'unassigned'}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:250])
 raise AssertionError('mutation accepted '+label)
def main():
 step=ROOT/'SPURV-0064.step';pdf=ROOT/'SPURV-0064.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g);neg=[];contrast={};same_words=[]
 from collections import Counter
 def tokens(p):
  with fitz.open(str(p)) as d:return Counter(w[4] for w in d[0].get_text('words'))
 with tempfile.TemporaryDirectory() as d:
  t=Path(d)
  for label in ('entries_swap','depth_swap','axis_shift','diameter_wrong','counterbore_wrong','mount_shift','chamfer_wrong'):
   p=t/(label+'.step');m=make_model(p,label)
   if label in ('entries_swap','depth_swap','axis_shift','mount_shift'):
    delta=cq.importers.importStep(str(p)).val().Volume()-s.Volume();assert abs(delta)<.0001;contrast[label]=delta
   neg.append(reject(lambda:check_model(p),label))
  for label in ('swap_fit','wrong_limit','extra_zero','no_fit_parens','depth_swap','wrong_depth_anchor','swap_ra','rough_wrong_wall','table_swap','tip1_inner','arrow_flip','chamfer_wrong_tip','datum_wrong','ref','general_unscaled','bracket_oversized','general_wrong_value'):
   p=t/(label+'.pdf');render(step,p,label)
   if label in ('swap_fit','depth_swap','swap_ra','table_swap','tip1_inner','arrow_flip','chamfer_wrong_tip','datum_wrong'):
    assert tokens(p)==tokens(pdf),label;same_words.append(label)
   neg.append(reject(lambda:check_pdf(p,s,g),label))
  p=t/'white-mask.pdf'
  with fitz.open(str(pdf)) as d:
   d[0].draw_rect(fitz.Rect(*[v*U for v in (359,76,377,88)]),color=(1,1,1),fill=(1,1,1),overlay=True);d.save(str(p))
  neg.append(reject(lambda:check_pdf(p,s,g),'white_mask_hole'))
  q=copy.deepcopy(R);q['seats'][0]['fit']='H8';neg.append(reject(lambda:validate_passport(q),'wrong requirement revision'))
  old=t/'old_datum_orientation.pdf';render(step,old,'old_datum_orientation');assert tokens(old)==tokens(pdf);same_words.append('old_datum_orientation');neg.append(reject(lambda:check_pdf(old,s,g),'old planar datum apex to contour'))
  masked=t/'masked_datum_triangle.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[v*U for v in (419.05,267.35,419.32,267.7)]),color=None,fill=(1,1,1),overlay=True);doc.save(str(masked))
  neg.append(reject(lambda:check_pdf(masked,s,g),'physical datum base interior masked'))
  same=t/'datum_exact_replay.pdf';render(step,same);assert sha(same)==sha(pdf),'datum exact replay mismatch'

 r={'status':'educational verified only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'same_volume_negative_delta_mm3':contrast,'negative_rejections':neg,'same_text_multiset_rejected':same_words,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
