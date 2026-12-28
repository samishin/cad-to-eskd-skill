"""Finite independent actual B-Rep and PDF witness for the authored educational profile."""
import hashlib,math,json,re,sys,tempfile,subprocess
from pathlib import Path
import fitz,cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,A,B,mass_contract,U,NAME
from form1_layout import verify_form1
from pdf_roughness_witness import check_general_finish
from pdf_unilateral_deviation import check_unilateral
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
REQ_SHA='77f276beda2d2780da6e6e6d246cfb62f09fc6f0fcde16677c1f34377873fa44'
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def uniq(vals,t=4e-5):
 out=[]
 for p in vals:
  if not any(eq(p,q,t) for q in out):out.append(p)
 return out
S=math.sin(math.pi/12);C=math.cos(math.pi/12);T=S/C;z0=18+32*T
# Independent math, no imported geometry map.
UV=((-5,0),(5,0),(8,7),(-10,7))
def q(u,v):return(32+C*u+S*v,z0+S*u-C*v)
def section(s,axis,pos):
 point=[0.,0.,0.];point[axis]=pos;normal=[0.,0.,0.];normal[axis]=1.
 op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*point),gp_Dir(*normal)),False);op.Build();assert op.IsDone()
 shape=cq.Shape.cast(op.Shape());return uniq([tuple(getattr(v,k) for k in ('X','Y','Z')) for v in shape.Vertices()])
