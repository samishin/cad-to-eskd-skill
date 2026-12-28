"""Independent actual circle/section geometry + PDF witnesses."""
import hashlib,math,json,re,sys,tempfile,subprocess
from pathlib import Path
import fitz,cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,B,A,C,mass_contract,U,NAME
from form1_layout import verify_form1
from pdf_roughness_witness import check_general_finish
from pdf_unilateral_deviation import check_unilateral
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
REQ_SHA='3d58e835664529a6ce997ea843882efd6cfa0a58f0be0f5a26f821e67c8bb433'
def near(a,b,t=4e-5):return abs(a-b)<t
def eq(a,b,t=4e-5):return len(a)==len(b) and all(near(x,y,t) for x,y in zip(a,b))
def uniq(vals,t=4e-5):
 out=[]
 for p in vals:
  if not any(eq(p,q,t) for q in out):out.append(p)
 return out
def match(a,b,t=4e-5):return len(a)==len(b) and all(sum(eq(v,w,t) for v in a)==1 for w in b)
def sec(s,axis,pos):
 point=[0.,0.,0.];point[axis]=pos;normal=[0.,0.,0.];normal[axis]=1.
 op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*point),gp_Dir(*normal)),False);op.Build();assert op.IsDone();return cq.Shape.cast(op.Shape())
