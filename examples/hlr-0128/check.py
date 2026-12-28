from pathlib import Path
import math,json,hashlib,tempfile,re
import cadquery as cq,fitz
from numpy.polynomial.legendre import leggauss
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,front,top,G,A,B,C,D,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def exact_volume(s):
 p=GProp_GProps();er=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-9,True,False);return p.Mass(),er
def numerical_volume(N):
 nodes,weights=leggauss(N)
 def quad(f,a,b):return float((b-a)/2*sum(w*f((a+b)/2+(b-a)*t/2) for t,w in zip(nodes,weights)))
 def strip(R,a):return a*math.sqrt(R*R-a*a)+R*R*math.asin(a/R)
 def layer(z,a):return strip(16+8*z/60,a)-strip(10+max(0,.5-z,z-59.5),a)
 a=1.25;b=1.5
 A=quad(lambda th:a*math.sin(th)*layer(21.25-a*math.cos(th),a*math.sin(th)),0,math.pi/2)+quad(lambda z:layer(z,a),21.25,59.5)+quad(lambda z:layer(z,a),59.5,60)
 B=quad(lambda z:layer(z,b),0,.5)+quad(lambda z:layer(z,b),.5,34.5)+quad(lambda th:b*math.cos(th)*layer(34.5+b*math.sin(th),b*math.cos(th)),0,math.pi/2)
 raw=math.pi*60*(16**2+16*24+24**2)/3-math.pi*10**2*60-2*math.pi*.5*((10**2+10*10.5+10.5**2)/3-10**2)
 return raw-3*A-3*B,A,B