def match(a,b):return len(a)==len(b) and all(sum(eq(v,w) for v in a)==1 for w in b)
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQ_SHA and R['manufacturing_release_allowed'] is False
 val=cq.importers.importStep(str(path)).vals();assert len(val)==1;s=val[0];assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,64,0,80,0,18+64*T)),'envelope and incline'
 # Exact independent solid volume: wedge minus prismatic profile and vertical-hole area integral.
 v=64*80*(18+32*T)-49*7*(10+18)/2-math.pi*3.5**2*((18+12*T)+(18+53*T))
 assert near(s.Volume(),v,1e-4),'analytic volume'
 # Match signed points of actual CAD on three sections of the same inclined recess.
 exp=[(0,0),(64,0),(64,18+64*T),q(5,0),q(8,7),q(-10,7),q(-5,0),(0,18)]
 rows=[]
 for y in (16.1,40,64.1):
  a=section(s,1,y)
  # Last sample may be near hole? y64.1 below hole2 range64.5, first 16.1 above hole1 max15.5.
  actual=[(x,z) for x,_,z in a]
  assert match(actual,exp),('actual inclined profile',y,actual)
  # Inverse transformation independent of input and actual CAD feature type.
  verts=[min(actual,key=lambda p:math.dist(p,q(*uv))) for uv in UV]
  measured=[((x-32)*C+(z-z0)*S,(x-32)*S-(z-z0)*C) for x,z in verts]
  assert match(measured,UV),('true local U,V',measured)
  rows.append({'plane_y':y,'uv_vertices':measured})
 for y in (15.8,73):
  a=[(x,z) for x,_,z in section(s,1,y)];assert match(a,[(0,0),(64,0),(64,18+64*T),(0,18)]),'stopped ends'
 # Independent section through x=32 with true vertical apparent depth.
 zz=z0-7/C;long=[(0,0),(80,0),(80,z0),(65,z0),(65,zz),(16,zz),(16,z0),(0,z0)]
 actual=[(y,z) for _,y,z in section(s,0,32)]
 assert match(actual,long),('actual longitudinal stopped section',actual)
 cyl=[];endplanes=[]
 for f in s.Faces():
  a=f._geomAdaptor()
  if f.geomType()=='CYLINDER':
   c=a.Cylinder();d=c.Axis().Direction();p=c.Axis().Location();bb=f.BoundingBox();assert abs(d.Z())>.999999,'mounting axis'
   cyl.append((p.X(),p.Y(),c.Radius(),bb.zmin,bb.zmax))
  elif f.geomType()=='PLANE':
   pp=a.Pln();p=pp.Location();d=pp.Axis().Direction();bb=f.BoundingBox()
   if abs(d.Y())>.999999 and bb.xmin>15 and bb.xmax<50:endplanes.append((p.Y(),f.Area()))
 assert match(uniq(cyl),[(x,y,3.5,0,18+(x+3.5)*T) for x,y in ((12,12),(53,68))]),('actual cylinder addresses',cyl)
 assert match(uniq(endplanes),[(16,98),(65,98)]),('actual stationary end walls',endplanes)
 return s,{'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':v,'actual_uv_sections':rows,'longitudinal_vertices':actual,'mounting_cylinders':uniq(cyl),'actual_stopped_end_wall_areas':endplanes}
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
  pairs=[((142,39,156,46),'64±0,1'),((42,138,49,152),'80±0,1'),((110,238,124,245),'32±0,1'),((518,62,536,70),'15°±0,2°'),((297,143,304,156),'18±0,1'),((95,338,108,345),'16±0,1'),((159,353,173,361),'49±0,1'),((400,114,415,124),'Ra1,6'),((386,39,427,51),'А-А(2,5:1)'),((157,252,174,264),'Б-Б'),((128,177,131,184),'1'),((213,65,216.5,72),'2'),((366,82,370,89),'1'),((440,72,445,79),'2'),((464,123,469,130),'3'),((358,135,363,142),'4'),((414,96,419,104),'U'),((400,106,405,113),'V')]
  for i,t in enumerate(('Точка','U±0,05','V±0,05','Примечание')):
   x0,x1=(326,366,423,480,555)[i:i+2];pairs.append(((x0,198,x1,211),t))
  for j,row in enumerate((('1','-5','0','Устье'),('2','+5','0','Устье'),('3','+8','7','Дно'),('4','-10','7','Дно'))):
   for i,t in enumerate(row):
    x0,x1=(326,366,423,480,555)[i:i+2];pairs.append(((x0,211+13*j,x1,224+13*j),t))
  for j,row in enumerate((('Поз.','X±0,1','Y±0,1','⌀'),('1','12','12','⌀7+0,15'),('2','53','68','⌀7+0,15'))):
   for i,t in enumerate(row):
    x0,x1=(270,291,325,360,397)[i:i+2];pairs.append(((x0,279+13*j,x1,292+13*j),t))
  for box,v in pairs:assert txt(box)==v,('addressed text',box,txt(box),v)
  tt=txt((404,298,588,357));assert all(t in tt for t in ('ОсиU,V:Uвдольнаклона,Vвнутрь;начало','нанаклоннойповерхностиприX=32мм.','Пазостановленный;профильнеизмененпоY.','XиYотверстийотлевогоипереднеготорцов.','Отверстиясквозные,осинормальныподошве.','Кромкипритупитьдо0,2мм.','Учебноезадание.Недляпроизводства.')),'actual TT authority'
  stack=[check_unilateral(p,'⌀7',(372.34239,y),'+0,15',(1,0),upper=True) for y in (300,313)]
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
  dims=[((85,45),(213,45)),((48,65),(48,225)),((85,244),(149,244)),((303,127),(303,172)),((85,344),(117,344)),((117,359),(215,359))]
  assert exact((85,225),(213,225),thick) and exact((326,172),(486,172),thick) and exact((85,330),(245,330),thick),'actual paper scales 2, 2.5, 2'
  for a,b in dims:
   assert exact(a,b,thin);dx,dy=b[0]-a[0],b[1]-a[1];arrow(a,(-dx,-dy));arrow(b,(dx,dy))
  for x in (78,220):arrow((x,145),(0,-1));assert exact((x-2.5,145),(x+2.5,145),thick)
  for y in (58,232):arrow((149,y),(-1,0));assert exact((149,y-2.5),(149,y+2.5),thick)
  for uv,bend in zip(UV,((375,88),(435,78),(458,129),(367,141))):
   tip=A(q(*uv));assert exact(tip,bend,thin);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  for n,(x,y) in enumerate(((12,12),(53,68)),1):
   x0,y0=F((x,y));tip=(x0+7/math.sqrt(2),y0-7/math.sqrt(2));bend=(x0+17,y0-18)
   assert exact(tip,bend,thin);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  o=A(q(0,0));up=(o[0]+10*C,o[1]-10*S);vp=(o[0]+7*S,o[1]+7*C)
  assert exact(o,up,thin) and exact(o,vp,thin);arrow(up,(C,-S));arrow(vp,(S,C))
  x0,y0=A((64,18+64*T));r=32;pa=(x0+r,y0);pb=(x0+r*C,y0-r*S)
  assert exact((x0,y0),(x0+40,y0),thin) and exact((x0,y0),(x0+40*C,y0-40*S),thin)
  arc=[c for c in curves if eq(c[0],pa,.025) and eq(c[-1],pb,.025)];assert len(arc)==1,'physical angular arc and sweep'
  assert near(arc[0][1][0],pa[0],.025) and arc[0][1][1]<pa[1],'real arc tangent'
  arrow(pa,(0,1));arrow(pb,(-S,-C))
  # All table cell boundaries and real local roughness rotated with floor.
  for cols,ys in [((326,366,423,480,555),(198,211,224,237,250,263)),((270,291,325,360,397),(279,292,305,318))]:
   for x in cols:assert exact((x,ys[0]),(x,ys[-1]),thin)
   for y in ys:assert exact((cols[0],y),(cols[-1],y),thin)
  rt=A(q(-5,7));P=lambda a,b:(rt[0]+a*C-b*S,rt[1]-a*S-b*C)
  for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8)),((4.5,7.8),(24,7.8))]:assert exact(P(*a),P(*b),thin),'actual inclined Ra symbol'
  spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
  dim=next(v['size'] for v in spans if v['text']=='64±0,1');labs=[v for v in spans if v['text'] in ('А-А (2,5:1)','Б-Б','А','Б')]
  assert len(labs)==6 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual view label height'
  f,a,b=checked_views(s);assert len(closed_loops(a['section']))==len(closed_loops(b['section']))==1
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
     for i in range(n):
      v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
   return out
  points=[samples(f['sharp']+f['silhouette'],F),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(b['section']+b['full']['sharp']+b['full']['silhouette'],B)]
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
  floor=[A(q(-10+18*i/60,7)) for i in range(1,60)];assert sum(map(ink,floor))/len(floor)>.96,'visible actual profile floor'
  def frac(box):
   z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
  for box in ((350,143,380,160),(451,140,471,160),(95,287,110,310),(220,292,235,310),(140,306,200,320)):
   assert .025<frac(box)<.30,('actual material hatch',box)
  for box in ((394,112,398,117),(145,282,200,287)):
   assert frac(box)<.03,('section recess void',box,frac(box))
  return {'stamp_ok':True,'real_hlr_samples':[len(p) for p in points],'actual_floor_raster_samples':len(floor),'dimension_lines_checked':len(dims),'local_coordinate_vertices':4,'numbered_holes':2,'actual_angular_arc':True,'actual_letter_height_ratio':2,'unilateral_stacks':stack,'roughness_size_and_stroke':rough}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return(label,str(e)[:250])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0171.step';pdf=ROOT/'SPURV-0171.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
 if '--smoke' in sys.argv:print(json.dumps({'geometry':g,'pdf':e},ensure_ascii=False,indent=2));return
 neg=[];deltas={}
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td)
  for label in ('body_x','body_y','left_height','slope','slot_origin','slot_start','slot_end','throat_left','throat_right','floor_right','floor_left','floor_slope','depth','equal_foot','hole1_x','hole2_y','hole_diameter'):
   p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label));print('rejected STEP',label,flush=True)
  for label in ('body_x','body_y','slot_origin','slope','angle_arc','uv_reverse','left_height','slot_start','slot_length','cut_direction','small_label','scale_caption','vertex_address','vertex_3','hole_label','hole_y','hole_tol','local_Ra','general_wrong_value','general_unscaled','bracket_oversized','hatch_A','hatch_B'):
   p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label));print('rejected PDF',label,flush=True)
  p=tmp/'floor-mask.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[q*U for q in (416,118,426,124)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
  neg.append(reject(lambda:check_pdf(p,s,g),'physical floor mask'))
  p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes()
  t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True,timeout=60);check_model(t)
  norm=lambda p:re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
  assert norm(t)==norm(step),'repro STEP except timestamp'
 out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