def vertices(s,axis,pos):return uniq([tuple(getattr(v,k) for k in ('X','Y','Z')) for v in sec(s,axis,pos).Vertices()])
Q=30*math.sqrt(3);centers=[(-30,0),(30,0),(0,Q)]
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQ_SHA and R['manufacturing_release_allowed'] is False
 val=cq.importers.importStep(str(path)).vals();assert len(val)==1;s=val[0];assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(-30,30,Q-60,Q,0,12)),'envelope'
 area=.5*(math.pi-math.sqrt(3))*60**2;v=area*12-math.pi*((36+9+6.25)*12+(100-36)*4)
 assert near(s.Volume(),v,1e-4),'independent volume'
 rows=[];sample_count=0
 # two different thickness levels and two independent intermediate planes: exact three circular 60° arcs, not mere silhouette.
 for z in (1,3,5,11):
  shape=sec(s,2,z);wires=cq.Wire.combine(shape.Edges());assert len(wires)==4,(z,len(wires))
  ext=max(wires,key=lambda w:cq.Face.makeFromWires(w).Area());assert near(cq.Face.makeFromWires(ext).Area(),area,1e-4),'outer area'
  assert len(ext.Edges())==3 and all(e.geomType()=='CIRCLE' for e in ext.Edges()),'actual three circles'
  assert match(uniq([(v.X,v.Y) for v in ext.Vertices()]),centers),'actual arc vertices'
  actual=[]
  for e in ext.Edges():
   c=BRepAdaptor_Curve(e.wrapped).Circle();p=c.Location();xy=(p.X(),p.Y());actual.append((*xy,c.Radius(),e.Length()))
   for i in range(41):
    p=e.positionAt(i/40);assert near(math.hypot(p.x-xy[0],p.y-xy[1]),60) and all(math.hypot(p.x-x,p.y-y)<60.0001 for x,y in centers),'real circular arc inside all three disks';sample_count+=1
  assert match(actual,[(*p,60,20*math.pi) for p in centers]),('arc centers/radius/60deg',actual)
  holes=[]
  for w in wires:
   if w is ext:continue
   assert len(w.Edges())==1 and w.Edges()[0].geomType()=='CIRCLE'
   c=BRepAdaptor_Curve(w.Edges()[0].wrapped).Circle();p=c.Location();holes.append((p.X(),p.Y(),c.Radius()))
  assert match(holes,[(2,20,10 if z<4 else 6),(-16,9,3),(15,34,2.5)]),('actual section hole addresses',z,holes)
  rows.append({'z':z,'outer_arc_metrics':actual,'holes':holes})
 # Actual true section at the pivot, and hole2. At y>0 boundary comes from circles centered ±30,0.
 cross=[]
 for y,x,r,cb in ((20,2,6,10),(9,-16,3,None)):
  end=math.sqrt(3600-y*y)-30
  ex=[(-end,0),(-end,12),(end,0),(end,12)]
  ex+=([(x-cb,0),(x-cb,4),(x-r,4),(x-r,12),(x+r,12),(x+r,4),(x+cb,4),(x+cb,0)] if cb else [(x-r,0),(x-r,12),(x+r,0),(x+r,12)])
  got=[(x,z) for x,_,z in vertices(s,1,y)];assert match(got,ex),('actual axial section vertices',y,got);cross.append({'y':y,'xz':got})
 planes=[]
 for face in s.Faces():
  if face.geomType()=='PLANE':
   a=face._geomAdaptor();p=a.Location();d=a.Axis().Direction()
   if abs(d.Z())>.999999 and near(p.Z(),4):planes.append(face.Area())
 assert len(planes)==1 and near(planes[0],64*math.pi,1e-4),'actual annular floor area'
 return s,{'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':v,'actual_horizontal_sections':rows,'actual_arc_samples':sample_count,'actual_cross_sections':cross,'counterbore_floor_area':planes[0]}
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
  st=verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2,5:1',material=R['material'],revision='01',mass_contract=mass_contract(s));assert '9' in st['fields_checked']
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
  pairs=[((194,46,247,56),'3дугиR60±0,1'),((130,211,148,220),'60*'),((32,259,38,280),'12±0,1'),((47,274,53,285),'4±0,1'),((124,296,164,309),'⌀20±0,1'),((129,242,159,250),'⌀12+0,1'),((369,299,401,308),'⌀6+0,1'),((415,32,435,47),'В'),((124,227,154,240),'А-А'),((410,241,440,257),'Б-Б'),((216,287,239,296),'Ra1,6'),((178,109,187,117),'1'),((58,143,64,151),'2'),((215,76,225,83),'3')]
  for j,row in enumerate((('Поз.','X±0,1','Y±0,1','Диаметр','Тип','Глубина'),('1','2','20','—','Сквоз.','—'),('2','-16','9','—','Сквоз.','—'),('3','15','34','⌀5+0,1','Сквоз.','—'))):
   for i,t in enumerate(row):
    x0,x1=(30,55,96,137,180,224,255)[i:i+2];pairs.append(((x0,337+12*j,x1,349+12*j),t))
  for box,v in pairs:assert txt(box)==v,('addressed text',box,txt(box),v)
  tt=txt((404,312,589,359));assert all(t in tt for t in ('Центрыдуг—противоположныевершины;','контуризтрехдугпо60°,безскруглениявершин.','Отв.1:расточкасосторонывидаВ.','отверстийпритупитьдо0,2мм.Учебноезадание.','Недляпроизводства.')),'actual TT authority'
  assert 'На главном виде +X вправо, +Y вверх'.replace(' ','')==txt((30,325,255,334)),'coordinate sign convention'
  thick=[];thin=[];arrows=[]
  for dr in p.get_drawings():
   w=(dr.get('width') or 0)/U
   if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
    pts=[tuple(v/U for v in x[1]) for x in dr['items'] if x[0]=='l']
    if len(pts)>=3:arrows.append(pts)
   for x in dr['items']:
    if x[0]=='l' and w>=.18:(thick if w>=.55 else thin).append((tuple(v/U for v in x[1]),tuple(v/U for v in x[2])))
  def exact(a,b,seg):return any((eq(a,c,.025) and eq(b,d,.025)) or (eq(a,d,.025) and eq(b,c,.025)) for c,d in seg)
  def arrow(t,d):
   n=math.hypot(*d);d=tuple(v/n for v in d)
   assert any(any(eq(t,q,.025) for q in poly) and all((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<.04 for q in poly) and any((q[0]-t[0])*d[0]+(q[1]-t[1])*d[1]<-1 for q in poly) for poly in arrows),('actual arrow',t,d)
  dims=[((64,220),(214,220)),((129,249),(159,249)),((119,308),(169,308)),((38,255),(38,285)),((53,275),(53,285)),((377.5,308),(392.5,308))]
  for a,b in dims:
   assert exact(a,b,thin);dx,dy=b[0]-a[0],b[1]-a[1];arrow(a,(-dx,-dy));arrow(b,(dx,dy))
  for x in (53,225):
   for y in (135,162.5):arrow((x,y),(0,-1));assert exact((x-2.5,y),(x+2.5,y),thick)
  arrow((87,289),(0,-1));assert exact((87,318),(87,289),thin)
  tip=F((-30+60/math.sqrt(2),60/math.sqrt(2)));bend=(193,56);assert exact(tip,bend,thin);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  # Radial leader lies on actual center-to-circle radial line.
  x0,y0=F((-30,0));assert abs((bend[0]-x0)*(tip[1]-y0)-(bend[1]-y0)*(tip[0]-x0))<.2,'radial callout direction'
  for i,(x,y,d) in enumerate(((2,20,12),(-16,9,6),(15,34,5)),1):
   cx,cy=F((x,y));r=1.25*d;sign=-1 if i==2 else 1;tip=(cx+sign*r/math.sqrt(2),cy-r/math.sqrt(2));bend=((172,116),(68,150),(208,82))[i-1]
   assert exact(tip,bend,thin);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  assert exact((164,275),(211,296),thin);arrow((164,275),(-47,-21))
  for a,b in [((208.5,292),(211,296)),((211,296),(215.5,288.2)),((215.5,288.2),(235,288.2))]:assert exact(a,b,thin),'local Ra geometry'
  spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
  dim=next(v['size'] for v in spans if v['text']=='60*');labs=[v for v in spans if v['text'] in ('А-А','Б-Б','А','Б','В')]
  assert len(labs)==8 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual view label height'
  stack=[]
  for nom,y in (('⌀12',247.4),('⌀6',306.4),('⌀5',381)):
   candidates=[sp for sp in spans if sp['text']==nom and near(sp['origin'][1]/U,y,.03)];assert len(candidates)==1,('nominal stack address',nom)
   pt=tuple(v/U for v in candidates[0]['origin']);stack.append(check_unilateral(p,nom,pt,'+0,1',(1,0),upper=True))
  f,b,a,c=checked_views(s);assert len(closed_loops(a['section']))==len(closed_loops(c['section']))==2
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
     for i in range(n):
      v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
   return out
  points=[samples(f['sharp']+f['silhouette'],F),samples(b['sharp']+b['silhouette'],B),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(c['section']+c['full']['sharp']+c['full']['silhouette'],C)]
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
  wall=[A((8+i*4/40,4)) for i in range(1,40)];assert sum(map(ink,wall))/len(wall)>.96,'visible actual counterbore floor'
  def frac(box):
   z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
  for box in ((85,259,112,271),(178,259,198,269),(356,259,371,270),(411,259,460,270)):assert .025<frac(box)<.30,('actual material hatch',box)
  for box in ((134,259,140,270),(148,259,154,270),(122,277,138,283),(150,277,165,283),(379,259,383,280),(387,259,391,280)):assert frac(box)<.03,('section void',box,frac(box))
  return {'stamp_ok':True,'real_hlr_samples':[len(p) for p in points],'actual_floor_raster_samples':len(wall),'dimension_lines_checked':len(dims),'hole_table_cells':24,'actual_radial_leader':True,'actual_letter_height_ratio':2,'unilateral_stacks':stack,'roughness_size_and_stroke':rough}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return(label,str(e)[:250])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0187.step';pdf=ROOT/'SPURV-0187.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
 if '--smoke' in sys.argv:print(json.dumps({'geometry':g,'pdf':e},ensure_ascii=False,indent=2));return
 neg=[];deltas={}
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td)
  for label in ('side','thickness','arc0','arc1','arc2','vertex','hole1_x','hole1_y','hole1_d','hole2_x','hole2_y','hole2_d','hole3_x','hole3_y','hole3_d','cb_d','cb_depth','cb_offset','cb_top'):
   p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label));print('rejected STEP',label,flush=True)
  for label in ('radius','hole_address','cut_direction','small_label','bore','fit','cb_d','thickness','cb_depth','local_Ra','h2_d','h2_x','h3_d','general_wrong_value','general_unscaled','bracket_oversized','hatch_A','hatch_B'):
   p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label));print('rejected PDF',label,flush=True)
  p=tmp/'floor-mask.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[q*U for q in (159.5,274,168.5,276)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
  neg.append(reject(lambda:check_pdf(p,s,g),'physical counterbore floor mask'))
  p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes()
  t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True,timeout=60);check_model(t)
  norm=lambda p:re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
  assert norm(t)==norm(step),'repro STEP except timestamp'
 out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
