from pathlib import Path
import math,json,hashlib,tempfile,re
import cadquery as cq,fitz
from geometry import ROOT,R,model,views,closed_loops
from drawing import render,front,top,A,B,mass_contract,U
from form1_layout import verify_form1
from sheet_style import CAP
from centerlines import check_cross,check_raster_cross

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def eq(a,b,t=5e-5):return len(a)==len(b) and all(abs(x-y)<t for x,y in zip(a,b))
def geometry(path):
 assert sha(ROOT/'requirements.json')=='b63b2ea98bba0e26c17a937fd1a112f26858a14a858b58d1e7fcf3ef53eaffeb','requirements revision'
 roots=cq.importers.importStep(str(path)).vals();assert len(roots)==1;s=roots[0];assert s.isValid() and len(s.Solids())==1
 planes=[];cyl=[]
 for f in s.Faces():
  b=f.BoundingBox();g=f.geomType();q=f._geomAdaptor()
  if g=='PLANE':planes.append((b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax))
  elif g=='CYLINDER':c=q.Cylinder();cyl.append((*c.Axis().Location().Coord()[:2],c.Radius(),abs(c.Axis().Direction().Z()),b.zmin,b.zmax))
  else:raise AssertionError('unexpected surface')
 ex=[(0,0,-13,13,0,15),(0,44,-13,-13,0,8),(0,44,-13,-8,8,8),(0,44,8,13,8,8),(0,44,13,13,0,8),(0,41,-13,13,0,0),(41,44,-13,13,0,2),(44,44,-13,13,2,18),(0,44,-8,-8,8,18),(0,12,-8,8,15,15),(0,44,8,8,8,18),(12,44,-8,8,18,18),(12,12,-8,8,15,18)]
 assert len(planes)==len(ex) and all(any(eq(a,b) for a in planes) for b in ex),'plane dimension/step/chamfer address'
 assert len(cyl)==1 and eq(cyl[0],(29,0,4.25,1,0,18)),'through hole axis, radius or extent'
 expected=44*26*8+44*16*10-12*16*3-3*2*26/2-math.pi*4.25**2*18
 assert abs(s.Volume()-expected)<1e-4,'volume';void=[(29,0,z) for z in (.1,9,17.9)]+[(42.9,0,.2),(10,0,16)];mat=[(29,6,z) for z in (.1,9,17.9)]+[(42.9,0,2.1),(10,0,14.9)]
 assert all(not s.isInside(cq.Vector(*p),1e-7) for p in void) and all(s.isInside(cq.Vector(*p),1e-7) for p in mat),'point probes'
 a=views(s)[2];assert len(closed_loops(a['section']))==2,'section loops'
 return s,{'faces':len(s.Faces()),'planes':len(planes),'cylinder':cyl,'volume_mm3':s.Volume(),'formula_mm3':expected,'section_loops':2}
