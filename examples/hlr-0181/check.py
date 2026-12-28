"""Finite actual B-Rep and PDF proof for an authored educational body."""
import hashlib,math,json,re,sys,tempfile,subprocess
from pathlib import Path
import fitz,cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,Rv,T,A,B,mass_contract,U,NAME
from form1_layout import verify_form1
from pdf_roughness_witness import check_general_finish
from pdf_unilateral_deviation import check_unilateral
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
REQ_SHA='c01b6c8d6fd7f926f4076b7f8076eb052d79046cd17a6efdcf1b62d9f06360a1'
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def uniq(vals,t=4e-5):
 out=[]
 for p in vals:
  if not any(eq(p,q,t) for q in out):out.append(p)
 return out
def match(a,b,t=4e-5):return len(a)==len(b) and all(sum(eq(v,w,t) for v in a)==1 for w in b)
S=math.sin(math.pi/12);C=math.cos(math.pi/12);K=S/C
def sec(s,axis,pos):
 point=[0.,0.,0.];point[axis]=pos;normal=[0.,0.,0.];normal[axis]=1.
 op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*point),gp_Dir(*normal)),False);op.Build();assert op.IsDone()
 return cq.Shape.cast(op.Shape())
def vertices(s,axis,pos):
 return uniq([tuple(getattr(v,k) for k in ('X','Y','Z')) for v in sec(s,axis,pos).Vertices()])
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQ_SHA and R['manufacturing_release_allowed'] is False
 val=cq.importers.importStep(str(path)).vals();assert len(val)==1;s=val[0];assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,60,0,38)),'envelope'
 area=lambda w,h,r:w*h-(4-math.pi)*r*r
 body_area=100*38-.5*36**2*K
 v=body_area*60-area(40,16,4)*12-area(36,12,3)*11-math.pi*(4**2*7+3**2*6+4**2*38+5**2*(38-19*K))
 assert near(s.Volume(),v,1e-4),'independent volume'
 outer_pts=[(0,0),(100,0),(100,38-36*K),(64,38),(0,38)]
 rows=[];arcpts=0
 # Real sections through the open pocket, blind hole and untouched gap in each side.
 for y,kind in ((4,'front'),(10,'front'),(13,'front_blind'),(14.5,'front_blind'),(27,'none'),(45,'rear_blind'),(47,'rear_blind'),(51,'rear'),(56,'rear')):
  shape=sec(s,1,y);wires=cq.Wire.combine(shape.Edges());assert len(wires)==(1 if kind=='none' else 2),(y,len(wires))
  actual=[]
  for w in wires:
   box=w.BoundingBox();a=cq.Face.makeFromWires(w).Area();actual.append((box.xmin,box.xmax,box.zmin,box.zmax,a))
  exterior=(0,100,0,38,body_area);expected=[exterior]
  if kind=='front':expected.append((10,50,6,22,area(40,16,4)))
  elif kind=='rear':expected.append((20,56,20,32,area(36,12,3)))
  elif kind=='front_blind':expected.append((26,34,10,18,math.pi*16))
  elif kind=='rear_blind':expected.append((35,41,23,29,math.pi*9))
  assert match(actual,expected,1e-4),('actual pocket section',y,actual)
  # Independently validate true circular arcs, not rounded-rectangle appearance.
  if kind in ('front','rear'):
   x,z,w,h,r=(10,6,40,16,4) if kind=='front' else (20,20,36,12,3)
   inner=next(q for q in wires if near(q.BoundingBox().xmin,x));curves=[e for e in inner.Edges() if e.geomType()=='CIRCLE'];assert len(curves)==4
   corners=[(x+r,z+r),(x+w-r,z+r),(x+w-r,z+h-r),(x+r,z+h-r)]
   got=[]
   for e in curves:
    c=BRepAdaptor_Curve(e.wrapped).Circle();p=c.Location();got.append((p.X(),p.Z(),c.Radius()))
    points=[e.positionAt(i/20) for i in range(21)]
    assert sum(all(abs(math.hypot(a.x-xx,a.z-zz)-r)<1e-5 for a in points) for xx,zz in corners)==1
    arcpts+=len(points)
   assert match(got,[(x,z,r) for x,z in corners]),('actual independent corner radii',kind)
  rows.append({'plane_y':y,'kind':kind,'loop_metrics':actual})
 # Ramp from actual section exterior vertex set, not just envelope/volume.
 shape=sec(s,1,27);outer=cq.Wire.combine(shape.Edges())[0];assert match(uniq([(v.X,v.Z) for v in outer.Vertices()]),outer_pts),'actual open ramp vertices'
 # Actual two cross sections expose independently stopped blind holes.
 expA=[(0,0),(60,0),(60,20),(49,20),(49,32),(60,32),(60,38),(0,38),(0,22),(12,22),(12,18),(19,18),(19,10),(12,10),(12,6),(0,6)]
 expB=[(0,0),(60,0),(60,20),(49,20),(49,23),(43,23),(43,29),(49,29),(49,32),(60,32),(60,38),(0,38),(0,22),(12,22),(12,6),(0,6)]
 cross=[]
 for x,exp in ((30,expA),(38,expB)):
  got=[(y,z) for _,y,z in vertices(s,0,x)];assert match(got,exp),('actual opposing pocket section',x,got);cross.append({'plane_x':x,'vertices_yz':got})
 planes=[];cyl=[]
 for face in s.Faces():
  a=face._geomAdaptor();bb=face.BoundingBox()
  if face.geomType()=='PLANE':
   p=a.Location();d=a.Axis().Direction()
   if abs(d.Y())>.999999 and bb.xmin>5 and bb.xmax<60 and bb.zmin>1 and bb.zmax<35:planes.append((p.Y(),face.Area()))
  elif face.geomType()=='CYLINDER':
   c=a.Cylinder();d=c.Axis().Direction();p=c.Axis().Location()
   if abs(d.Z())>.999999:cyl.append((p.X(),p.Y(),c.Radius(),bb.zmin,bb.zmax))
 assert match(uniq(planes),[(12,area(40,16,4)-math.pi*16),(19,math.pi*16),(49,area(36,12,3)-math.pi*9),(43,math.pi*9)],1e-4),('actual pocket floors and flat blind ends',planes)
 assert match(uniq(cyl),[(12,40,4,0,38),(83,20,5,0,38-(83-5-64)*K)],1e-4),('vertical axes and top cuts',cyl)
 return s,{'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':v,'actual_side_sections':rows,'actual_corner_samples':arcpts,'actual_two_cross_sections':cross,'floor_plane_areas':planes,'vertical_cylinders':uniq(cyl)}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0
 return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
