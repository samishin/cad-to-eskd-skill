"""Independent nominal B-Rep feature/address contract and actual vector/raster PDF audit."""
from pathlib import Path
import math,re,hashlib,json,tempfile
import cadquery as cq,fitz
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,front,top,A,B,C,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
def check_model(path):
 assert sha(ROOT/'requirements.json')=='ec868d4df764cb65dba59c453756a4a3c9d8f7a58fe9f50abe56dc22fecbbff4','requirements revision'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1,'one transfer root';s=roots[0];assert s.isValid() and len(s.Solids())==1,'one valid solid';b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,110,0,68,0,34)),'bounds'
 cyl=[];cones=[];planes=[]
 for f in s.Faces():
  g=f.geomType();q=f._geomAdaptor();b=f.BoundingBox()
  if g=='CYLINDER':
   c=q.Cylinder();d=c.Axis().Direction();lo=c.Axis().Location()
   if abs(d.Z())>.999999:cyl.append((2,c.Radius(),lo.X(),lo.Y(),b.zmin,b.zmax))
   elif abs(d.Y())>.999999:cyl.append((1,c.Radius(),lo.X(),lo.Z(),b.ymin,b.ymax))
   else:raise AssertionError('unexpected cylinder axis')
  elif g=='CONE':c=q.Cone();cones.append((math.degrees(c.SemiAngle()),*c.Apex().Coord()))
  elif g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
  else:raise AssertionError('unexpected face type')
 ex=[(2,5,25,34,16,22),(2,5,85,34,16,22),(1,2.5,55,19,.5,29),(1,4,95,13,.5,18)]
 assert len(cyl)==4 and all(eq(a,b) for a,b in zip(sorted(cyl),sorted(ex))),'groove end/bore radius, centre, depth or address'
 ce=[(45,55,3,19),(45,95,4.5,13),(59,95,18+4/math.tan(math.radians(59)),13)]
 assert len(cones)==3 and all(eq(a,b) for a,b in zip(sorted(cones),sorted(ce))),'chamfer/conical bottom address or angle'
 target=[(0,110,0,10,34,34),(0,110,10,18,29,29),(0,110,18,50,22,22),(0,110,50,58,26,26),(0,110,58,68,34,34),(0,110,10,10,29,34),(0,110,18,18,22,29),(0,110,50,50,22,26),(0,110,58,58,26,34),(20,90,29,39,16,16),(25,85,29,29,16,22),(25,85,39,39,16,22),(0,110,0,68,0,0)]
 for p in target:assert any(eq(q,p) for q in planes),('step or groove plane missing',p)
 # These probes are not used in model generation: distinguish communication, blind floor, closed ends and base.
 void=[(55,y,19) for y in (1,9,20,28,29.5,34,38)]+[(95,y,13) for y in (1,16,20.3)]+[(55,34,18)]
 material=[(55,40,19),(95,20.6,13),(10,34,19),(100,34,19),(55,34,15),(55,27,15)]
 assert all(not s.isInside(cq.Vector(*p),1e-6) for p in void),'open passage or blind void obstructed';assert all(s.isInside(cq.Vector(*p),1e-6) for p in material),'groove end, blind cone, floor or opposite wall broken'
 vol=110*68*34-110*(8*5+32*12+8*8)-(60*10+math.pi*25)*6-math.pi*(2.5**2*29+4**2*18+4**3/(3*math.tan(math.radians(59))))
 for rr in (2.5,4):vol-=math.pi*.5*((rr*rr+rr*(rr+.5)+(rr+.5)**2)/3-rr*rr)
 assert near(vol,s.Volume(),1e-3),'analytic volume'
 f,t,a,b,c=views(s);assert [len(x['section']) for x in (a,b,c)]==[8,22,19] and [len(x['full']['sharp']) for x in (a,b,c)]==[17,26,22],'full cut topology'
 assert [len(closed_loops(x['section'])) for x in (a,b,c)]==[1,2,1],'cut material loops'
 return s,{'faces':len(s.Faces()),'cylinders':cyl,'cones':cones,'checked_planes':len(target),'void_probes':void,'solid_probes':material,'volume_mm3':s.Volume(),'formula_mm3':vol,'section_edges':[8,22,19],'full_section_edges':[17,26,22]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo):
 from datum_orientation_gate import check as check_planar_datum
 datum_orientation=check_planar_datum(path,517,135,'А',9)
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];stamp=verify_form1(p,page_format='А2',designation='СПУРВ.0088',name='Корпус направляющей',scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
  norm=re.sub(r'\s+','',p.get_text());must=['А-А','Б-Б','В-В','110±0,2','34±0,2','68±0,2','32±0,1','8±0,1','10±0,1','20±0,1','70±0,1','34±0,1','2×R5*','6±0,1','⌀5±0,1','⌀8±0,1','0,5±0,1×45°','18±0,1','118°±1°','Ra1,6','Ra3,2','Ra6,3','0,05','Учебноезадание.Недляпроизводства.','Отверстие1довыходавканавку(Б-Б).']
  assert all(q in norm for q in must),[q for q in must if q not in norm]
  assert txt((435,42,456,53))=='А-А' and txt((392,154,414,166))=='Б-Б' and txt((392,247,414,259))=='В-В','section labels'
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()]
  dcap=next(v for t,v in texts if t=='110±0,2');scaps=[next(v for t,v in texts if t==label) for label in ('А-А','Б-Б','В-В')]
  assert all(abs(v/dcap-2)<.01 for v in scaps),'section letters must have double dimension cap-height'
  tracecaps=[v for t,v in texts if t in ('А','Б','В') and v>5.5];assert len(tracecaps)==6 and all(abs(v/dcap-2)<.01 for v in tracecaps),'section trace letters must have double cap-height'
  assert txt((170,72,194,81))=='1' and txt((250,80,273,89))=='2','front bore addresses'
  assert txt((438,151,444,175))=='8±0,1','right step depth address'
  assert txt((357,151,364,175))=='5±0,1','left step depth address'
  assert txt((560,85,566,108))=='6±0,1','groove depth address'
  assert txt((333,336,374,346))=='18±0,1','blind cylinder depth address'
  assert txt((378,171,385,202))=='12±0,1','central step depth address'
  assert txt((540,400,588,414))=='','graph9 blank'
  assert txt((436,71,463,83))=='Ra3,2','groove roughness target';assert txt((301,61,329,73))=='Ra1,6','guide roughness target'
  assert txt((500,341,555,354))=='','unused area'
  cols=[26,65,123,181,239,296];ys=[363,373,383,393];rows=[('Отв.','X±0,1','Z±0,1','Размеры','Окончание'),('1','55','19','см.Б-Б','Вканавку'),('2','95','13','см.В-В','Глухое')]
  def visible_text(rect):
   clip=fitz.Rect(*[q*U for q in rect]);words=p.get_text('words',clip=clip);assert words,('text absent',rect)
   for w in words:
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*w[:4]),colorspace=fitz.csGRAY,alpha=False);assert any(x<150 for x in pix.samples),('text masked',w[4],rect)
  for j,row in enumerate(rows):
   for i,v in enumerate(row):
    box=(cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3);assert txt(box)==v,('coordinate table',j,i);visible_text(box)
  for box in [(283,172,314,181),(283,274,315,283),(438,151,444,175),(357,151,364,175),(560,85,566,108),(333,336,374,346),(378,171,385,202)]:visible_text(box)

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
  for tip,direction in [((48,262),(0,-1)),((278,262),(0,-1)),((163,184),(-1,0)),((163,336),(-1,0)),((243,184),(-1,0)),((243,336),(-1,0))]:arrow_at(tip,direction)
  rt=math.sqrt(2);leads=[(front((55+3/rt,19+3/rt)),(178,81)),(front((95+4.5/rt,13+4.5/rt)),(257,89)),(top((85+5/rt,34+5/rt)),(247,240)),(A((36,16)),(435,83)),(A((7,22)),(327,73)),((355,91),(358,79)),(B((9,21.5)),(310,181)),(B((.25,21.75)),(317,226)),(C((8,17)),(311,283))]
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  dims=[((53,44),(273,44)),((33,67),(33,135)),((30,194),(30,330)),((42,214),(42,230)),((42,230),(42,294)),((42,294),(42,310)),((42,310),(42,330)),((53,349),(93,349)),((93,349),(233,349)),((286,262),(286,330)),((157,252),(157,272)),((566,91),(566,103)),((385,175),(385,199)),((335,346),(371,346))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  for x,a,b in [(363,175,185),(443,175,191)]:assert exact((x,a-6),(x,b+6),thin),'small dimension extension';arrow_at((x,a),(0,1));arrow_at((x,b),(0,-1))
  assert exact((517,138.1),(517,144),thin),'datum A link';assert exact((358.5,65),(358,79),thin),'frame link'
  # Actual vector HLR edges and corresponding printed pixels, 5 viewpoints.
  f,t,a,b,c=views(s);fs=[f,t,a['full'],b['full'],c['full']]
  def sampled(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(fs,[front,top,A,B,C])];grid={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
  def candidates(q):i,j=map(lambda x:math.floor(x/5),q);return [s for u in (-1,0,1) for v in (-1,0,1) for s in grid.get((i+u,j+v),())]
  for i,points in enumerate(allpts):assert all(any(dist(q,a,b)<.06 for a,b in candidates(q)) for q in points),('true projected edge missing',i)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in allpts:assert sum(map(ink,pp))/len(pp)>.97,'raster contour'
  def frac(x,y):return sum(ink((x+i*.4,y+j*.4),0) for i in range(10) for j in range(10))/100
  for x,y in [(340,119),(500,120),(355,225),(440,226),(350,320)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(445,95),(360,201.1),(404,203),(350,300.5)]:assert frac(x,y)<.055,('void hatched',x,y)
  crosses=[check_cross(p,front((x,z))) for x,z in [(55,19),(95,13)]];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'datum_orientation':datum_orientation,'true_HLR_samples':[len(q) for q in allpts],'dimension_lines':len(dims)+2,'leader_addresses':len(leads),'centre_crosses':2,'table_cells':15,'stamp':stamp,'section_letter_cap_height_mm':scaps,'dimension_cap_height_mm':dcap,'trace_letters_double_height':True}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0088.step';pdf=ROOT/'SPURV-0088.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td)
  for label in ('step_swap','step_boundary','groove_shift','groove_y','groove_depth','groove_open','communicating_shift','communicating_blind','blind_depth','blind_axis','chamfer','tip_angle'):
   p=tmp/(label+'.step');m=make_model(p,label);volumes[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label))
  for label in ('removed_A','removed_B','removed_C','caption','small_section_letters','swapped_addresses','groove_len','reverse_A','groove_depth','groove_ra','step_depth','comm_dia','blind_depth','coord','blind_as_open'):
   p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label))
  for name,box in [('masked_hatch',(338,117,345,125)),('masked_table_address',(146,385,158,391)),('fake_org',None),('fake_divider',None)]:
   p=tmp/(name+'.pdf')
   with fitz.open(str(pdf)) as doc:
    if box:doc[0].draw_rect(fitz.Rect(*[q*U for q in box]),color=(1,1,1),fill=(1,1,1),overlay=True)
    elif name=='fake_org':doc[0].insert_text((559*U,410*U),'FALSE ORG',fontsize=8)
    else:doc[0].draw_line((559*U,400*U),(559*U,415*U),width=.30*U)
    doc.save(str(p))
   neg.append(reject(lambda:check_pdf(p,s,g),name))
  regen=tmp/'regen.step';regenpdf=tmp/'regen.pdf';make_model(regen);q,g2=check_model(regen);render(regen,regenpdf);check_pdf(regenpdf,q,g2);assert abs(q.Volume()-s.Volume())<1e-6 and sha(regenpdf)==sha(pdf),'reproducibility'
  recheck={'pdf_byte_identical':True,'step_byte_identical':sha(regen)==sha(step),'step_semantically_rechecked':True,'regenerated_step_sha256':sha(regen)}
  old=tmp/'old_datum_orientation.pdf';render(step,old,'old_datum_orientation');neg.append(reject(lambda:check_pdf(old,s,g),'old planar datum apex to contour'))
  masked=tmp/'masked_datum_triangle.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[v*U for v in (516.05,135.35,516.32,135.7)]),color=None,fill=(1,1,1),overlay=True);doc.save(str(masked))
  neg.append(reject(lambda:check_pdf(masked,s,g),'physical datum base interior masked'))
  same=tmp/'datum_exact_replay.pdf';render(step,same);assert sha(same)==sha(pdf),'datum exact replay mismatch'
 report={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':volumes,'reproducibility':recheck,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