def dist(q,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];r=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/r)) if r else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def pdfcheck(path,s):
 with fitz.open(str(path)) as d:
  assert len(d)==1;p=d[0];stamp=verify_form1(p,page_format='А2',designation=R['designation'],name=R['title'],scale='5:1',material=R['material'],revision='01',mass_contract=mass_contract(s))
  norm=re.sub(r'\s+','',p.get_text());must=['44±0,2','12±0,1','15±0,1','18±0,1','8±0,1','3±0,1','2±0,1','29±0,1','26±0,1','16±0,05','13±0,1','5±0,1','M10×1,5–6H','Ra3,2','Ra6,3','А-А','Б','Учебнаягеометрия.Недляпроизводства.']
  assert all(q in norm for q in must),('missing requirement',[q for q in must if q not in norm])
  def txt(rect):return re.sub(r'\s+','',p.get_text(clip=fitz.Rect(*[q*U for q in rect])))
  assert txt((540,400,588,414))=='','graph9 blank'
  for box,v in [((165,15,194,23.5),'44±0,2'),((87,26,114,33.5),'12±0,1'),((48,86,56,99),'15±0,1'),((305,78,312,92),'18±0,1'),((38,104,46,116),'8±0,1'),((277,147,288,154),'3±0,1'),((295,120,302,130),'2±0,1'),((136,308,149,316),'29±0,1'),((52,223,60,237),'26±0,1'),((311,222,319,238),'16±0,05'),((163,256,171,269),'13±0,1'),((402,291,413,298),'5±0,1'),((521,136,550,146),'M10×1,5–6H')]:
   assert v==txt(box),('address',box,txt(box),v)
   pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(*[q*U for q in box]),colorspace=fitz.csGRAY,alpha=False);assert any(x<150 for x in pix.samples),'visible dimension'
  texts=[(''.join(chr(c[0]) for c in tr['chars']),tr['size']*CAP/U) for tr in p.get_texttrace()];dcap=next(v for t,v in texts if t=='44±0,2');scaps=[v for t,v in texts if t in ('А-А','А','Б') and v>4.5];assert len(scaps)==5 and all(abs(v/dcap-2)<.01 for v in scaps),'designation cap-height'
  thick=[];thin=[];arrows=[];arcs=[]
  for r in p.get_drawings():
   w=(r.get('width') or 0)/U
   if r['type']=='f' and r.get('fill')==(0.,0.,0.):arrows.append([tuple(v/U for v in (q.x,q.y)) for o in r['items'] if o[0]=='l' for q in o[1:]])
   for it in r['items']:
    if it[0]=='c' and .17<=w<=.32:arcs.append([tuple((v.x/U,v.y/U)) for v in it[1:]])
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
  dims=[((70,23),(290,23)),((70,33),(130,33)),((55,55),(55,130)),((311,40),(311,130)),((45,90),(45,130)),((275,153),(290,153)),((302,120),(302,130)),((70,315),(215,315)),((59,165),(59,295)),((318,190),(318,270)),((170,230),(170,295)),((395,297),(420,297))]
  for l,r in dims:
   assert exact(l,r,thin),('dimension',l,r);v=(r[0]-l[0],r[1]-l[1]);arrow_at(l,(-v[0],-v[1]));arrow_at(r,v)
  for x in (38,302):arrow_at((x,230),(0,-1))
  arrow_at((319,72),(-1,0));assert exact(A((34,0)),A((34,18)),thin) and exact(A((24,0)),A((24,18)),thin),'thread major line'
  # Independent address witness: exact major-thread endpoint + diagonal
  # leader + its uninterrupted shelf + full symbol geometry connected to it.
  major=A((34,0));bend=(520,145);shelf_end=(586,145);vertex=(559,145)
  assert exact(major,bend,thin) and exact(bend,shelf_end,thin),'M10 designation leader not on major diameter'
  arrow_at(major,(major[0]-bend[0],major[1]-bend[1]))
  assert exact((556.5,141),vertex,thin) and exact(vertex,(563.5,137.2),thin) and exact((563.5,137.2),(583,137.2),thin),'thread Ra symbol disconnected from M10 shelf (ГОСТ 2.309-73, 2.11)'
  assert not exact(A((29-4.25,0)),(420,151),thin),'separate minor-diameter roughness leader'
  assert txt((562,136,582,146))=='Ra3,2','Ra value must remain on the M10 shelf'
  ra_bbox=[r for r in p.get_texttrace() if ''.join(chr(c[0]) for c in r['chars'])=='Ra 3,2']
  assert len(ra_bbox)==1 and 562<ra_bbox[0]['bbox'][0]/U<566,'single exact graphical Ra address'
  for point in (vertex,(557.75,143),(561.25,141.1),(569,137.2)):
   xy=fitz.Point(point[0]*U,point[1]*U);clip=fitz.Rect(xy.x-.6,xy.y-.6,xy.x+.6,xy.y+.6)
   witness=p.get_pixmap(matrix=fitz.Matrix(6,6),clip=clip,colorspace=fitz.csGRAY,alpha=False);assert any(i<145 for i in witness.samples),'missing raster Ra connector'
  cr=[a for a in arcs if all(abs(math.dist(q,(215,230))-25)<.08 for q in (a[0],a[-1]))];assert len(cr)==3,'thread circle must be thin 270 degree arc'
  assert abs(sum(math.acos(max(-1,min(1,((a[0][0]-215)*(a[-1][0]-215)+(a[0][1]-230)*(a[-1][1]-230))/625))) for a in cr)-1.5*math.pi)<.002,'thread arc angle'
  fs=views(s);fs=[fs[0],fs[1],fs[2]['full'],fs[3]];allpts=[]
  for g,fn in zip(fs,[front,top,A,B]):
   pp=[]
   for row in g['sharp']+g['silhouette']:
    for a,b in zip(row,row[1:]):
     a,b=fn(a),fn(b);n=max(1,int(math.dist(a,b)));pp += [(a[0]+(b[0]-a[0])*(k+.39)/n,a[1]+(b[1]-a[1])*(k+.39)/n) for k in range(n)]
   assert all(any(dist(q,a,b)<.06 for a,b in thick) for q in pp),'true HLR contour';allpts.append(pp)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def ink(q,rad=1):
   x,y=[round(v*U*2) for v in q];return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
  assert all(sum(map(ink,pp))/len(pp)>.97 for pp in allpts),'render contour'
  def frac(x,y):return sum(ink((x+i*.4,y+j*.4),0) for i in range(10) for j in range(10))/100
  assert frac(350,70)>.025 and frac(530,70)>.025 and frac(476,80)<.025,'hatch material not void'
  axis=sorted(tuple(sorted((a[1],b[1]))) for a,b in thin if abs(a[0]-480)<.04 and abs(b[0]-480)<.04 and 34.9<=min(a[1],b[1])<=max(a[1],b[1])<=135.1);assert len(axis)>10 and abs(axis[0][0]-35)<.04 and abs(axis[-1][1]-135)<.04 and any(a<84<b and b>86 for a,b in axis),'section axis missing or incorrect';assert all(ink((480,(a+b)/2)) for a,b in axis),'section axis raster' 
  c=check_cross(p,top((29,0)));assert check_raster_cross(p,c['center_mm'])
  return {'true_HLR_samples':[len(p) for p in allpts],'dimensions':len(dims),'arc_segments':len(cr),'section_axis_segments':len(axis),'thread_Ra_same_major_leader':True,'section_letter_caps':scaps,'dimension_cap':dcap,'stamp':stamp}