def check_model(path):
 assert sha(ROOT/'requirements.json')=='41fee7d14f6d74b392187f9e7e9eb5831cd7cb3b9aba1fd0ec836c8cc46065d4' and R['manufacturing_release_allowed'] is False,'requirements revision or release flag'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 caps=[];cyl=[];cones=[];planes=[];faces=[]
 for f in s.Faces():
  b=f.BoundingBox();g=f.geomType();q=f._geomAdaptor()
  if g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax));faces.append([v.Center().toTuple() for v in f.Vertices()])
  elif g=='CYLINDER':
   c=q.Cylinder();r=c.Radius();v=c.Axis().Location();d=c.Axis().Direction()
   if abs(d.Z())>.999999:cyl.append((r,v.X(),v.Y(),b.zmin,b.zmax))
   else:
    p=f.Center();a=math.degrees(math.atan2(p.y,p.x))%360; a=0 if abs(a-360)<.001 else a;assert abs(d.Z())<1e-6 and abs(abs(d.X()*math.cos(math.radians(a))+d.Y()*math.sin(math.radians(a)))-1)<1e-6,'cap axis not radial';caps.append((r,a,v.Z(),b.zmin,b.zmax))
  elif g=='CONE':c=q.Cone();cones.append((math.degrees(c.SemiAngle()),*c.Apex().Coord(),b.zmin,b.zmax))
  else:raise AssertionError('unexpected surface')
 ex=[(10,0,0,.5,59.5)];assert len(cyl)==1 and eq(cyl[0],ex[0]),'smooth bore diameter or extent'
 ends=[(1.25,a,21.25,20,21.25) for a in (0,120,240)]+[(1.5,a,34.5,34.5,36) for a in (60,180,300)]
 assert len(caps)==len(ends) and all(any(eq(a,b) for a in caps) for b in ends),'rounded slot end radius, angle, axial endpoint'
 ce=[(math.degrees(math.atan(8/60)),0,0,-120,0,60)]+[(45,0,0,49.5,59.5,60)]*3+[(45,0,0,10.5,0,.5)]*3
 assert len(cones)==7 and all(eq(a,b) for a,b in zip(sorted(cones),sorted(ce))),'outer cone, interrupted bore chamfers'
 # Recompute independent local frames. Every actual slot side is a plane at constant tangential offset and axial extent.
 frame=[]
 for rad,ang,zc,z0,z1 in ends:
  aa=math.radians(ang);sn,co=math.sin(aa),math.cos(aa);side=[]
  for vert in faces:
   q=[(co*x+sn*y,-sn*x+co*y,z) for x,y,z in vert]
   if len(q)<3:continue
   ext=tuple(v for k in range(3) for v in (min(p[k] for p in q),max(p[k] for p in q)))
   if ext[0]>8 and abs(ext[2]-ext[3])<1e-4 and abs(abs(ext[2])-rad)<1e-4 and abs(ext[4]-(zc if rad==1.25 else 0))<1e-4 and abs(ext[5]-(60 if rad==1.25 else zc))<1e-4:side.append(ext)
  assert len(side)==2 and abs(side[0][2]+side[1][2])<1e-4,('slot side planes, width or extent',ang,side);frame.append({'angle':ang,'width':2*rad,'cap_center_z':zc,'side_planes':side})
  # Independent radial probes through entire thickness and immediately beyond rounded end.
  zm=45 if rad==1.25 else 15;outer=16+8*zm/60
  for rr in (10.2,(10+outer)/2,outer-.2):assert not s.isInside(cq.Vector(rr*co,rr*sn,zm),1e-7),'slot not open through wall'
  rr=14;z=19.9 if rad==1.25 else 36.1;assert s.isInside(cq.Vector(rr*co,rr*sn,z),1e-7),'wrong rounded endpoint'
  rr=14;x,y=rr*co-(rad+.2)*sn,rr*sn+(rad+.2)*co;assert s.isInside(cq.Vector(x,y,zm),1e-7),'slot cut excessive width'
 expected,va,vb=numerical_volume(64);expected2,*_=numerical_volume(32);vol,er=exact_volume(s)
 assert abs(expected-expected2)<1e-8 and abs(vol-expected)<1e-4,'volume from independently integrated radial slit cross sections'
 a,b=views(s)[3:5];assert [len(closed_loops(q['section'])) for q in (a,b)]==[2,2] and [len(q['full']['sharp']) for q in (a,b)]==[44,44],'section loops/visible edges'
 return s,{'faces':len(s.Faces()),'bore_cylinder':cyl,'outer_and_chamfer_cones':cones,'rounded_slot_end_cylinders':caps,'slot_planes':frame,'slot_group_single_removed_mm3':[va,vb],'volume_mm3':vol,'formula_mm3':expected,'occt_integration_error_estimate':er,'cadquery_default_volume_mm3':s.Volume(),'section_loops':[2,2],'full_visible_edges':[44,44]}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def check_pdf(path,s,geo=None):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='2:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
  assert txt((540,400,588,414))=='','graph9 blank'
  def visible(box):
   words=p.get_text('words',clip=fitz.Rect(*[q*U for q in box]));assert words
   for w in words:
    pp=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*w[:4]),colorspace=fitz.csGRAY,alpha=False);assert any(x<150 for x in pp.samples),'visible marking'
  def checktext(box,v):assert v==txt(box),('text address',box,txt(box),v);visible(box)
  for box,v in [((102,19,119,26),'⌀48±0,1'),((33,96,41,110),'60±0,2'),((102,170,118,177),'⌀32±0,1'),((176,133,181,140),'1'),((318,72,323,79),'2'),((153,302,157,309),'1'),((165,223,170,230),'1'),((36,210,41,217),'1'),((313,224,318,231),'2'),((265,307,270,314),'2'),((202,224,207,231),'2'),((114,308,120,315),'0°'),((138,275,153,283),'120°±1°'),((120,283,134,291),'60°±1°'),((516,127,531,134),'⌀20H7'),((514,148,542,155),'2×0,5±0,1×45°'),((509,204,530,212),'Ra1,6'),((373,238,387,245),'R1,25*'),((530,19,553,26),'Ra6,3')]:checktext(box,v)
  cols=[26,63,137,184,232,306];ys=[334,344,354,364];rows=[('Паз','Углы±1°','b±0,1','L±0,1','Открытие'),('1','0;120;240°','2,5','40','Сверху'),('2','60;180;300°','3','36','Снизу')]
  for j,row in enumerate(rows):
   for i,v in enumerate(row):checktext((cols[i]+.3,ys[j]+.3,cols[i+1]-.3,ys[j+1]-.3),v)
  for box,v in [((404,329,588,335.6),'1.Пазысквозныепостенке;концыполукруглые.'),((404,336,588,341.6),'2.Ra3,2—пазы.*Размердлясправок.'),((404,342,588,347.6),'3.Неуказанные±0,2мм,углы±1°.'),((404,348,588,353.6),'4.Заусенцыудалить.Учебнаягеометрия.'),((404,354,588,359.6),'5.Недляпроизводства.')]:checktext(box,v)
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()];dcap=next(v for t,v in texts if t=='⌀48±0,1');scaps=[v for t,v in texts if t in ('А-А','Б-Б','А','Б','В','Г','Д') and v>4.5];assert len(scaps)==12 and all(abs(v/dcap-2)<.01 for v in scaps),'designation cap-height'
  thick=[];thin=[];arrows=[];paths=p.get_drawings()
  for r in paths:
   w=(r.get('width') or 0)/U
   if r['type']=='f' and r.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in r['items'] if o[0]=='l' for q in o[1:]])
   for it in r['items']:
    if it[0]!='l':continue
    q=tuple((v.x/U,v.y/U) for v in it[1:]);
    if .49<=w<=.62:thick.append(q)
    if .17<=w<=.32:thin.append(q)
  def exact(a,b,ss):return any(math.dist(a,x)<.06 and math.dist(b,y)<.06 or math.dist(a,y)<.06 and math.dist(b,x)<.06 for x,y in ss)
  assert not any(abs(a[0]-b[0])<.06 and 539.1<a[0]<588.9 and max(a[1],b[1])>400.1 and min(a[1],b[1])<414.9 for a,b in thin),'graph9 extra divider'
  def arrow_at(t,d):
   dx,dy=d;m=math.hypot(dx,dy);dx/=m;dy/=m;a,b=t[0]-dx*2.7,t[1]-dy*2.7
   expected=[t,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
   assert any(all(any(math.dist(q,v)<.065 for v in vv) for q in expected) for vv in arrows),('arrow',t,d)
  dims=[((62,25),(158,25)),((40,43),(40,163)),((78,176),(142,176))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  rt=math.sqrt(3)/2
  for sg in (-1,1):arrow_at((110,258+sg*59),(1,0));arrow_at((110+sg*59*rt,258+sg*59*.5),(.5,-rt))
  arrow_at((110+78*rt,258+78*.5),(-rt,-.5));arrow_at((184,183),(0,-1))
  # Every group opening leader points at a real corner in the corresponding end face.
  leads=[(front((0,20)),(167,139)),(C((0,36)),(312,78)),(A((10,10)),(503,133)),(A((10.25,.25)),(506,154)),(B((10,46)),(505,211)),(D((0,20)),(369,244))]
  for ang in (0,120,240):
   aa=math.radians(ang);rr=math.sqrt(24**2-1.25**2);pp=(rr*math.sin(aa)+1.25*math.cos(aa),-rr*math.cos(aa)+1.25*math.sin(aa));q=top(pp);v=(math.sin(aa),math.cos(aa));a0=(110+v[0]*57,258+v[1]*57);a0=(146,308) if ang==0 else ((49,216) if ang==240 else a0);leads.append((q,a0))
  for ang in (60,180,300):
   aa=math.radians(ang);rr=math.sqrt(16**2-1.5**2);pp=(rr*math.sin(aa)+1.5*math.cos(aa),rr*math.cos(aa)-1.5*math.sin(aa));q=G(pp);v=(math.sin(aa),-math.cos(aa));a0=(260+v[0]*55,258+v[1]*55);leads.append((q,a0))
  for t,b in leads:assert exact(t,b,thin),('leader',t,b);arrow_at(t,(t[0]-b[0],t[1]-b[1]))
  center=(110,258)
  def arc_check(radius,start,end):
   a,b=map(math.radians,(start,end));direction=1 if end>start else -1;startp=(center[0]+radius*math.cos(a),center[1]+radius*math.sin(a));endp=(center[0]+radius*math.cos(b),center[1]+radius*math.sin(b));arcp=[]
   for dr in paths:
    if abs((dr.get('width') or 0)/U-.22)>.025:continue
    cs=[it for it in dr['items'] if it[0]=='c']
    if not cs:continue
    q=lambda p:(p.x/U,p.y/U)
    if math.dist(q(cs[0][1]),startp)>.07 or math.dist(q(cs[-1][4]),endp)>.07:continue
    for it in cs:
     p0,p1,p2,p3=[q(v) for v in it[1:]]
     for i in range(11):
      t=i/10;v=[(1-t)**3*p0[k]+3*(1-t)**2*t*p1[k]+3*(1-t)*t*t*p2[k]+t**3*p3[k] for k in (0,1)];assert abs(math.dist(v,center)-radius)<.04,'angular dimension curve radius'
    arcp.append(dr)
   assert len(arcp)==1,('true angular dimension path',radius,start,end)
   for angle,sg in ((a,-direction),(b,direction)):
    tip=(center[0]+radius*math.cos(angle),center[1]+radius*math.sin(angle));arrow_at(tip,(-sg*math.sin(angle),sg*math.cos(angle)))
  for rr,st,en in [(33,90,-30),(25,90,30)]:arc_check(rr,st,en)
  f,t,g,a,b,c=views(s);fs=[f,t,g,a['full'],b['full'],c,f]
  def sampled(lines,fn):
   out=[]
   for row in lines:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)/.8));out += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   return out
  allpts=[sampled(q['sharp']+q['silhouette'],fn) for q,fn in zip(fs,[front,top,G,A,B,C,D])];smooth=[sampled(q['smooth'],fn) for q,fn in zip(fs,[front,top,G,A,B,C,D])]
  for pts in (allpts,smooth):pts[-1]=[q for q in pts[-1] if math.dist(q,(350,205))<34]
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
  def frac(x,y,dx=3.,dy=3.):return sum(ink((x+i*dx/10,y+j*dy/10),0) for i in range(10) for j in range(10))/100
  for x,y in [(410,50),(473,130),(473,202),(417,285)]:assert frac(x,y)>.025,('material hatch missing',x,y)
  for x,y in [(473,50),(417,130),(417,202),(473,285)]:assert frac(x,y)<.055,('void hatched',x,y)
  crosses=[check_cross(p,top((0,0))),check_cross(p,G((0,0)))];assert all(check_raster_cross(p,v['center_mm']) for v in crosses)
  return {'true_HLR_samples':[len(p) for p in allpts],'smooth_HLR_samples':[len(p) for p in smooth],'linear_dims':len(dims),'true_angle_dimensions':2,'leader_addresses':len(leads),'centre_crosses':2,'table_cells':15,'section_and_aux_cap_height_mm':scaps,'dim_cap_height_mm':dcap,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0128.step';pdf=ROOT/'SPURV-0128.pdf';s,g=check_model(step);v=check_pdf(pdf,s,g);neg=[];volumes={}
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('outer_bottom','outer_top','height','bore','chamfer','A_width','A_length','B_width','B_length','A_angle1','A_angle2','A_angle3','B_angle1','B_angle2','B_angle3','swap_groups','missing_A','missing_B','extra_A'):
   p=q/(label+'.step');m=model(p,label);volumes[label]=exact_volume(m)[0]-g['volume_mm3'];neg.append(reject(lambda:check_model(p),'STEP:'+label))
  for label in ('false_section','small_section','aux_scale','outer_top','height','outer_bottom','swap_groups','A_spacing','phase','reverse','fit','chamfer','bore_ra','detail_scale','A_width','A_length','B_address','B_width','B_length'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:check_pdf(p,s,g),'PDF:'+label))
  for label,box in [('masked_table',(140,357,182,363)),('fake_org',None),('fake_divider',None)]:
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