_V={}
def checked_views(s):
 k=id(s)
 if k not in _V:_V[k]=(s,views(s))
 return _V[k][1]
def check_pdf(path,s,geo):
 rough=check_general_finish(path)
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0]
  st=verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s));assert '9' in st['fields_checked']
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
  pairs=[((153,45,167,53),'100±0,1'),((116,67,132,74),'64±0,1'),((29,126,37,138),'38±0,1'),((29,263,37,277),'60±0,1'),((283,124,300,134),'15°±0,2°'),((360,193,380,205),'А-А'),((510,193,530,205),'Б-Б'),((429,75,441,86),'В'),((282,237,299,246),'Ra1,6'),((548,198,566,207),'Ra3,2'),((54,109,60,116),'К1'),((392,88,399,95),'К2'),((162,113,166,120),'3'),((494,93,498,100),'4'),((104,224,107,231),'1'),((253,263,257,270),'2'),((111,191,119,203),'А'),((111,336,119,348),'А'),((147,191,154,203),'Б'),((147,336,154,348),'Б'),((251,187,259,199),'В')]
  # Each coordinate/diameter/depth in its own cell, including equal-valued but different holes.
  for j,row in enumerate((('Карман','X±0,1','Z±0,1','L±0,1','H±0,1','R±0,1','Гл.±0,1'),('К1','10','6','40','16','4','12'),('К2','20','20','36','12','3','11'))):
   for i,t in enumerate(row):
    x0,x1=(310,336,366,396,427,458,488,518)[i:i+2];pairs.append(((x0,34+12*j,x1,46+12*j),t))
  for j,row in enumerate((('Поз.','X±0,1','Y/Z±0,1','⌀','Гл.±0,1','Поверхность'),('1','12','40','⌀8+0,1','—','Верх'),('2','83','20','⌀10+0,1','—','Скос'),('3','30','14','⌀8+0,1','7','К1'),('4','38','26','⌀6+0,1','6','К2'))):
   for i,t in enumerate(row):
    x0,x1=(27,47,83,125,166,205,268)[i:i+2];pairs.append(((x0,357+11*j,x1,368+11*j),t))
  for box,v in pairs:assert txt(box)==v,('addressed text',box,txt(box),v)
  tt=txt((404,296,588,357));assert all(t in tt for t in ('К1отпереднего,К2отзаднеготорца.','По4радиусавкаждомкармане;глубиныпоY.','Отв.1,2сквозные,XиYотлевогоипереднеготорцов.','Оси нормальны подошве.'.replace(' ',''),'Отв.3,4поY,дноплоское;','X,Zотлевоготорцаиподошвы,глубиныотднаК1,К2.','Кромкипритупитьдо0,2мм.','Учебноезадание.Недляпроизводства.')),'actual TT authority'
  thick=[];thin=[];arrows=[];curves=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
    pts=[tuple(v/U for v in x[1]) for x in dr['items'] if x[0]=='l']
    if len(pts)>=3:arrows.append(pts)
   for x in dr['items']:
    if x[0]=='l' and w>=.18:(thick if w>=.55 else thin).append((tuple(v/U for v in x[1]),tuple(v/U for v in x[2])))
    if x[0]=='c' and abs(w-.22)<.003:curves.append([tuple(v/U for v in z) for z in x[1:]])
  def exact(a,b,seg):return any((eq(a,c,.025) and eq(b,d,.025)) or (eq(a,d,.025) and eq(b,c,.025)) for c,d in seg)
  def arrow(t,d):
   n=math.hypot(*d);d=tuple(v/n for v in d)
   assert any(any(eq(t,q,.025) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('actual arrow',t,d)
  dims=[((60,52),(260,52)),((60,73),(188,73)),((35,94),(35,170)),((35,210),(35,330))]
  for a,b in dims:
   assert exact(a,b,thin);dx,dy=b[0]-a[0],b[1]-a[1];arrow(a,(-dx,-dy));arrow(b,(dx,dy))
  for a,b in [((60,170),(260,170)),((335,170),(535,170)),((60,330),(188,330)),((188,330),(260,330)),((310,290),(430,290)),((460,290),(580,290))]:assert exact(a,b,thick),'actual paper scale 2:1'
  for x in (120,136):
   for y in (203,334):arrow((x,y),(-1,0));assert exact((x,y-2.5),(x,y+2.5),thick)
  arrow((246,203),(0,1))
  for tip,bend in [(F((14-4/math.sqrt(2),18+4/math.sqrt(2))),(65,115)),(Rv((-(53+3/math.sqrt(2)),29+3/math.sqrt(2))),(405,94)),(F((30,14)),None)]:
   if bend:assert exact(tip,bend,thin);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  for fn,x,y,d,bend in ((F,30,14,8,(154,119)),(Rv,-38,26,6,(486,99)),(T,12,40,8,(98,230)),(T,83,20,10,(246,269))):
   cx,cy=fn((x,y));tip=(cx+d/math.sqrt(2),cy-d/math.sqrt(2));assert exact(tip,bend,thin);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  for tip,bend,end in [(A((12,20)),(302,246),(279,246)),(B((49,30.5)),(584,207),(545,207))]:
   assert exact(tip,bend,thin) and exact(bend,end,thin);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
   x,y=end
   for a,b in [((x-2.5,y-4),(x,y)),((x,y),(x+4.5,y-7.8)),((x+4.5,y-7.8),(x+24,y-7.8))]:assert exact(a,b,thin),'actual local roughness dimensions'
  x0,y0=F((100,38-36*K));r=23;pa=(x0+r,y0);pb=(x0+r*C,y0+r*S)
  assert exact((x0,y0),(x0+29,y0),thin) and exact((x0,y0),(x0+29*C,y0+29*S),thin)
  arc=[c for c in curves if (eq(c[0],pa,.025) and eq(c[-1],pb,.025)) or (eq(c[0],pb,.025) and eq(c[-1],pa,.025))];assert len(arc)==1,'physical angle arc'
  arrow(pa,(0,-1));arrow(pb,(-S,C))
  for cols,ys in [((310,336,366,396,427,458,488,518),(34,46,58,70)),((27,47,83,125,166,205,268),(357,368,379,390,401,412))]:
   for x in cols:assert exact((x,ys[0]),(x,ys[-1]),thin)
   for y in ys:assert exact((cols[0],y),(cols[-1],y),thin)
  spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
  dim=next(v['size'] for v in spans if v['text']=='100±0,1');labs=[v for v in spans if v['text'] in ('А-А','Б-Б','А','Б','В')]
  assert len(labs)==8 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual view label height'
  # Exact independently addressed unilateral printed stacks, not textual blob.
  stack=[]
  for j,nom in enumerate(('⌀8','⌀10','⌀8','⌀6'),1):
   candidates=[sp for sp in spans if sp['text']==nom and near(sp['origin'][1]/U,357+11*j+7,.03)];assert len(candidates)==1,'hole nominal address'
   pt=tuple(v/U for v in candidates[0]['origin']);stack.append(check_unilateral(p,nom,pt,'+0,1',(1,0),upper=True))
  f,r,t,a,b=checked_views(s);assert len(closed_loops(a['section']))==len(closed_loops(b['section']))==1
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
     for i in range(n):
      v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
   return out
  points=[samples(f['sharp']+f['silhouette'],F),samples(r['sharp']+r['silhouette'],Rv),samples(t['sharp']+t['silhouette'],T),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(b['section']+b['full']['sharp']+b['full']['silhouette'],B)]
  grid={}
  for a,b in thick:
   for i in range(math.floor(min(a[0],b[0])/5),math.floor(max(a[0],b[0])/5)+1):
    for j in range(math.floor(min(a[1],b[1])/5),math.floor(max(a[1],b[1])/5)+1):grid.setdefault((i,j),[]).append((a,b))
  def cand(q):
   i,j=map(lambda x:math.floor(x/5),q);return [r for u in (-1,0,1) for v in (-1,0,1) for r in grid.get((i+u,j+v),())]
  for j,pp in enumerate(points):assert pp and all(any(dist(q,a,b)<.06 for a,b in cand(q)) for q in pp),('physical HLR vector',j)
  pix=p.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*3) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<160 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  for pp in points:assert sum(map(ink,pp))/len(pp)>.965,'raster HLR and section'
  wall=[B((43,23+(29-23)*i/40)) for i in range(1,40)];assert sum(map(ink,wall))/len(wall)>.96,'visible actual rear blind floor'
  def frac(box):
   z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
  for box in ((350,225,385,240),(385,265,420,280),(480,221,515,236),(520,265,550,280)):assert .025<frac(box)<.30,('actual material hatch',box)
  for box in ((314,251,330,274),(338,256,345,266),(412,230,426,245),(466,251,480,274),(549,238,554,241),(562,230,575,246)):assert frac(box)<.03,('section pocket void',box,frac(box))
  return {'stamp_ok':True,'real_hlr_samples':[len(p) for p in points],'actual_rear_floor_raster_samples':len(wall),'dimension_lines_checked':len(dims),'pocket_table_cells':21,'hole_table_cells':30,'actual_angle_arc':True,'actual_letter_height_ratio':2,'unilateral_stacks':stack,'roughness_size_and_stroke':rough}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return(label,str(e)[:250])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0181.step';pdf=ROOT/'SPURV-0181.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
 if '--smoke' in sys.argv:print(json.dumps({'geometry':g,'pdf':e},ensure_ascii=False,indent=2));return
 neg=[];deltas={}
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td)
  for label in ('body_x','body_y','body_height','ramp_start','ramp_angle','front_x','front_z','front_width','front_height','front_radius','front_depth','rear_x','rear_z','rear_width','rear_height','rear_radius','rear_depth','vertical1_d','vertical2_d','vertical1_shift','vertical2_shift','blind3_d','blind4_d','blind3_depth','blind4_depth','blind3_shift','blind4_shift','reversed_radii'):
   p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label));print('rejected STEP',label,flush=True)
  for label in ('body_x','body_y','height','ramp_start','ramp_angle','angle_arc','front_id','blind_address','cut_direction','small_label','rear_level','rear_depth','hole4_z','hole_tolerance','front_Ra','general_wrong_value','general_unscaled','bracket_oversized','hatch_A','hatch_B'):
   p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label));print('rejected PDF',label,flush=True)
  p=tmp/'blind-floor-mask.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[q*U for q in (544,233,548,243)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
  neg.append(reject(lambda:check_pdf(p,s,g),'physical rear blind floor mask'))
  p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes()
  t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True,timeout=60);check_model(t)
  norm=lambda p:re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
  assert norm(t)==norm(step),'repro STEP except timestamp'
 out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