def reject(fn,label):
 try:fn()
 except (AssertionError,ValueError) as e:return (label,str(e)[:200])
 raise AssertionError('accepted wrong case: '+label)
def main():
 step=ROOT/'SPURV-0100.step';pdf=ROOT/'SPURV-0100.pdf';s,g=geometry(step);v=pdfcheck(pdf,s);neg=[]
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)
  for label in ('length','width','height','upper_width','upper_height','step_length','step_height','hole_x','hole_y','hole_dia','chamfer_x','chamfer_z'):
   p=q/(label+'.step');model(p,label);neg.append(reject(lambda:geometry(p),'STEP:'+label))
  for label in ('missing_section','small_section','length','step_x','step_h','chamfer','wrong_cut','wrong_thread_arc','hole_x','width','upper_width','thread','roughness','missing_axis','thread_rough_minor','thread_rough_detached'):
   p=q/(label+'.pdf');render(step,p,label);neg.append(reject(lambda:pdfcheck(p,s),'PDF:'+label))
  p=q/'reg.step';pp=q/'reg.pdf';model(p);ss,g2=geometry(p);render(p,pp);pdfcheck(pp,ss);assert abs(ss.Volume()-s.Volume())<1e-6 and sha(pp)==sha(pdf)
 r={'status':'educational_verified_only','manufacturing_release_allowed':False,'geometry':g,'pdf':v,'mutations_rejected':neg,'pdf_byte_identical':True,'step_semantically_rechecked':True,'sha256':{p.name:sha(p) for p in (step,pdf,ROOT/'requirements.json')}};(ROOT/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
