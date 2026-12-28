"""Independent actual circle/section geometry + PDF witnesses."""
import hashlib,math,json,re,sys,tempfile,subprocess
from pathlib import Path
import fitz,cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
from geometry import ROOT,R,views,make_model,closed_loops
from drawing import render,F,T,A,B,U,NAME
from form1_layout import verify_form1
from pdf_roughness_witness import check_general_finish
from pdf_unilateral_deviation import check_unilateral
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
REQ_SHA='4dc0fb31248930114ba339cb429ed92296488616b0dbd1baefa778ce6ee29ffa'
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
K=math.tan(math.pi/60);TAN=math.tan(math.pi/45)
def check_model(path):
 assert sha(ROOT/'requirements.json')==REQ_SHA and R['manufacturing_release_allowed'] is False
 val=cq.importers.importStep(str(path)).vals();assert len(val)==1;s=val[0];assert s.isValid() and len(s.Solids())==1
 b=s.BoundingBox();assert eq((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax),(0,100,0,60,0,38)),'envelope'
 vfr=lambda w,l,h,k:w*l*h-(w+l)*k*h*h+4*k*k*h**3/3
 v=vfr(100,60,8,K)+vfr(42,34,26,TAN)+28*24*4+26*20/2*8+20*16/2*10-math.pi*(9*14+16*17)
 assert near(s.Volume(),v,1e-4),'independent volume'
 rows=[]
 for z in (4,10,20,22,25,27,31,36):
  shape=sec(s,2,z);wires=cq.Wire.combine(shape.Edges())
  ext=max(wires,key=lambda w:cq.Face.makeFromWires(w).Area())
  if z<8:
   k=z*K;x0,x1,y0,y1=k,100-k,k,60-k;points=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)];ar=(x1-x0)*(y1-y0)
  elif z>34:
   points=[(40,25),(68,25),(68,49),(40,49)];ar=28*24
  else:
   h=z-8;k=h*TAN;x0,x1,y0,y1=32+k,74-k,20+k,54-k
   points=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)];ar=(x1-x0)*(y1-y0)
   if h<20:
    xx=6+(32+20*TAN-6)*h/20;points += [(x0,24),(xx,24),(xx,32),(x0,32)];ar+=(x0-xx)*8
   if h<16:
    xx=94+(74-16*TAN-94)*h/16;points +=[(x1,39),(xx,39),(xx,49),(x1,49)];ar+=(xx-x1)*10
  assert match(uniq([(v.X,v.Y) for v in ext.Vertices()]),points),('actual horizontal contour',z,[(v.X,v.Y) for v in ext.Vertices()],points)
  assert near(cq.Face.makeFromWires(ext).Area(),ar,1e-4),('actual horizontal area',z)
  holes=[]
  for w in wires:
   if w is ext:continue
   assert len(w.Edges())==1 and w.Edges()[0].geomType()=='CIRCLE'
   c=BRepAdaptor_Curve(w.Edges()[0].wrapped).Circle();p=c.Location();holes.append((p.X(),p.Y(),c.Radius()))
  exp=([(47,29,3)] if z>24 else [])+([(61,41,4)] if z>21 else [])
  assert match(holes,exp),('actual hole section addresses',z,holes)
  rows.append({'z':z,'outer_vertices':points,'actual_area':cq.Face.makeFromWires(ext).Area(),'holes':holes})
 cross=[]
 for y,i,x,r,depth in ((29,1,47,3,14),(41,2,61,4,17)):
  k=8*K;t=26*TAN
  exp=[(0,0),(100,0),(k,8),(100-k,8),(32+t,34),(74-t,34),(40,34),(40,38),(68,34),(68,38),(x-r,38),(x+r,38),(x-r,38-depth),(x+r,38-depth)]
  exp+=([(6,8),(32+20*TAN,28),(74,8)] if i==1 else [(94,8),(74-16*TAN,24),(32,8)])
  got=[(x,z) for x,_,z in vertices(s,1,y)];assert match(got,exp),('actual longitudinal section vertices',y,got,exp);cross.append({'y':y,'xz':got})
 planes=[];angles=[]
 for face in s.Faces():
  if face.geomType()=='PLANE':
   a=face._geomAdaptor();p=a.Location();d=a.Axis().Direction()
   if abs(d.Z())>.999999 and (near(p.Z(),24) or near(p.Z(),21)):planes.append((p.Z(),face.Area()))
   ang=math.degrees(math.asin(min(1,abs(d.Z()))))
   if near(ang,3,1e-5) or near(ang,4,1e-5):angles.append((ang,abs(d.X()),abs(d.Y())))
 assert match(planes,[(24,9*math.pi),(21,16*math.pi)],1e-4),'actual independent flat floors'
 assert len(angles)==8 and sum(near(a[0],3) for a in angles)==4 and sum(near(a[0],4) for a in angles)==4,('real draft face normals',angles)
 return s,{'faces':len(s.Faces()),'volume_mm3':s.Volume(),'analytic_volume_mm3':v,'actual_horizontal_sections':rows,'actual_cross_sections':cross,'floor_plane_areas':planes,'actual_draft_plane_normals':angles}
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
  st=verify_form1(p,page_format='А2',designation=R['designation'],name=NAME,scale='2:1',material='',revision='01');assert '9' in st['fields_checked']
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[v*U for v in rect])))
  pairs=[((140,160,156,167),'100±0,1'),((25,105,31,114),'38*'),((31,134,37,145),'8±0,1'),((25,243,31,256),'60±0,1'),((277,133,282,140),'К1'),((240,85,247,92),'К2'),((181,49,185,56),'П'),((95,229,99,236),'1'),((207,202,210,209),'2'),((60,230,66,237),'Р1'),((239,240,246,247),'Р2'),((432,45,448,57.4),'А-А'),((432,178,448,189.4),'Б-Б'),((428,57.6,440,65),'⌀6+0,1'),((456,189.6,468,197),'⌀8+0,1'),((554,80,560,92),'14±0,1'),((554,215,560,227),'17±0,1'),((517,55,530,61),'Ra1,6')]
  tables=[((28,54,94,134,174,214,254,296),(330,342,354,366),(('Зона','X','Y','Lx','Ly','H','4уклона'),('К2','32','20','42','34','26','4°'),('П','40','25','28','24','4','—'))),((28,65,112,159,206,254),(378,390,402,414),(('Ребро','Xноска','Yначала','Ширина','H'),('Р1','6','24','8','20'),('Р2','94','39','10','16'))),((330,370,416,462,508),(290,302,314,326),(('Поз.','X','Y','Тип'),('1','47','29','Глух.'),('2','61','41','Глух.')))]
  for co,ys,rows in tables:
   for j,row in enumerate(rows):
    for i,t in enumerate(row):pairs.append(((co[i],ys[j],co[i+1],ys[j+1]),t))
  for box,v in pairs:assert txt(box)==v,('addressed text',box,txt(box),v)
  tt=txt((404,327,589,359));assert all(t in tt for t in ('К1:4уклонавнутрь3°±0,5°отвертикали.','К2:уклонавнутрь'.replace('уклона','уклоны')+'отвертикали.','таблиц±0,1мм;угловые±0,5°.Дноотв.плоское.','Кромкиотверстийпритупитьдо0,2мм.','Учебноезадание:материали способнезаданы.'.replace(' ',''),'Недляпроизводства.')),'actual TT authority'
  assert 'К2,П:X,YотлевогоипереднеготорцовК1;Hотнизазоны'==txt((30,320,296,327)),'coordinate convention'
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
  dims=[((48,166),(248,166)),((31,72),(31,148)),((37,132),(37,148)),((31,190),(31,310)),((428,64),(440,64)),((454,196),(470,196)),((560,72),(560,100)),((560,204),(560,238))]
  for a,b in dims:
   assert exact(a,b,thin);dx,dy=b[0]-a[0],b[1]-a[1];arrow(a,(-dx,-dy));arrow(b,(dx,dy))
  for x in (43,254):
   for y in (252,228):arrow((x,y),(0,-1));assert exact((x-2.5,y),(x+2.5,y),thick)
  for tip,bend in [(F((100-4*K,4)),(266,139)),(F((74-13*TAN,21)),(231,91)),(F((53,38)),(170,55)),(T((17,32)),(70,236)),(T((85,39)),(235,246)),(A((63,38)),(487,62))]:
   assert exact(tip,bend,thin);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  for i,(x,y,d) in enumerate(((47,29,6),(61,41,8)),1):
   cx,cy=T((x,y));r=d;sg=-1 if i==1 else 1;tip=(cx+sg*r/math.sqrt(2),cy-r/math.sqrt(2));bend=((108,235),(196,208))[i-1]
   assert exact(tip,bend,thin);arrow(tip,(tip[0]-bend[0],tip[1]-bend[1]))
  for a,b in [((510.5,58),(513,62)),((513,62),(517.5,54.2)),((517.5,54.2),(537,54.2))]:assert exact(a,b,thin),'local Ra geometry'
  for fn,rb in ((A,[(6,8),(32,8),(32+20*TAN,28)]),(B,[(94,8),(74,8),(74-16*TAN,24)])):
   for a,b in zip(rb,rb[1:]):assert exact(fn(a),fn(b),thick),'longitudinal rib material boundary'
  for co,ys,rows in tables:
   for x in co:assert exact((x,ys[0]),(x,ys[-1]),thin)
   for y in ys:assert exact((co[0],y),(co[-1],y),thin)
  spans=[v for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for v in l['spans']]
  dim=next(v['size'] for v in spans if v['text']=='38*');labs=[v for v in spans if v['text'] in ('А-А','Б-Б','А','Б')]
  assert len(labs)==6 and all(abs(v['size']/dim-2)<.03 for v in labs),'actual view label height'
  stack=[]
  for nom,y in (('⌀6',62.4),('⌀8',194.4)):
   candidates=[sp for sp in spans if sp['text']==nom and near(sp['origin'][1]/U,y,.03)];assert len(candidates)==1,('nominal stack address',nom)
   pt=tuple(v/U for v in candidates[0]['origin']);stack.append(check_unilateral(p,nom,pt,'+0,1',(1,0),upper=True))
  f,t,a,b=checked_views(s);assert len(closed_loops(a['section']))==len(closed_loops(b['section']))==1
  def samples(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8))
     for i in range(n):
      v=(i+.39)/n;out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
   return out
  points=[samples(f['sharp']+f['silhouette'],F),samples(t['sharp']+t['silhouette'],T),samples(a['section']+a['full']['sharp']+a['full']['silhouette'],A),samples(b['section']+b['full']['sharp']+b['full']['silhouette'],B)]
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
  for fn,cx,r,z in ((A,47,3,24),(B,61,4,21)):
   wall=[fn((cx-r+2*r*i/40,z)) for i in range(1,40)];assert sum(map(ink,wall))/len(wall)>.96,'visible actual blind floor'
  def frac(box):
   z=p.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False);return sum(v<160 for v in z.samples)/len(z.samples)
  for box in ((350,136,380,145),(420,103,450,125),(350,268,380,277),(420,238,445,255)):assert .025<frac(box)<.30,('actual material hatch',box)
  for box in ((380,125,397,129),(500,258,515,261),(429,80,432,96),(436,80,439,96),(455,215,459,232),(465,215,469,232)):
   assert frac(box)<.03,('longitudinal rib unhatched or hole void',box,frac(box))
  return {'stamp_ok':True,'real_hlr_samples':[len(p) for p in points],'actual_floor_raster_samples':78,'dimension_lines_checked':len(dims),'table_cells':48,'actual_letter_height_ratio':2,'unilateral_stacks':stack,'roughness_size_and_stroke':rough,'longitudinal_ribs_unhatched':True}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return(label,str(e)[:250])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0192.step';pdf=ROOT/'SPURV-0192.pdf';s,g=check_model(step);e=check_pdf(pdf,s,g)
 if '--smoke' in sys.argv:print(json.dumps({'geometry':g,'pdf':e},ensure_ascii=False,indent=2));return
 neg=[];deltas={}
 with tempfile.TemporaryDirectory() as td:
  tmp=Path(td)
  for label in ('base_x','base_y','base_h','base_angle','body_x','body_y','body_width','body_length','body_h','body_angle','pad_x','pad_y','pad_width','pad_length','pad_h','rib1_toe','rib1_y','rib1_width','rib1_height','rib2_toe','rib2_y','rib2_width','rib2_height','hole1_x','hole1_y','hole1_d','hole1_depth','hole2_x','hole2_y','hole2_d','hole2_depth'):
   p=tmp/(label+'.step');m=make_model(p,label);deltas[label]=m.Volume()-s.Volume();neg.append(reject(lambda:check_model(p),label));print('rejected STEP',label,flush=True)
  for label in ('base_x','height','base_h','base_y','base_id','hole_address','rib_id','cut_direction','small_label','h1_d','fit','h2_d','h1_depth','h2_depth','pad_Ra','body_x','body_angle','rib2_y','general_wrong_value','general_unscaled','bracket_oversized','base_angle','hatch_A','hatch_B','hatch_rib_A','hatch_rib_B'):
   p=tmp/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),label));print('rejected PDF',label,flush=True)
  p=tmp/'floor-mask.pdf'
  with fitz.open(str(pdf)) as doc:
   doc[0].draw_rect(fitz.Rect(*[q*U for q in (454,237,470,239)]),color=None,fill=(1,1,1),overlay=True);doc.save(p)
  neg.append(reject(lambda:check_pdf(p,s,g),'physical blind floor mask'))
  p=tmp/'repeat.pdf';render(step,p);assert p.read_bytes()==pdf.read_bytes()
  t=tmp/'repeat.step';subprocess.run([sys.executable,'-c','from geometry import make_model;import sys;make_model(sys.argv[1])',str(t)],cwd=ROOT,check=True,timeout=60);check_model(t)
  norm=lambda p:re.sub(rb"(FILE_NAME\('[^']*',')[^']*(')",rb'\1TIMESTAMP\2',p.read_bytes(),count=1)
  assert norm(t)==norm(step),'repro STEP except timestamp'
 out={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':e,'mutations_rejected':neg,'volume_deltas_mm3':deltas,'deterministic_pdf':True,'STEP_same_except_FILE_NAME_time':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}}
 (ROOT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
